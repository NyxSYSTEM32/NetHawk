import os
import subprocess
import threading
import time
import re
import json
import urllib.request
from urllib.error import HTTPError
import zipfile
import shutil
import sys
import platform
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, Response

app = Flask(__name__)
IS_WINDOWS = platform.system() == "Windows"


def process_options():
    """Keep helper commands invisible when the desktop app runs on Windows."""
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WINDOWS else {}


def resource_path(filename):
    """Return a bundled resource path in PyInstaller builds or the source path."""
    root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, filename)


def app_data_path(filename):
    """Keep mutable data outside the installed application directory on Windows."""
    if IS_WINDOWS:
        root = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "NetHawk")
        os.makedirs(root, exist_ok=True)
        return os.path.join(root, filename)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)

# Global state for all interfaces
# Format: { "enp2s0": { "name": "Ethernet", "gateway": "192.168.0.1", "src_ip": "192.168.0.180", ... } }
interfaces_state = {}
lock = threading.Lock()
update_status = "IDLE"

# Multi-target ping configuration
PING_TARGETS = ["8.8.8.8", "1.1.1.1", "9.9.9.9"]

LOGS_FILE = app_data_path("outages.json")

def load_logs():
    if os.path.exists(LOGS_FILE):
        try:
            with open(LOGS_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_logs(logs):
    # Enforce limit of 50 per day per interface (approximate) and clean up logs older than 7 days
    now = datetime.now()
    week_ago = now - timedelta(days=7)

    # Filter out old logs
    cleaned_logs = []
    for log in logs:
        try:
            log_time = datetime.strptime(log['start_time'], '%Y-%m-%d %H:%M:%S')
            if log_time > week_ago:
                cleaned_logs.append(log)
        except:
            pass

    # Keep only the latest 300 logs total to prevent file bloat
    cleaned_logs = sorted(cleaned_logs, key=lambda x: x['start_time'], reverse=True)[:300]

    try:
        with open(LOGS_FILE, 'w') as f:
            json.dump(cleaned_logs, f, indent=4)
    except Exception as e:
        print("Error saving logs:", e)


outage_logs = load_logs()


def play_alert(sound_type):
    """Play sound alert. sound_type: 'offline' or 'online'"""
    if IS_WINDOWS:
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONHAND if sound_type == 'offline' else winsound.MB_OK)
            return
        except Exception:
            pass
    try:
        if sound_type == 'offline':
            # Warning sound
            subprocess.run(["paplay", "/usr/share/sounds/freedesktop/stereo/dialog-warning.oga"],
                          stderr=subprocess.DEVNULL, timeout=3)
        else:
            # Success sound
            subprocess.run(["paplay", "/usr/share/sounds/freedesktop/stereo/dialog-information.oga"],
                          stderr=subprocess.DEVNULL, timeout=3)
    except Exception:
        try:
            # Fallback to terminal bell
            print('\a', flush=True)
        except:
            pass

def interface_type(name):
    name = name.lower()
    if any(token in name for token in ("wi-fi", "wifi", "wlan", "wireless")):
        return "Wi-Fi"
    if any(token in name for token in ("usb", "mobile", "tether", "wwan", "enx")):
        return "USB / Mobile"
    if any(token in name for token in ("ethernet", "enp", "eth")):
        return "Ethernet (RJ-45)"
    return "Unknown"


