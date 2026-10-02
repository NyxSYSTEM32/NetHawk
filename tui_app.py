import os
import subprocess
import time
import re
import threading
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Static, Button, Log
from textual.reactive import reactive

from app import detect_interfaces, run_ping as probe_ping, run_traceroute as trace_interface, interfaces_state, lock


def selected_interface():
    interfaces = detect_interfaces()
    return min(interfaces.values(), key=lambda item: item['metric']) if interfaces else None


def run_ping(target):
    info = selected_interface()
    if target == 'gateway':
        if not info:
            return False, 0.0
        target = info['gateway']
    return probe_ping(target, info['id'] if info else '', info['src_ip'] if info else None)


def run_traceroute():
    info = selected_interface()
    if not info:
        return 'No active adapter'
    with lock:
        interfaces_state[info['id']] = info
    return trace_interface(info['id'])


class NetHawkApp(App):
    CSS = """
    Screen {
        background: $surface;
        layout: vertical;
    }
    
    #main-container {
        padding: 1;
        layout: grid;
        grid-size: 2;
        grid-rows: 1fr 1fr;
        grid-columns: 1fr 1fr;
    }

    .panel {
        border: solid $accent;
        padding: 1 2;
        height: 100%;
        background: $panel;
    }

    #status-panel {
        border: solid green;
    }
    #status-panel.offline {
        border: solid red;
    }

    .title {
        text-style: bold;
        color: $text-muted;
        margin-bottom: 1;
    }

    .value {
        color: $text;
        text-style: bold;
    }
    
    .highlight {
        color: red;
        text-style: bold;
    }

    #speedtest-btn {
        width: 100%;
        margin-top: 1;
    }
    
    Log {
        height: 1fr;
        margin-top: 1;
        border: solid $primary;
    }
    """

    speedtest_running = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="main-container"):
            with Vertical(classes="panel", id="status-panel"):
                yield Static("LIVE MONITORING", classes="title")
                yield Static("Gateway (Provider):", id="lbl-gw")
                yield Static("--", id="val-gw", classes="value")
                yield Static("\nGlobal (8.8.8.8):", id="lbl-gl")
                yield Static("--", id="val-gl", classes="value")
                yield Static("\nLatency:", id="lbl-lat")
                yield Static("-- ms", id="val-lat", classes="value")
            
            with Vertical(classes="panel", id="outage-panel"):
                yield Static("OUTAGE DIAGNOSTICS", classes="title")
                yield Static("Time of Outage:", id="lbl-time")
                yield Static("No outages detected yet", id="val-time", classes="value")
                yield Static("\nDied at Hop:", id="lbl-hop")
                yield Static("--", id="val-hop", classes="value")
                yield Log(id="log-view")
            
            with Vertical(classes="panel", id="speedtest-panel"):
                yield Static("SPEEDTEST", classes="title")
                yield Button("Run Speedtest", id="speedtest-btn", variant="primary")
                yield Static("\nResults:", id="st-results")
                yield Static("Waiting...", id="val-st", classes="value")
        yield Footer()

    def on_mount(self) -> None:
        self.is_offline = False
        self.title = "NetHawk"
        self.query_one("#log-view").write_line("System initialized. Monitoring network...")
        self.update_timer = self.set_interval(3.0, self.monitor_network)

    def monitor_network(self) -> None:
        def do_ping():
            glob_ok, glob_lat = run_ping("8.8.8.8")
            gw_ok, gw_lat = run_ping('gateway')
            self.call_from_thread(self.update_ui, glob_ok, glob_lat, gw_ok, gw_lat)
        threading.Thread(target=do_ping).start()

    def update_ui(self, glob_ok, glob_lat, gw_ok, gw_lat):
        self.query_one("#val-gw").update("OK" if gw_ok else "FAIL")
        self.query_one("#val-gl").update("OK" if glob_ok else "FAIL")
        self.query_one("#val-lat").update(f"{glob_lat} ms")

        if glob_ok:
            self.query_one("#status-panel").remove_class("offline")
            self.title = "NetHawk [ONLINE]"
            self.is_offline = False
        else:
            if not self.is_offline:
                self.query_one("#status-panel").add_class("offline")
                self.title = "NetHawk [OFFLINE]"
                
                outage_time = time.strftime('%Y-%m-%d %H:%M:%S')
                self.query_one("#val-time").update(outage_time)
                self.query_one("#val-hop").update("Tracing...")
                self.query_one("#log-view").write_line(f"\n[{outage_time}] Network drop detected!")
                self.query_one("#log-view").write_line("Starting tracepath 8.8.8.8...")
                
                def trace():
                    hop = run_traceroute()
                    self.call_from_thread(self.update_trace_result, hop)
                threading.Thread(target=trace).start()
                
                self.is_offline = True

    def update_trace_result(self, hop):
        self.query_one("#val-hop").update(f"[red]{hop}[/red]")
        self.query_one("#log-view").write_line(f"Trace completed. Died at: {hop}")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "speedtest-btn":
            if self.speedtest_running:
                return
            self.speedtest_running = True
            event.button.variant = "default"
            event.button.label = "Testing..."
            self.query_one("#val-st").update("Running speedtest-cli...")
            
            def run_st():
                try:
                    output = subprocess.check_output(["speedtest-cli", "--json"]).decode('utf-8')
                    import json
                    data = json.loads(output)
                    dl = round(data['download'] / 1_000_000, 2)
                    ul = round(data['upload'] / 1_000_000, 2)
                    p = round(data['ping'], 1)
                    res = f"Download: {dl} Mbps\nUpload: {ul} Mbps\nPing: {p} ms"
                    self.call_from_thread(self.update_st_result, res)
                except Exception as e:
                    self.call_from_thread(self.update_st_result, "Error: Offline or speedtest failed")
            
            threading.Thread(target=run_st).start()

    def update_st_result(self, result: str) -> None:
        self.query_one("#val-st").update(result)
        btn = self.query_one("#speedtest-btn")
        btn.variant = "primary"
        btn.label = "Run Speedtest"
        self.speedtest_running = False

if __name__ == "__main__":
    app = NetHawkApp()
    app.run()
