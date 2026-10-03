"""Bounded, source-bound IPv4 checks; missing ICMP replies are not link failures."""
import concurrent.futures
import ipaddress
import secrets
import socket
import struct
import time
from datetime import datetime, timezone
from windows_network import probe

TARGETS = ('8.8.8.8', '1.1.1.1', '9.9.9.9')

def ping_check(target, source, samples=3):
    replies=[]
    for _ in range(samples):
        status, latency, _ = probe(target, source)
        if status == 0: replies.append(latency)
    return {'address':target, 'sent':samples, 'received':len(replies),
            'no_reply_percent':round(100*(samples-len(replies))/samples,1),
            'rtt_ms':round(sum(replies)/len(replies),1) if replies else None}

def tcp_check(target, source):
    started=time.monotonic()
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            sock.settimeout(2); sock.bind((source,0)); sock.connect((target,443))
        return {'address':target,'ok':True,'rtt_ms':round((time.monotonic()-started)*1000,1)}
    except OSError as error:
        return {'address':target,'ok':False,'error':str(error)}

def dns_check(server, source):
    transaction=secrets.randbits(16)
    question=b'\x07example\x03com\x00'+struct.pack('!HH',1,1)
    packet=struct.pack('!6H',transaction,0x0100,1,0,0,0)+question
    started=time.monotonic()
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.settimeout(2); sock.bind((source,0)); sock.connect((server,53));sock.send(packet)
            reply=sock.recv(4096)
        if len(reply)<12: raise ValueError('Incomplete DNS response')
        ident,flags,questions,answers,_,_=struct.unpack('!6H',reply[:12])
        if ident!=transaction or not flags & 0x8000: raise ValueError('Unexpected DNS response')
        if flags & 0x0200: raise ValueError('Truncated DNS response; TCP DNS not tested')
        if flags & 15 or not answers: raise ValueError('No successful A-record answer')
        return {'address':server,'ok':True,'answers':answers,'rtt_ms':round((time.monotonic()-started)*1000,1)}
    except (OSError,ValueError) as error:
        return {'address':server,'ok':False,'error':str(error)}

def conclusion(checks, hops, reached):
    external=any(item['received'] for item in checks['internet']) or any(item['ok'] for item in checks['tcp'])
    gateway=checks['gateway']['received']>0
    dns_ok=any(item['ok'] for item in checks['dns'])
    if external and not dns_ok and checks['dns_configured']:
        text='External IP connectivity works, but configured IPv4 DNS servers did not answer successfully. A DNS issue is possible.'
    elif external:
        text='External connectivity is available in this sample. This does not guarantee that every website or application works.'
    elif gateway:
        text='The router replies, but all tested external ICMP and TCP checks failed. A problem beyond the local network is possible; these tests cannot locate a specific failed link.'
    else:
        text='Neither the router nor the tested external services replied. Check the adapter, cable/Wi-Fi and router; filtering or routing can also cause these results.'
    partial=[item['address'] for item in checks['internet'] if 0<item['received']<item['sent']]
    if partial: text+=' Some destination ICMP probes received no reply; repeat the test to confirm instability.'
    if not reached: text+=' The recorded trace did not reach the destination; silent hops are not proof of an outage.'
    elif any(not hop['addresses'] for hop in hops): text+=' The destination replied despite silent intermediate hops.'
    return text

def collect_checks(interface):
    source=interface['src_ip']
    servers=[]
    for value in interface.get('dns_servers',[]):
        try: ipaddress.IPv4Address(value)
        except ValueError: continue
        if value not in servers: servers.append(value)
    configured=bool(servers);servers=servers[:3] or ['1.1.1.1']
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        gateway=pool.submit(ping_check,interface['gateway'],source)
        internet=[pool.submit(ping_check,address,source) for address in TARGETS]
        tcp=[pool.submit(tcp_check,address,source) for address in TARGETS]
        dns=[pool.submit(dns_check,address,source) for address in servers]
        return {'gateway':gateway.result(),'internet':[f.result() for f in internet],
                'tcp':[f.result() for f in tcp],'dns':[f.result() for f in dns],
                'dns_configured':configured,'dns_query':'example.com A'}