def detect_interfaces():
    if IS_WINDOWS:
        try:
            command = (
                "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); "
                "Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -ne $null } | "
                "ForEach-Object { [PSCustomObject]@{ "
                "InterfaceAlias = $_.InterfaceAlias; InterfaceIndex = $_.InterfaceIndex; "
                "SourceIP = @($_.IPv4Address | Where-Object { -not $_.SkipAsSource } | ForEach-Object { $_.IPAddress })[0]; "
                "Gateway = @($_.IPv4DefaultGateway | ForEach-Object { $_.NextHop })[0]; "
                "Metric = $_.NetIPv4Interface.InterfaceMetric; "
                "DNSServers = @($_.DNSServer.ServerAddresses); "
                "Description = $_.NetAdapter.InterfaceDescription } } | ConvertTo-Json -Compress"
            )
            output = subprocess.check_output(
                ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", command],
                stderr=subprocess.DEVNULL, timeout=15,
                **process_options(),
            ).decode("utf-8-sig")
            configs = json.loads(output) if output.strip() else []
            if isinstance(configs, dict):
                configs = [configs]

            detected = {}
            for config in configs:
                name = config.get("InterfaceAlias") or "Unknown adapter"
                src_ip = config.get("SourceIP")
                gateway = config.get("Gateway")
                if not gateway:
                    continue
                dev = str(config.get("InterfaceIndex", name))
                kind = interface_type(name + " " + (config.get("Description") or ""))
                detected[dev] = make_interface_state(dev, name, kind, gateway, src_ip, config.get("Metric") or 0)
                detected[dev]['dns_servers'] = config.get('DNSServers') or []
            return detected
        except Exception:
            return {}

    try:
        output = subprocess.check_output(["ip", "route"]).decode('utf-8')
        lines = output.split('\n')

        detected = {}
        for line in lines:
            if line.startswith("default"):
                # default via 192.168.0.1 dev enp2s0 proto dhcp src 192.168.0.180 metric 20100
                parts = line.split()
                if "via" in parts and "dev" in parts:
                    gw = parts[parts.index("via") + 1]
                    dev = parts[parts.index("dev") + 1]

                    src_ip = None
                    if "src" in parts:
                        src_ip = parts[parts.index("src") + 1]

                    metric = 99999
                    if "metric" in parts:
                        metric = int(parts[parts.index("metric") + 1])

                    iface_type = interface_type(dev)
                    detected[dev] = make_interface_state(dev, dev, iface_type, gw, src_ip, metric)
        return detected
    except Exception:
        return {}

def make_interface_state(dev, display_name, iface_type, gateway, src_ip, metric):
    return {
        "id": dev,
        "name": f"{iface_type} ({display_name})",
        "type": iface_type,
        "gateway": gateway,
        "src_ip": src_ip,
        "metric": metric,
        "status": {
            'global_ping': 'Unknown', 'gateway_ping': 'Unknown', 'global_latency': 0.0,
            'internet_status': 'Unknown', 'last_outage': None, 'traceroute_result': '--',
            'speed_down': 0.0, 'speed_up': 0.0, 'speed_ping': 0.0,
            'speedtest_running': False, 'speedtest_error': None,
        },
    }


def run_ping(target, interface, source_ip=None):
    if IS_WINDOWS:
        from windows_network import probe
        try:
            status, latency, _ = probe(target, source_ip)
            return status == 0, latency if status == 0 else 0.0
        except (OSError, ValueError):
            return False, 0.0
    try:
        if IS_WINDOWS:
            command = ["ping", "-n", "1", "-w", "1000"]
            if source_ip:
                command.extend(["-S", source_ip])
            command.append(target)
        else:
            command = ["ping", "-I", interface, "-c", "1", "-W", "1", target]
        output = subprocess.check_output(command, stderr=subprocess.STDOUT, **process_options()).decode('utf-8', errors='replace')
        match = re.search(r'time[=<]([\d.]+)\s*ms', output, re.IGNORECASE)
        if match:
            return True, float(match.group(1))
        return True, 0.0
    except (subprocess.CalledProcessError, OSError):
        return False, 0.0

def run_traceroute(interface):
    if IS_WINDOWS:
        from windows_network import probe
        with lock:
            source = interfaces_state.get(interface, {}).get('src_ip')
        last_hop = "Unknown"
        for ttl in range(1, 16):
            try:
                status, _, address = probe("8.8.8.8", source, ttl)
            except (OSError, ValueError):
                break
            if address:
                last_hop = address
            if status == 0:
                return "Reached Destination (8.8.8.8)"
            if address and status != 11013:
                break
        return last_hop
    for ttl in range(1, 16):
        try:
            out = subprocess.check_output(
                ["ping", "-I", interface, "-c", "1", "-W", "1", "-t", str(ttl), "-n", "8.8.8.8"],
                stderr=subprocess.STDOUT
            ).decode('utf-8')
            match = re.search(r'From ([\d\.]+)', out)
            if match:
                ip = match.group(1)
                if ip == '8.8.8.8':
                    return "Reached Destination (8.8.8.8)"
                # If we get "Time to live exceeded" from an intermediate router, continue probing
                if "exceeded" in out.lower():
                    continue
                # If it's another error (Destination Net Unreachable)
                return ip

             # If standard ping reply (success)
            if "time=" in out and "8.8.8.8" in out:
                return "Reached Destination (8.8.8.8)"

        except subprocess.CalledProcessError as e:
            out = e.output.decode('utf-8')
            match = re.search(r'From ([\d\.]+)', out)
            if match:
                if "exceeded" in out.lower():
                    continue
                return match.group(1) # died here
    return "Unknown"

