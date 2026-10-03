"""Timed monitoring with source-bound probes and aggregate evidence."""
import concurrent.futures
import time
from datetime import datetime,timezone
from network_diagnostics import diagnose,collect_checks,probe

def add_count(totals,key,item):
    row=totals.setdefault(key,{'sent':0,'received':0,'rtt_sum':0,'addresses':[]})
    row['sent']+=item['sent'];row['received']+=item['received']
    if item['rtt_ms'] is not None:row['rtt_sum']+=item['rtt_ms']*item['received']
    for address in item.get('addresses',[item.get('address')]):
        if address and address not in row['addresses']:row['addresses'].append(address)
    row['no_reply_percent']=round(100*(row['sent']-row['received'])/row['sent'],1)
    row['rtt_ms']=round(row['rtt_sum']/row['received'],1) if row['received'] else None

def route_sample(target,source,ttl):
    replies=[];statuses=[]
    for _ in range(3):
        status,rtt,address=probe(target,source,ttl);statuses.append(status)
        if address and status in (0,11013):replies.append((address,rtt))
    return {'ttl':ttl,'sent':3,'received':len(replies),'addresses':list(dict.fromkeys(row[0] for row in replies)),
            'rtt_ms':round(sum(row[1] for row in replies)/len(replies),1) if replies else None,'statuses':statuses}

def run_session(interface,target,publish,minutes,lookup,stop):
    initial=diagnose(interface,target,publish,stop)
    samples=[];endpoints={};hops={};failed_cycles=0
    if minutes and not stop.is_set():
        start=time.monotonic();deadline=start+minutes*60
        publish({'finished_at':None,'stage':'Monitoring','monitor_started_at':datetime.now(timezone.utc).isoformat()})
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            while time.monotonic()<deadline and not stop.is_set():
                checks=collect_checks(interface)
                tasks=[pool.submit(route_sample,target,interface['src_ip'],ttl) for ttl in range(1,len(initial['hops'])+1)]
                route=[future.result() for future in tasks]
                sample={'time':datetime.now(timezone.utc).isoformat(),'checks':checks,'hops':route}
                samples.append(sample)
                add_count(endpoints,'router',checks['gateway'])
                for item in checks['internet']:add_count(endpoints,item['address'],item)
                for item in route:add_count(hops,str(item['ttl']),item)
                external=any(item['received'] for item in checks['internet']) or any(item['ok'] for item in checks['tcp'])
                if not external:failed_cycles+=1
                elapsed=round(time.monotonic()-start,1)
                aggregate={'endpoints':endpoints,'hops':hops,'cycles':len(samples),'failed_cycles':failed_cycles,'elapsed_seconds':elapsed}
                summary=f"{len(samples)} monitoring cycles recorded; {failed_cycles} cycles had no external ICMP or TCP response. Intermediate missing replies are not proof of link failure."
                publish({'checks':checks,'samples':list(samples),'aggregate':aggregate,'summary':summary,
                         'stage':f'Monitoring · {int(elapsed)} / {minutes*60}s','elapsed_seconds':elapsed})
                stop.wait(min(10,max(0,deadline-time.monotonic())))
        if samples:
            aggregate['elapsed_seconds']=round(time.monotonic()-start,1)
            publish({'aggregate':aggregate,'elapsed_seconds':aggregate['elapsed_seconds']})
    if lookup and not stop.is_set():
        from network_identity import enrich
        publish({'stage':'Identifying networks and Cloudflare edge'})
        observed=initial['hops']+[hop for sample in samples for hop in sample['hops']]
        publish(enrich(observed,interface['src_ip'],stop))
    publish({'stage':'Stopped' if stop.is_set() else 'Complete','stopped':stop.is_set(),
             'finished_at':datetime.now(timezone.utc).isoformat()})
