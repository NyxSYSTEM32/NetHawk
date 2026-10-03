import tempfile
from pathlib import Path
from unittest.mock import patch
import app
from diagnostic_history import ReportStore
class HeldThread:
    def __init__(self,*args,**kwargs):pass
    def start(self):pass
with tempfile.TemporaryDirectory() as folder:
    app.report_store=ReportStore(folder);app.diagnostic_jobs.clear();app.diagnostic_stops.clear()
    info=app.make_interface_state('test','Test adapter','Ethernet','192.0.2.1','192.0.2.2',1)
    app.interfaces_state={'test':info};client=app.app.test_client()
    for body in [{'interface':'test','minutes':2},{'interface':'test','minutes':True},{'interface':'test','lookup':'yes'}]:
        assert client.post('/api/diagnostics',json=body).status_code==400
    with patch('app.threading.Thread',HeldThread):
        started=client.post('/api/diagnostics',json={'interface':'test','minutes':5,'lookup':False})
    assert started.status_code==202;ident=started.json['id']
    assert Path(folder,ident+'.json').exists()
    assert client.get('/api/diagnostics/history').json['reports'][0]['minutes']==5
    assert client.post('/api/diagnostics/'+ident+'/stop').status_code==200
    assert app.diagnostic_stops[ident].is_set()
    assert client.post('/api/diagnostics/unknown/stop').status_code==404
    recovered=app.report_store.load()[ident]
    assert recovered['stage']=='Interrupted' and not recovered['running']
    app.diagnostic_jobs[ident].update(running=False,stage='Stopped')
    response=client.get('/api/diagnostics/'+ident+'/report?format=json')
    assert response.status_code==200 and response.json['minutes']==5
    with patch('app.threading.Thread',HeldThread),patch.object(app.report_store,'save',side_effect=OSError('Disk unavailable')):
        started=client.post('/api/diagnostics',json={'interface':'test'})
    assert started.status_code==202
    assert 'Disk unavailable' in client.get('/api/diagnostics/'+started.json['id']).json['persistence_error']
print('PASS: duration/options validation, snapshots, stop endpoint, history, interrupted recovery, JSON export and visible save failure')