def interface_monitor(dev, info):
    global outage_logs
    is_offline = False
    gw = info['gateway']
    current_outage_start = None

    while True:
        with lock:
            if interfaces_state.get(dev) is not info:
                return # Kill thread if interface was disconnected

        # Multi-target ping
        ping_results = {}
        any_ok = False
        best_lat = 9999.0

        for target in PING_TARGETS:
            ok, lat = run_ping(target, dev, info['src_ip'])
            ping_results[target] = {"ok": ok, "latency": round(lat, 2)}
            if ok:
                any_ok = True
                if 0 < lat < best_lat:
                    best_lat = lat

        glob_ok = any_ok
        glob_lat = best_lat if any_ok and best_lat != 9999.0 else 0.0

        gw_ok, gw_lat = run_ping(info['gateway'], dev, info['src_ip'])

        with lock:
            info['status']['global_ping'] = 'OK' if glob_ok else 'FAIL'
            info['status']['gateway_ping'] = 'OK' if gw_ok else 'FAIL'
            info['status']['global_latency'] = glob_lat
            info['status']['ping_targets'] = ping_results

            if glob_ok:
                info['status']['internet_status'] = 'Online'

                # If we just recovered, finalize the log entry
                if is_offline:
                    play_alert('online')

                if is_offline and current_outage_start:
                    end_time = datetime.now()
                    duration = str(end_time - current_outage_start).split('.')[0] # HH:MM:SS

                    new_log = {
                        'interface': info['name'],
                        'start_time': current_outage_start.strftime('%Y-%m-%d %H:%M:%S'),
                        'end_time': end_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'duration': duration,
                        'died_at': info['status']['traceroute_result']
                    }
                    outage_logs.insert(0, new_log)
                    save_logs(outage_logs)
                    current_outage_start = None

                is_offline = False
            else:
                if not is_offline:
                    info['status']['internet_status'] = 'Offline'
                    play_alert('offline')
                    current_outage_start = datetime.now()
                    info['status']['last_outage'] = current_outage_start.strftime('%Y-%m-%d %H:%M:%S')
                    info['status']['traceroute_result'] = "Tracing..."

                    def trace(iface, state_dict):
                        res = run_traceroute(iface)
                        with lock:
                            state_dict['status']['traceroute_result'] = res

                    threading.Thread(target=trace, args=(dev, info), daemon=True).start()
                    is_offline = True

        time.sleep(2)

def dynamic_interface_discovery():
    global interfaces_state
    while True:
        current_ifaces = detect_interfaces()

        with lock:
            # Add new interfaces
            for dev, info in current_ifaces.items():
                if dev not in interfaces_state or any(interfaces_state[dev][key] != info[key] for key in ('src_ip', 'gateway')):
                    interfaces_state[dev] = info
                    threading.Thread(target=interface_monitor, args=(dev, interfaces_state[dev]), daemon=True).start()

                elif 'dns_servers' in info:
                    interfaces_state[dev]['dns_servers'] = info['dns_servers']
            # Remove disconnected interfaces
            to_remove = [dev for dev in interfaces_state if dev not in current_ifaces]
            for dev in to_remove:
                del interfaces_state[dev]

        time.sleep(5)

def init_monitors():
    threading.Thread(target=dynamic_interface_discovery, daemon=True).start()

@app.route('/')
def dashboard():
    return render_template('index.html')

