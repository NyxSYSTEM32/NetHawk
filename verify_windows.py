import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
from unittest.mock import patch
assert app.run_ping('127.0.0.1','') == (True,0.0)
with patch('windows_network.probe',return_value=(11003,0,'192.0.2.1')):
    assert app.run_ping('8.8.8.8','') == (False,0.0)
with patch('windows_network.probe',side_effect=[(11013,1,'192.0.2.1'),(0,16,'8.8.8.8')]):
    assert 'Reached Destination' in app.run_traceroute('test')
interfaces=app.detect_interfaces()
assert interfaces
for key,info in interfaces.items():
    print(info['name'], 'gateway:', app.run_ping(info['gateway'],key,info['src_ip']), 'internet:', app.run_ping('8.8.8.8',key,info['src_ip']))
app.interfaces_state.update(interfaces)
client=app.app.test_client()
for route in ['/', '/api/status','/api/logs','/api/export-logs','/api/version','/api/update_status']:
    assert client.get(route).status_code==200,route
assert client.post('/api/speedtest',json={}).status_code==400
assert client.post('/api/speedtest',json={'interface':'invalid'}).status_code==404
with patch.object(sys,'frozen',True,create=True):
    assert client.post('/api/do_update').status_code==501
assert client.get('/api/status').status_code==200
import tui_app,webview,speedtest
print('PASS: ICMP, error status, per-source probes, trace, dashboard/API, frozen updater, imports')

class ImmediateThread:
    def __init__(self, target, args=(), **kwargs):
        self.target, self.args = target, args
    def start(self):
        self.target(*self.args)

class FakeSpeedtest:
    def __init__(self, source_address, **kwargs):
        assert source_address == next(iter(interfaces.values()))['src_ip']
        self.results = type('Results', (), {'ping': 10})()
    def get_best_server(self): pass
    def download(self): return 100000000
    def upload(self): return 20000000

with patch('app.threading.Thread', ImmediateThread), patch('speedtest.Speedtest', FakeSpeedtest):
    assert client.post('/api/speedtest',json={'interface':next(iter(interfaces))}).status_code == 200
    status = next(iter(app.interfaces_state.values()))['status']
    assert status['speed_down'] == 100 and status['speed_up'] == 20
    assert not status['speedtest_running']
print('PASS: speedtest source binding, results and completion with mocked service')
