import os
import subprocess
import threading
import time
import re
import json
import urllib.request
import zipfile
import shutil
import sys
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, Response

app = Flask(__name__)

# Global state for all interfaces
# Format: { "enp2s0": { "name": "Ethernet", "gateway": "192.168.0.1", "src_ip": "192.168.0.180", ... } }
interfaces_state = {}
lock = threading.Lock()

LOGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outages.json")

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

def detect_interfaces():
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
                        
                    # Determine type
                    if "u" in dev and ("enp" in dev or "eth" in dev):
                        iface_type = "USB / Mobile"
                    elif "wlan" in dev or "wlp" in dev:
                        iface_type = "Wi-Fi"
                    else:
                        iface_type = "Ethernet (RJ-45)"
                        
                    detected[dev] = {
                        "id": dev,
                        "name": f"{iface_type} ({dev})",
                        "type": iface_type,
                        "gateway": gw,
                        "src_ip": src_ip,
                        "metric": metric,
                        "status": {
                            'global_ping': 'Unknown',
                            'gateway_ping': 'Unknown',
                            'global_latency': 0.0,
                            'internet_status': 'Unknown',
                            'last_outage': None,
                            'traceroute_result': '--',
                            'speed_down': 0.0,
                            'speed_up': 0.0,
                            'speed_ping': 0.0,
                            'speedtest_running': False,
                            'speedtest_error': None
                        }
                    }
        return detected
    except Exception:
        return {}

def run_ping(target, interface):
    try:
        # Bind to interface
        output = subprocess.check_output(["ping", "-I", interface, "-c", "1", "-W", "1", target]).decode('utf-8')
        match = re.search(r'time=([\d.]+)\s*ms', output)
        if match:
            return True, float(match.group(1))
        return True, 0.0
    except subprocess.CalledProcessError:
        return False, 0.0

def run_traceroute(interface):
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
            
            # If standard ping reply (should not happen before TTL reaches dest, but just in case)
            if "bytes from 8.8.8.8" in out:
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
            if dev not in interfaces_state:
                return # Kill thread if interface was disconnected
                
        glob_ok, glob_lat = run_ping("8.8.8.8", dev)
        gw_ok, gw_lat = run_ping(gw, dev)
        
        with lock:
            info['status']['global_ping'] = 'OK' if glob_ok else 'FAIL'
            info['status']['gateway_ping'] = 'OK' if gw_ok else 'FAIL'
            info['status']['global_latency'] = glob_lat
            
            if glob_ok:
                info['status']['internet_status'] = 'Online'
                
                # If we just recovered, finalize the log entry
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
                    current_outage_start = datetime.now()
                    info['status']['last_outage'] = current_outage_start.strftime('%Y-%m-%d %H:%M:%S')
                    info['status']['traceroute_result'] = "Tracing..."
                    
                    def trace(iface, state_dict):
                        res = run_traceroute(iface)
                        with lock:
                            state_dict['status']['traceroute_result'] = res
                            
                    threading.Thread(target=trace, args=(dev, info)).start()
                    is_offline = True
        
        time.sleep(2)

def dynamic_interface_discovery():
    global interfaces_state
    while True:
        current_ifaces = detect_interfaces()
        
        with lock:
            # Add new interfaces
            for dev, info in current_ifaces.items():
                if dev not in interfaces_state:
                    interfaces_state[dev] = info
                    threading.Thread(target=interface_monitor, args=(dev, interfaces_state[dev]), daemon=True).start()
            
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

@app.route('/api/status')
def api_status():
    with lock:
        # Sort so Ethernet is always first (lowest metric usually means primary, but we'll sort by type and metric)
        sorted_ifaces = sorted(list(interfaces_state.values()), key=lambda x: (0 if 'Ethernet' in x['type'] else 1, x['metric']))
        return jsonify({"interfaces": sorted_ifaces})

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
            # Bind speedtest to specific source IP of the interface
            cmd = ["speedtest-cli", "--json"]
            if src_ip:
                cmd += ["--source", src_ip]
                
            output = subprocess.check_output(cmd).decode('utf-8')
            import json
            data = json.loads(output)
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

    threading.Thread(target=run_st, args=(dev, info)).start()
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

# --- OTA UPDATE SYSTEM ---
GITHUB_USER = "NyxSYSTEM32" # Change to your actual GitHub username
GITHUB_REPO = "NetHawk"
VERSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "version.json")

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
        url = f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/main/version.json"
        req = urllib.request.Request(url, headers={'User-Agent': 'NetHawk-Updater'})
        with urllib.request.urlopen(req, timeout=5) as response:
            remote_data = json.loads(response.read().decode())
            
        with open(VERSION_FILE, 'r') as f:
            local_data = json.load(f)
            
        is_newer = remote_data['version'] != local_data['version']
        return jsonify({"update_available": is_newer, "latest_version": remote_data['version'], "release_notes": remote_data.get('release_notes', '')})
    except Exception as e:
        return jsonify({"error": str(e), "update_available": False})

@app.route('/api/do_update', methods=['POST'])
def api_do_update():
    def update_task():
        try:
            zip_url = f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}/archive/refs/heads/main.zip"
            zip_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "update.zip")
            extract_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "update_temp")
            
            # Download
            req = urllib.request.Request(zip_url, headers={'User-Agent': 'NetHawk-Updater'})
            with urllib.request.urlopen(req) as response, open(zip_path, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
                
            # Extract
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_path)
                
            # Copy files (the zip usually contains a folder named REPO-main)
            repo_folder = f"{GITHUB_REPO}-main"
            src_dir = os.path.join(extract_path, repo_folder)
            dest_dir = os.path.dirname(os.path.abspath(__file__))
            
            if os.path.exists(src_dir):
                for item in os.listdir(src_dir):
                    s = os.path.join(src_dir, item)
                    d = os.path.join(dest_dir, item)
                    if os.path.isdir(s):
                        shutil.copytree(s, d, dirs_exist_ok=True)
                    else:
                        shutil.copy2(s, d)
                        
            # Cleanup
            os.remove(zip_path)
            shutil.rmtree(extract_path)
            
            with lock:
                interfaces_state['update_status'] = "SUCCESS"
        except Exception as e:
            print(f"Update error: {e}")
            with lock:
                interfaces_state['update_status'] = f"ERROR: {e}"

    with lock:
        interfaces_state['update_status'] = "UPDATING"
        
    threading.Thread(target=update_task).start()
    return jsonify({"status": "Started"})

@app.route('/api/update_status')
def api_update_status():
    with lock:
        return jsonify({"status": interfaces_state.get('update_status', 'IDLE')})

if __name__ == '__main__':
    init_monitors()
    app.run(host='127.0.0.1', port=5000, debug=False)