APPEARANCE_FILE = app_data_path('appearance.json')
appearance_lock = threading.Lock()


def read_appearance():
    defaults = {'glass': 65, 'theme': 'titanium', 'background': 'aurora'}
    try:
        with open(APPEARANCE_FILE, encoding='utf-8') as stream:
            data = json.load(stream)
        if isinstance(data, dict):
            if type(data.get('glass')) is int and 0 <= data['glass'] <= 100:
                defaults['glass'] = data['glass']
            if data.get('theme') in ('titanium', 'ocean', 'violet', 'amber'):
                defaults['theme'] = data['theme']
            if data.get('background') in ('static', 'aurora', 'waves'):
                defaults['background'] = data['background']
    except (OSError, ValueError):
        pass
    return defaults


@app.route('/api/appearance', methods=['GET', 'POST'])
def api_appearance():
    with appearance_lock:
        settings = read_appearance()
        if request.method == 'GET':
            return jsonify(settings)
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not data or set(data) - {'glass', 'theme', 'background'}:
            return jsonify({'error': 'Invalid appearance settings'}), 400
        if 'glass' in data and (type(data['glass']) is not int or not 0 <= data['glass'] <= 100):
            return jsonify({'error': 'Glass intensity must be an integer from 0 to 100'}), 400
        if 'theme' in data and data['theme'] not in ('titanium', 'ocean', 'violet', 'amber'):
            return jsonify({'error': 'Unknown color theme'}), 400
        if 'background' in data and data['background'] not in ('static', 'aurora', 'waves'):
            return jsonify({'error': 'Unknown background effect'}), 400
        settings.update(data)
        try:
            with open(APPEARANCE_FILE + '.tmp', 'w', encoding='utf-8') as stream:
                json.dump(settings, stream)
            os.replace(APPEARANCE_FILE + '.tmp', APPEARANCE_FILE)
        except OSError:
            return jsonify({'error': 'Could not save appearance'}), 500
        return jsonify(settings)


@app.route('/api/status')
def api_status():
    with lock:
        # Sort so Ethernet is always first (lowest metric usually means primary, but we'll sort by type and metric)
        sorted_ifaces = sorted(list(interfaces_state.values()), key=lambda x: (0 if 'Ethernet' in x['type'] else 1, x['metric']))
        return jsonify({"interfaces": sorted_ifaces})

# One active run; the latest 50 snapshots survive application restarts.
from diagnostic_history import ReportStore
report_store = ReportStore(app_data_path('diagnostics'))
diagnostic_jobs = report_store.load()
diagnostic_stops = {}
diagnostic_lock = threading.Lock()


@app.route('/api/diagnostics', methods=['POST'])
def start_diagnostics():
    import secrets
    from network_diagnostics import TARGETS
    from diagnostic_session import run_session
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('interface'), str):
        return jsonify({'error': 'Select a network adapter'}), 400
    target = data.get('target', '8.8.8.8')
    if target not in TARGETS:
        return jsonify({'error': 'Choose one of the supported destinations'}), 400
    minutes = data.get('minutes', 0)
    lookup = data.get('lookup', True)
    if type(minutes) is not int or minutes not in (0, 1, 5, 10) or type(lookup) is not bool:
        return jsonify({'error': 'Choose Quick, 1, 5 or 10 minutes and a valid lookup setting'}), 400
    if not IS_WINDOWS:
        return jsonify({'error': 'Detailed diagnostics currently supports Windows IPv4'}), 501
    with lock:
        info = interfaces_state.get(data['interface'])
        if not info:
            return jsonify({'error': 'Adapter is no longer available'}), 404
        info = dict(info)
    if not info.get('src_ip') or not info.get('gateway'):
        return jsonify({'error': 'Adapter requires an IPv4 address and gateway'}), 400
    with diagnostic_lock:
        active = next((job for job in diagnostic_jobs.values() if job['running']), None)
        if active:
            return jsonify({'error': 'A diagnostic run is already active', 'id': active['id']}), 409
        while len(diagnostic_jobs) >= 50:
            diagnostic_jobs.pop(next(iter(diagnostic_jobs)))
        ident = secrets.token_hex(12)
        job = {'id': ident, 'running': True, 'interface': info['id'], 'name': info['name'],
               'source': info['src_ip'], 'gateway': info['gateway'], 'target': target,
               'started_at': datetime.utcnow().isoformat()+'Z', 'stage': 'Starting', 'hops': [],
               'minutes': minutes, 'lookup': lookup, 'samples': []}
        diagnostic_jobs[ident] = job
        stop = threading.Event()
        diagnostic_stops[ident] = stop
    def publish(update):
        import copy
        with diagnostic_lock:
            diagnostic_jobs[ident].update(copy.deepcopy(update))
            try:
                diagnostic_jobs[ident].pop('persistence_error', None)
                report_store.save(diagnostic_jobs[ident])
            except (OSError, ValueError) as error:
                diagnostic_jobs[ident]['persistence_error'] = str(error)
    def run():
        try:
            run_session(info, target, publish, minutes, lookup, stop)
        except Exception as error:
            publish({'stage': 'Failed', 'error': str(error)})
        finally:
            publish({'running': False})
            with diagnostic_lock:
                diagnostic_stops.pop(ident, None)
    publish({})
    threading.Thread(target=run, daemon=True).start()
    return jsonify({'id': ident}), 202


