# Verification — 2026-10-01

Windows x64 build completed using Python 3.12.14 and PyInstaller 6.22.3.
Native ICMP loopback and real Ethernet/source-IP gateway and internet probes passed.
Dashboard and status/log/export/version endpoints passed.
Error ICMP replies, TTL tracing and packaged OTA guard passed with controlled inputs.
Speedtest source binding/results/completion passed using a mocked service; a real bandwidth test was not run.
TUI imports and dashboard JavaScript syntax passed.
Packaged EXE served the dashboard (HTTP 200), discovered Ethernet and reported Online with live latency.
Packaged logs/version/update-check endpoints responded successfully.
Physical unplug/reconnect, multiple simultaneous adapters and visual rendering were not manually tested.

## Version 2.0.2
Compact 650x750 desktop; browser visual check at 650px confirmed no horizontal overflow.
Appearance Off/Soft/Liquid presets and 0-100 slider verified. Settings survived browser reload and were read by the packaged EXE from a different port.
Appearance API range/type validation and atomic persistence passed.
Speedtest results, busy state and outage diagnostics rendering passed with fixtures.
The updated packaged EXE serves the new template and reports version 2.0.2.
The Linux reference lacks templates/index.html; its desktop size and TUI three-panel structure were compared.

## Version 2.0.3 — 2026-10-01
Real speedtest launched through the UI of the packaged windowed EXE completed: download 91.60 Mbps, upload 86.63 Mbps, latency 25.33 ms.
Settings modal, color selection, glass presets and update-check UI verified in the actual packaged app at 650x710 viewport.
Animated background transform changed over time at 100% glass; system reduced-motion preferences disable animation.
Appearance persistence and partial-update merge passed. User appearance restored to 59% / Titanium after testing.
Log JSON import/export round-trip, duplicate suppression and invalid-entry rejection passed using isolated temporary data.
Native monitoring, source binding, existing dashboard/API tests and JavaScript syntax checks passed.
GitHub update check returned published 2.0.0; no Windows binary release was published. Windows installation is manual after downloading a published release.

## Version 2.0.4 — 2026-10-02
Frameless pywebview window with private window reference and minimal JS API (minimize, toggle_maximize, close).
Window command dispatch and maximize/restore event-state handlers passed with a mock window. Dashboard JavaScript syntax passed.
Packaged desktop launched; native accessibility tree contains the integrated window controls and live Ethernet monitoring.
Native screenshot capture and simulated clicks were unavailable (capture timeout / coordinate input geometry unavailable), so manual drag and button interaction verification remains outstanding.

## Version 2.0.5 — 2026-10-02
Viewport-fitted grid layout: root/body no longer scroll; adapters, logs and Settings have contained scrolling.
Browser tested at 600x600 and 650x750: document dimensions matched viewport, footer remained visible (590/740px), and no horizontal overflow appeared.
Fixture with six long adapter cards and twelve displayed outage entries verified contained overflow; adapter grid rows retain full card height without overlap.
History focus + End scrolled the log panel while document.scrollTop stayed zero.
Settings opened inside the viewport. Dashboard JavaScript syntax passed.
Packaged EXE version 2.0.5 served the latest max-content adapter template. Native manual interaction validation remains as previously documented.

## 2.0.6 animated background
Browser checks at 650x750: Aurora ribbon transform changes over time; Waves switches to ocean-wave; mode persists after reload; Static and glass 0 pause animation. Page height remains 750; no console errors. API checks cover all modes, invalid mode, partial update and legacy preference defaults. Core Windows verification passed. Reduced-motion CSS disables all five animated elements; OS reduced-motion toggle not manually tested.
Packaged 2.0.6 executable started successfully; version, appearance and embedded animation template checked through its localhost server. Only agent-owned test processes stopped.

