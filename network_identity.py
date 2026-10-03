"""Registry ownership and an independently measured Cloudflare HTTPS edge."""
import http.client
import ipaddress
import json
import re
import ssl
import threading
import time
from urllib.parse import urlencode

_cache={};_lock=threading.Lock()
OFFICIAL_SITES={15895:('kyivstar','https://kyivstar.ua/'),15169:('google','https://www.google.com/'),
                13335:('cloudflare','https://www.cloudflare.com/'),19281:('quad9','https://quad9.net/')}

def fetch(host,path,source=None,limit=1_000_000):
    connection=http.client.HTTPSConnection(host,timeout=4,context=ssl.create_default_context(),source_address=(source,0) if source else None)
    try:
        connection.request('GET',path,headers={'User-Agent':'NetHawk/2.1.0','Accept':'application/json, text/plain'})
        response=connection.getresponse()
        if response.status!=200:raise OSError(f'Lookup service returned HTTP {response.status}')
        body=response.read(limit+1)
        if len(body)>limit:raise ValueError('Lookup response too large')
        return body.decode('utf-8')
    finally:connection.close()

def lookup_address(address,source=None):
    ip=ipaddress.ip_address(address)
    if not ip.is_global:return {'address':address,'networks':[],'status':'Private or reserved address'}
    with _lock:
        cached=_cache.get(address)
        if cached and time.monotonic()-cached[0]<cached[2]:return dict(cached[1])
    try:
        response=json.loads(fetch('stat.ripe.net','/data/prefix-overview/data.json?'+urlencode({'resource':address}),source))
        data=response['data'];networks=[]
        for entry in data.get('asns',[]):
            asn=int(entry['asn'])
            if not 0<asn<2**32:continue
            networks.append({'asn':asn,'name':str(entry.get('holder') or f'AS{asn}'),
                             'url':f'https://stat.ripe.net/AS{asn}'})
            known=OFFICIAL_SITES.get(asn)
            if known and known[0] in networks[-1]['name'].lower():networks[-1]['website']=known[1]
        result={'address':address,'prefix':data.get('resource'),'networks':networks,
                'status':'Registry/BGP information' if networks else 'Network name unavailable'}
        ttl=3600
    except (OSError,ValueError,KeyError,TypeError,http.client.HTTPException) as error:
        result={'address':address,'networks':[],'status':'Lookup unavailable','error':str(error)};ttl=60
    with _lock:_cache[address]=(time.monotonic(),result,ttl)
    return dict(result)

def cloudflare_edge(source):
    try:
        trace=dict(line.split('=',1) for line in fetch('1.1.1.1','/cdn-cgi/trace',source,8192).splitlines() if '=' in line)
        code=trace.get('colo','')
        if not re.fullmatch(r'[A-Z]{3}',code):raise ValueError('Edge identifier unavailable')
        result={'code':code,'name':f'Cloudflare {code}','url':'https://www.cloudflarestatus.com/',
                'scope':'Cloudflare HTTPS request to 1.1.1.1; not a DNS or other-site route',
                'observed_at':time.time(),'public_ip':trace.get('ip')}
        try:
            with _lock:cached=_cache.get('cloudflare_locations')
            if cached and time.monotonic()-cached[0]<3600:components=cached[1]
            else:
                components=json.loads(fetch('www.cloudflarestatus.com','/api/v2/components.json',source))['components']
                with _lock:_cache['cloudflare_locations']=(time.monotonic(),components,3600)
            for component in components:
                if f'({code})' in component.get('name',''):
                    result['name']=component['name'];break
        except (OSError,ValueError,KeyError,http.client.HTTPException):pass
        return result
    except (OSError,ValueError,http.client.HTTPException) as error:
        return {'name':'Cloudflare edge unavailable','error':str(error),'scope':'Separate HTTPS check'}

def enrich(hops, source, stop):
    import concurrent.futures
    edge=cloudflare_edge(source) if not stop.is_set() else {'name':'Not checked'}
    addresses=list(dict.fromkeys(address for hop in hops for address in hop['addresses']))
    egress=edge.get('public_ip')
    try:
        if egress and ipaddress.ip_address(egress).is_global:addresses.append(egress)
        else:egress=None
    except ValueError:egress=None
    identities={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        pending={pool.submit(lookup_address,address,source):address for address in dict.fromkeys(addresses) if not stop.is_set()}
        for future in concurrent.futures.as_completed(pending):identities[pending[future]]=future.result()
    provider=identities.get(egress,{'networks':[],'status':'Egress network unavailable'})
    return {'identities':identities,'edge':edge,'provider':provider,
            'identity_note':'RIPE registry/BGP ownership may differ from your retail ISP, especially with VPNs. Profile links are registry pages, not inferred official websites.'}