@app.route('/api/diagnostics/history')
def diagnostic_history():
    with diagnostic_lock:
        jobs = sorted(diagnostic_jobs.values(), key=lambda job: job.get('started_at', ''), reverse=True)
        return jsonify({'reports': [{key: job.get(key) for key in ('id','name','target','started_at','stage','running','minutes')} for job in jobs]})


@app.route('/api/diagnostics/<ident>/stop', methods=['POST'])
def stop_diagnostics(ident):
    with diagnostic_lock:
        stop = diagnostic_stops.get(ident)
        if not stop:
            return jsonify({'error': 'No active run with this ID'}), 404
        stop.set()
    return jsonify({'status': 'Stopping; collected evidence will be saved'})


@app.route('/api/diagnostics/<ident>')
def get_diagnostics(ident):
    with diagnostic_lock:
        job = diagnostic_jobs.get(ident)
        if not job:
            return jsonify({'error': 'Report not found; run diagnostics again'}), 404
        return jsonify(job)


@app.route('/api/diagnostics/<ident>/report')
def export_diagnostics(ident):
    from network_diagnostics import text_report
    with diagnostic_lock:
        job = diagnostic_jobs.get(ident)
        if not job:
            return jsonify({'error': 'Report not found'}), 404
        if job['running']:
            return jsonify({'error': 'Wait until diagnostics finishes'}), 409
        if request.args.get('format') == 'json':
            return Response(json.dumps(job, ensure_ascii=False), mimetype='application/json', headers={'Content-Disposition': 'attachment; filename="NetHawk-diagnostics.json"'})
        report = text_report(job)
    return Response(report, mimetype='text/plain', headers={'Content-Disposition': 'attachment; filename="NetHawk-diagnostics.txt"'})


@app.route('/api/speedtest', methods=['POST'])
def api_speedtest():
    data = request.get_json(silent=True) or {}
    dev = data.get('interface')
    if not dev:
        return jsonify({"error": "Interface is required"}), 400

    with lock:
        if dev not in interfaces_state:
            return jsonify({"error": "Interface not found"}), 404
        info = interfaces_state[dev]
        if info['status']['speedtest_running']:
            return jsonify({"status": "Already running"}), 409

        info['status']['speedtest_running'] = True
        info['status']['speedtest_error'] = None

    def run_st(iface, state):
        src_ip = state['src_ip']
        try:
            import speedtest
            state['status']['speedtest_stage'] = 'Selecting server'
            tester = speedtest.Speedtest(source_address=src_ip, secure=True, timeout=8)
            tester.get_best_server()
            state['status']['speedtest_stage'] = 'Download'
            download = tester.download()
            state['status']['speedtest_stage'] = 'Upload'
            upload = tester.upload()
            data = {'download': download, 'upload': upload, 'ping': tester.results.ping}
            with lock:
                state['status']['speed_down'] = round(data['download'] / 1_000_000, 2)
                state['status']['speed_up'] = round(data['upload'] / 1_000_000, 2)
                state['status']['speed_ping'] = round(data['ping'], 2)
        except Exception as e:
            with lock:
                state['status']['speedtest_error'] = str(e)
        finally:
            with lock:
                state['status']['speedtest_running'] = False
                state['status']['speedtest_stage'] = None

    threading.Thread(target=run_st, args=(dev, info), daemon=True).start()
    return jsonify({"status": "Started"})

