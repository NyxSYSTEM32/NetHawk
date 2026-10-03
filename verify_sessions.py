import json,tempfile,threading
from pathlib import Path
from unittest.mock import patch
import diagnostic_session as session
import network_identity as identity
from diagnostic_history import ReportStore

def job(number,running=False):
    return {'id':f'{number:024x}','name':'Test adapter','running':running,'stage':'Monitoring','started_at':'2026-10-03T00:00:00Z'}

with tempfile.TemporaryDirectory() as folder:
    store=ReportStore(folder,limit=2)
    store.save(job(1));store.save(job(2,True));store.save(job(3))
    assert len(list(Path(folder).glob('*.json')))==2
    loaded=store.load();assert len(loaded)==2
    for value in loaded.values():assert not value['running']
    assert loaded[job(2)['id']]['stage']=='Interrupted'
    Path(folder,'broken.json').write_text('invalid')
    assert len(store.load())==2
    try:store.save({'id':'../outside'})
    except ValueError:pass
    else:raise AssertionError('Unsafe report ID accepted')

with patch.object(identity,'fetch') as fetch:
    assert identity.lookup_address('192.168.1.1')['networks']==[]
    fetch.assert_not_called()
identity._cache.clear()
with patch.object(identity,'fetch',return_value=json.dumps({'data':{'resource':'8.8.8.0/24','asns':[{'asn':15169,'holder':'Google LLC'}]}})) as fetch:
    result=identity.lookup_address('8.8.8.8','192.0.2.2')
    assert result['networks'][0]['url']=='https://stat.ripe.net/AS15169'
    identity.lookup_address('8.8.8.8','192.0.2.2');assert fetch.call_count==1
identity._cache.clear()
def fake_fetch(host,path,source,limit=1_000_000):
    assert source=='192.0.2.2'
    if host=='1.1.1.1':return 'colo=KBP\nip=8.8.8.8\n'
    if host=='www.cloudflarestatus.com':return json.dumps({'components':[{'name':'Kyiv, Ukraine - (KBP)'}]})
    return json.dumps({'data':{'asns':[{'asn':15169,'holder':'Google LLC'}]}})
with patch.object(identity,'fetch',fake_fetch):
    result=identity.enrich([{'addresses':['192.168.1.1','8.8.8.8']}],'192.0.2.2',threading.Event())
    assert result['edge']['name']=='Kyiv, Ukraine - (KBP)'
    assert 'not a DNS' in result['edge']['scope']
    assert result['provider']['networks'][0]['asn']==15169

class Clock:
    value=0
    def monotonic(self):return self.value
class Stop:
    stopped=False
    def is_set(self):return self.stopped
    def wait(self,seconds):clock.value+=seconds
clock=Clock();stop=Stop();updates=[];rounds=0
def checks(info):
    global rounds
    rounds+=1
    ok=rounds!=2
    row={'address':'8.8.8.8','sent':3,'received':3 if ok else 0,'rtt_ms':10 if ok else None}
    return {'gateway':dict(row,address='192.0.2.1'),'internet':[row],'tcp':[{'ok':ok}],'dns':[{'ok':True}]}
def trace(info,target,publish,stop):
    return {'hops':[{'ttl':1,'addresses':['192.0.2.1']},{'ttl':2,'addresses':[target]}]}
def route(target,source,ttl):
    assert source=='192.0.2.2'
    return {'ttl':ttl,'addresses':[target],'sent':3,'received':3,'rtt_ms':0}
with patch.object(session,'diagnose',trace),patch.object(session,'collect_checks',checks),patch.object(session,'route_sample',route),patch.object(session.time,'monotonic',clock.monotonic):
    session.run_session({'src_ip':'192.0.2.2'},'8.8.8.8',updates.append,1,False,stop)
aggregate=next(update['aggregate'] for update in reversed(updates) if 'aggregate' in update)
assert aggregate['cycles']==6 and aggregate['failed_cycles']==1
assert aggregate['endpoints']['8.8.8.8']['sent']==18
assert aggregate['endpoints']['8.8.8.8']['received']==15
assert aggregate['hops']['1']['rtt_ms']==0
assert updates[-1]['stage']=='Complete'
stop.stopped=True;updates=[]
with patch.object(session,'diagnose',trace):
    session.run_session({'src_ip':'192.0.2.2'},'8.8.8.8',updates.append,10,False,stop)
assert updates[-1]['stage']=='Stopped'
print('PASS: retention/restart recovery, safe filenames, private-IP exclusion, cached ASN profiles, verified edge scope, 1-minute aggregation and cancellation')