def diagnose(interface, target, publish, stop=None):
    source=interface['src_ip']; ipaddress.IPv4Address(source)
    servers=[]
    for value in interface.get('dns_servers',[]):
        try: ipaddress.IPv4Address(value)
        except ValueError: continue
        if value not in servers: servers.append(value)
    configured=bool(servers);servers=servers[:3] or ['1.1.1.1']
    publish({'stage':'Checking router, external IPs, TCP and DNS'})
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        gateway=pool.submit(ping_check,interface['gateway'],source)
        internet=[pool.submit(ping_check,address,source) for address in TARGETS]
        tcp=[pool.submit(tcp_check,address,source) for address in TARGETS]
        dns=[pool.submit(dns_check,address,source) for address in servers]
        checks={'gateway':gateway.result(),'internet':[f.result() for f in internet],
                'tcp':[f.result() for f in tcp],'dns':[f.result() for f in dns],
                'dns_configured':configured,'dns_query':'example.com A'}
    publish({'checks':checks,'stage':'Tracing route'})
    hops=[];reached=False
    for ttl in range(1,25):
        if stop and stop.is_set():break
        replies=[];statuses=[]
        for _ in range(3):
            if stop and stop.is_set():break
            status,latency,address=probe(target,source,ttl)
            statuses.append(status)
            if address and status in (0,11013): replies.append((address,latency,status))
        addresses=list(dict.fromkeys(item[0] for item in replies))
        reached=any(item[2]==0 and item[0]==target for item in replies)
        if not statuses:break
        hop={'ttl':ttl,'addresses':addresses,'sent':len(statuses),'received':len(replies),
             'no_reply_percent':round(100*(len(statuses)-len(replies))/len(statuses),1),
             'rtt_ms':round(sum(item[1] for item in replies)/len(replies),1) if replies else None,
             'role':'Destination' if reached else 'Router' if interface['gateway'] in addresses else 'Transit node' if addresses else 'No diagnostic reply',
             'statuses':statuses}
        hops.append(hop);publish({'hops':list(hops),'stage':f'Tracing hop {ttl} / 24'})
        if reached: break
    result={'checks':checks,'hops':hops,'reached':reached,'summary':conclusion(checks,hops,reached),
            'finished_at':datetime.now(timezone.utc).isoformat(),'stage':'Complete'}
    publish(result)
    return result

def text_report(job):
    lines=['NetHawk network diagnostics',f"Time: {job.get('started_at')}",
           f"Adapter: {job.get('name')} | Source: {job.get('source')} | Gateway: {job.get('gateway')}",
           f"Destination: {job.get('target')}",job.get('summary',job.get('stage','')),
           'RTT is round-trip to each responder, not the delay of an individual link.',
           'Missing intermediate ICMP replies can be filtering/rate limiting. Registry ownership does not identify a physical backbone or failed equipment.']
    checks=job.get('checks',{})
    if checks:
        lines.append('Router: '+str(checks['gateway']))
        for key in ('internet','tcp','dns'): lines.append(key.upper()+': '+str(checks[key]))
        lines.append('DNS configured on adapter: '+str(checks['dns_configured']))
    for hop in job.get('hops',[]):
        lines.append(f"Hop {hop['ttl']}: {', '.join(hop['addresses']) or '*'} | RTT {hop['rtt_ms']} ms | No reply {hop['no_reply_percent']}% ({hop['received']}/{hop['sent']}) | {hop['role']}")
    for address,identity in job.get('identities',{}).items():
        for network in identity.get('networks',[]):lines.append(f"Network {address}: AS{network['asn']} {network['name']} | {network['url']}")
    if job.get('edge'):lines.append('Cloudflare HTTPS edge: '+str(job['edge']))
    if job.get('provider'):lines.append('Egress network (may be VPN/transit): '+str(job['provider']))
    if job.get('aggregate'):lines.append('Long-test aggregate: '+str(job['aggregate']))
    for sample in job.get('samples',[]):lines.append('Sample: '+str(sample))
    lines.append('Physical data center is only reported where the service explicitly identifies its edge. Network names use RIPE registry/BGP data.')
    return '\n'.join(lines)