@app.route('/api/logs')
def api_logs():
    with lock:
        return jsonify({"logs": outage_logs})

@app.route('/api/export-logs')
def export_logs():
    with lock:
        content = "=== NETHAWK OUTAGE LOGS ===\n\n"
        for log in outage_logs:
            content += f"Interface: {log['interface']}\n"
            content += f"Downtime: {log['start_time']} to {log['end_time']} (Duration: {log['duration']})\n"
            content += f"Died at Hop: {log['died_at']}\n"
            content += "-" * 40 + "\n"

    return Response(content, mimetype="text/plain", headers={"Content-Disposition": "attachment;filename=nethawk_outages.txt"})

@app.route('/api/export-logs-json')
def export_logs_json():
    with lock:
        return Response(json.dumps({'format': 'nethawk-logs-v1', 'logs': outage_logs}, ensure_ascii=False, indent=2), mimetype='application/json', headers={'Content-Disposition': 'attachment;filename=nethawk_outages.json'})


@app.route('/api/import-logs', methods=['POST'])
def import_logs():
    global outage_logs
    if request.content_length and request.content_length > 2_000_000:
        return jsonify({'error': 'Maximum file size is 2 MB'}), 413
    data = request.get_json(silent=True)
    logs = data.get('logs') if isinstance(data, dict) else None
    if not isinstance(logs, list) or len(logs) > 3000:
        return jsonify({'error': 'Expected a JSON file containing a logs array (max 3000 entries)'}), 400
    cleaned = []
    keys = ('interface', 'start_time', 'end_time', 'duration', 'died_at')
    try:
        for entry in logs:
            if not isinstance(entry, dict) or any(not isinstance(entry.get(key), str) or len(entry[key]) > 500 for key in keys):
                raise ValueError('Invalid log entry')
            start = datetime.strptime(entry['start_time'], '%Y-%m-%d %H:%M:%S')
            end = datetime.strptime(entry['end_time'], '%Y-%m-%d %H:%M:%S')
            if end < start:
                raise ValueError('Outage ends before it starts')
            cleaned.append({key: entry[key] for key in keys})
    except ValueError as error:
        return jsonify({'error': str(error)}), 400
    with lock:
        before = list(outage_logs)
        unique = {tuple(entry.get(key, '') for key in keys): entry for entry in before + cleaned}
        merged = sorted(unique.values(), key=lambda item: item['start_time'], reverse=True)[:300]
        try:
            with open(LOGS_FILE + '.tmp', 'w', encoding='utf-8') as stream:
                json.dump(merged, stream, ensure_ascii=False, indent=2)
            os.replace(LOGS_FILE + '.tmp', LOGS_FILE)
        except OSError:
            return jsonify({'error': 'Could not save imported logs'}), 500
        outage_logs = merged
    return jsonify({'status': 'Imported', 'count': len(merged), 'added': len(set(unique) - {tuple(entry.get(key, '') for key in keys) for entry in before})})


# --- OTA UPDATE SYSTEM ---
GITHUB_USER = "NyxSYSTEM32" # Change to your actual GitHub username
GITHUB_REPO = "NetHawk"
VERSION_FILE = resource_path("version.json")

@app.route('/api/version')
def api_version():
    try:
        with open(VERSION_FILE, 'r') as f:
            data = json.load(f)
            return jsonify(data)
    except Exception:
        return jsonify({"version": "2.0.0"})