## 2.0.7 interface transitions
Browser: only Overview/Settings in navigation; settings-enter and app-enter CSS active; Close and Escape complete dialog dismissal, repeated open works. Mock desktop bridge confirms app-exit finishes before close callback. At 650x750 document remains 750px tall. Python native-close tests verify interception, single destroy and bridge failure fallback. Core Windows checks passed. Native Alt+F4 visual timing not manually verified.
Packaged executable smoke check passed: localhost server, version 2.0.7 and embedded navigation/close animation template.

## 2.0.8 diagnostics
Core Windows checks passed. Diagnostic tests cover source binding, silent middle hop with successful destination, zero RTT, DNS/local/upstream interpretations, malformed inputs, unsupported targets, missing adapters, single-run limit and TXT export. Real source UI test reached Google 8.8.8.8 in 11 hops; router and all three external IP/TCP checks succeeded, configured DNS 192.168.0.1 answered. Dialog scrolls internally; root stays 750px at 650x750.
Packaged 2.0.8 real diagnostics completed through the embedded server: 11-hop route and TXT report checked. Final dialog at 650x750 keeps document height 750px, expands/collapses detailed checks, closes successfully, no browser console errors. 24-hop bound and exception cleanup tests passed.

## 2.0.9 rounded native window
Actual Windows region tests on hidden native test windows at 650x750, 600x600 and 1000x800: all four corner points excluded; edge midpoints and center retained; clearing region for square mode and restoring rounded region pass. Close animation tests passed. Native region ownership follows SetWindowRgn contract; failed assignment deletes the temporary region.
Packaged 2.0.9 started; its actual native window region is complex/rounded, excludes the top-left corner and retains interior pixels. Embedded version endpoint verified.

## 2.0.10 clean window corners
Windows 10: pywebview shadow=False avoids its one-pixel DWM frame extension; fallback radius reduced from 12 to 8 logical pixels. Native shape and closing tests passed. Window shape cache avoids redraw for unchanged dimensions/mode. Windows 11 uses native DWM preference without custom region, not manually tested on a Windows 11 host. Native screenshot capture failed twice previously; visual disappearance of the reported fringe is not confirmed.
Packaged 2.0.10 launches, reports correct version and has a native rounded contour on Windows 10.

## 2.1.0 saved timed diagnostics
Unit tests: 1-minute virtual-clock aggregation with 6 cycles and a simulated failed cycle; zero RTT; cancellation; private-IP lookup exclusion; cached ASN profiles; service-confirmed Cloudflare edge scope; atomic retention/restart recovery; malformed history files; duration validation; stop endpoint; JSON export and visible disk-save errors. Core Windows and existing diagnostic tests passed. Real 1-minute source UI run recorded 6 cycles with 18/18 replies for each external IP, identified the egress network via RIPE and the Cloudflare HTTPS edge via its trace.

Packaged 2.1.0 restart: recovered the completed one-minute report with all six cycles, provider/edge metadata, and TXT/JSON exports. A fresh packaged lookup displayed Kyivstar's official website and Kyiv (KBP) Cloudflare edge. A five-minute run stopped after two cycles retained its samples and exports. Browser viewport 650x750 had no document overflow.

2.1.1: identified WebView2 download cancellation while ALLOW_DOWNLOADS was false. Verified main enables downloads before webview.start and both log/report formats return nonempty attachment responses. Native Save As dialog interaction was not automated.

2.2.0: verify_tray.py passed native NotifyIcon creation, menu/ICO loading and disposal; close-to-tray, restore/settings, explicit exit, tray-unavailable fallback, and stale close-timer checks. A live Windows pywebview test confirmed tray creation, hide/restore, and reopening Settings with the closing animation state cleared. Temporary NH ICO includes 16 through 256px sizes; both runtime asset and EXE resource are included in the build.

2.2.1: supplied RGBA artwork resized without retouching; original aspect ratio and alpha preserved on a square transparent canvas. ICO size entries 16,20,24,32,48,64,128,256 verified. verify_tray.py passed native Windows Icon loading and notification icon lifecycle with the new asset.
