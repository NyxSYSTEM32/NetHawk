import sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import network_diagnostics as nd
import app
from diagnostic_history import ReportStore
test_folder=tempfile.TemporaryDirectory()
app.report_store=ReportStore(test_folder.name)
info=app.make_interface_state('test','Test adapter','Ethernet','192.0.2.1','192.0.2.2',1)
info['dns_servers']=['192.0.2.1']
updates=[]
def fake_probe(target,source,ttl=128):
    assert source=='192.0.2.2'
    if ttl==128:return (0,0.0,target)
    if ttl==1:return (11013,1.0,'192.0.2.1')
    if ttl==2:return (11010,0,None)
    return (0,10.0,target)
with patch.object(nd,'probe',fake_probe),patch.object(nd,'tcp_check',lambda *args:{'address':args[0],'ok':True,'rtt_ms':1}),patch.object(nd,'dns_check',lambda *args:{'address':args[0],'ok':True,'rtt_ms':1}):
    nd.diagnose(info,'8.8.8.8',updates.append)
result=updates[-1]
assert result['reached'] and len(result['hops'])==3
assert result['hops'][1]['addresses']==[]
assert 'despite silent intermediate hops' in result['summary']
assert result['checks']['gateway']['rtt_ms']==0
checks=result['checks'];checks['dns'][0]['ok']=False
assert 'DNS issue is possible' in nd.conclusion(checks,result['hops'],True)
for item in checks['internet']:item['received']=0
for item in checks['tcp']:item['ok']=False
assert 'beyond the local network is possible' in nd.conclusion(checks,[],False)
checks['gateway']['received']=0
assert 'Check the adapter' in nd.conclusion(checks,[],False)
class HeldThread:
    def __init__(self,target,**kwargs):self.target=target
    def start(self):pass
client=app.app.test_client();app.interfaces_state={'test':info};app.diagnostic_jobs.clear()
assert client.post('/api/diagnostics',json=[]).status_code==400
assert client.post('/api/diagnostics',json={'interface':'test','target':'127.0.0.1'}).status_code==400
assert client.post('/api/diagnostics',json={'interface':'missing'}).status_code==404
with patch('app.threading.Thread',HeldThread):
    response=client.post('/api/diagnostics',json={'interface':'test'})
    assert response.status_code==202
    ident=response.json['id']
    assert client.post('/api/diagnostics',json={'interface':'test'}).status_code==409
assert client.get('/api/diagnostics/'+ident).json['source']=='192.0.2.2'
assert client.get('/api/diagnostics/'+ident+'/report').status_code==409
app.diagnostic_jobs[ident].update(result,running=False)
report=client.get('/api/diagnostics/'+ident+'/report')
assert report.status_code==200 and b'Hop 2: *' in report.data
assert client.get('/api/diagnostics/unknown').status_code==404
print('PASS: silent hops, zero RTT, DNS/upstream/local conclusions, source binding, validation, active-run limit and report export')
updates=[]
with patch.object(nd,'probe',lambda *args:(11010,0,None)),patch.object(nd,'tcp_check',lambda *args:{'address':args[0],'ok':False}),patch.object(nd,'dns_check',lambda *args:{'address':args[0],'ok':False}):
    nd.diagnose(info,'8.8.8.8',updates.append)
assert len(updates[-1]['hops'])==24 and not updates[-1]['reached']
assert 'not proof of an outage' in updates[-1]['summary']
class ImmediateThread:
    def __init__(self,target,**kwargs):self.target=target
    def start(self):self.target()
with patch('app.threading.Thread',ImmediateThread),patch('diagnostic_session.run_session',side_effect=RuntimeError('probe failed')):
    response=client.post('/api/diagnostics',json={'interface':'test'})
assert response.status_code==202
failed=client.get('/api/diagnostics/'+response.json['id']).json
assert not failed['running'] and failed['error']=='probe failed'
print('PASS: 24-hop bound and worker failure releases active-run slot')