@app.route('/api/check_update')
def api_check_update():
    try:
        with open(VERSION_FILE, encoding='utf-8') as stream:
            local_data = json.load(stream)
        release_url = f'https://github.com/{GITHUB_USER}/{GITHUB_REPO}/releases'
        req = urllib.request.Request(f'https://api.github.com/repos/{GITHUB_USER}/{GITHUB_REPO}/releases/latest', headers={'User-Agent': 'NetHawk-Updater'})
        download_url = None
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                release = json.load(response)
            remote_data = {'version': release['tag_name'].lstrip('v'), 'release_notes': release.get('body', '')}
            prefix = f'https://github.com/{GITHUB_USER}/{GITHUB_REPO}/releases/download/'
            for asset in release.get('assets', []):
                name = asset.get('name', '').lower()
                url = asset.get('browser_download_url', '')
                if 'windows' in name and name.endswith('.zip') and url.startswith(prefix):
                    download_url = url
                    break
        except HTTPError as error:
            if error.code != 404:
                raise
            req = urllib.request.Request(f'https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/main/version.json', headers={'User-Agent':'NetHawk-Updater'})
            with urllib.request.urlopen(req, timeout=8) as response:
                remote_data = json.load(response)
        version_key = lambda value: tuple(int(part) for part in str(value).split('.')[:3])
        is_newer = version_key(remote_data['version']) > version_key(local_data['version'])
        return jsonify({'update_available': is_newer, 'latest_version': remote_data['version'], 'current_version': local_data['version'], 'release_notes': remote_data.get('release_notes', ''), 'release_url': release_url, 'download_url': download_url})
    except Exception as error:
        return jsonify({'error': str(error), 'update_available': False}), 502


@app.route('/api/do_update', methods=['POST'])
def api_do_update():
    global update_status
    if getattr(sys, "frozen", False):
        return jsonify({"error": "Download the latest installer from GitHub Releases."}), 501

    def update_task():
        global update_status
        try:
            zip_url = f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}/archive/refs/heads/main.zip"
            base_dir = os.path.dirname(os.path.abspath(__file__))
            zip_path = os.path.join(base_dir, "update.zip")
            extract_path = os.path.join(base_dir, "update_temp")
            backup_path = os.path.join(base_dir, "backup_pre_ota")

            # Cleanup old temp files
            for p in [zip_path, extract_path, backup_path]:
                if os.path.exists(p):
                    if os.path.isdir(p):
                        shutil.rmtree(p)
                    else:
                        os.remove(p)

            # Download
            req = urllib.request.Request(zip_url, headers={'User-Agent': 'NetHawk-Updater'})
            with urllib.request.urlopen(req, timeout=30) as response, open(zip_path, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)

            # Verify it's a valid zip
            if not zipfile.is_zipfile(zip_path):
                raise ValueError("Downloaded file is not a valid zip")

            # Extract
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_path)

            # Backup current (excluding temp and backup folders)
            def ignore_backup(dir, files):
                return [f for f in files if f.startswith('update') or f == 'backup_pre_ota' or f == '__pycache__']

            shutil.copytree(base_dir, backup_path, ignore=ignore_backup, dirs_exist_ok=True)

            # Copy files from extracted archive
            repo_folder = f"{GITHUB_REPO}-main"
            src_dir = os.path.join(extract_path, repo_folder)

            if not os.path.exists(src_dir):
                raise ValueError(f"Expected folder {repo_folder} not found in archive")

            for item in os.listdir(src_dir):
                s = os.path.join(src_dir, item)
                d = os.path.join(base_dir, item)
                if os.path.isdir(s):
                    if os.path.exists(d):
                        shutil.rmtree(d)
                    shutil.copytree(s, d)
                else:
                    shutil.copy2(s, d)

            # Cleanup
            os.remove(zip_path)
            shutil.rmtree(extract_path)

            with lock:
                update_status = "SUCCESS - Restart required"
        except Exception as e:
            print(f"Update error: {e}")
            with lock:
                update_status = f"ERROR: {e}"

    with lock:
        update_status = "UPDATING"

    threading.Thread(target=update_task).start()
    return jsonify({"status": "Started"})

@app.route('/api/update_status')
def api_update_status():
    with lock:
        return jsonify({"status": update_status})

if __name__ == '__main__':
    init_monitors()
    app.run(host='127.0.0.1', port=5000, debug=False)
