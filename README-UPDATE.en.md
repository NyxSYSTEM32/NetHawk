# NetHawk — Windows features and updates

**Current version: 2.2.1**

NetHawk is a portable application for monitoring internet connectivity and
diagnosing network issues. The Windows version combines a Liquid Glass
interface, adapter-specific checks, saved reports, and system tray operation.

[Українська версія](README-UPDATE.md)

## Main features

### Monitoring and Speedtest

- Detection of adapters with an IPv4 address and a default gateway.
- Router and external connectivity checks using the selected adapter's source IP address.
- Connection status, a latency chart, and an outage log on the dashboard.
- Speedtest with download/upload speeds, latency, and progress stages. Errors appear on the adapter card.

### Liquid Glass and window controls

- A desktop window with custom controls and no standard Windows title bar.
- Compact and maximized layouts. The dashboard fits the window; long lists and dialogs scroll internally.
- **Overview** and **Settings** navigation. Adapters and the outage log remain on the dashboard.
- **0–100%** Liquid Glass intensity and **Titanium / Red**, **Ocean / Blue**, **Aurora / Violet**, **Ember / Amber** themes.
- **Static**, **Aurora**, **Waves** backgrounds, with effect intensity linked to Liquid Glass.
- Smooth interface and dialog animations that respect the system's reduced-motion preference.
- Small-radius corners without the extra light frame on Windows 10; native system rounding is requested on Windows 11.

Drag the logo or status area to move the window. Double-click the logo to
maximize or restore it. **Escape** closes dialogs.

### System tray and icon

**The × button hides the window to the tray instead of exiting.** Monitoring
and an active diagnostic run continue in the background.

- Double-click the tray icon to restore the window.
- **Open NetHawk** opens the main window.
- **Settings** restores the window and opens its settings.
- **Exit NetHawk** fully exits the application.

If the icon is not visible, check the hidden icons near the Windows clock.
The executable and tray use a hawk/Wi-Fi icon. The supplied artwork was
resized without redrawing; the ICO includes sizes from 16 to 256 px.

### Diagnostics and timed monitoring

Open **Diagnostics** on an adapter card, choose a target — Google,
Cloudflare, or Quad9 — and select a mode:

| Mode | What runs |
| --- | --- |
| **Quick snapshot** | Connectivity checks and an initial route trace. |
| **1 minute / 5 minutes / 10 minutes** | An initial trace, followed by monitoring for the selected duration. |

Select **Run diagnostics**. Results include:

- ICMP checks of the router and three external IP addresses;
- TCP connectivity to external addresses on port 443;
- queries to configured IPv4 DNS servers over UDP/53;
- a route with hop IPs, average RTT, and response counts;
- a conclusion describing a possible local, DNS, or external connectivity issue;
- for timed runs, individual snapshots and aggregate responses, unanswered probes, and latency.

Monitoring starts **after the initial trace**. Cycles repeat approximately
every 10 seconds plus probe time. Each route depth receives three probes;
traces are limited to 24 hops. One diagnostic run can be active at a time.
The total runtime includes the initial trace, the selected monitoring
duration, and network identification when enabled.

**Stop & save** ends a run early while keeping the collected results.
Current network requests may take time to finish. If IPv4 DNS configuration
is unavailable, the public DNS comparison is labeled separately.

### Provider, network names, and data center

**Identify networks and Cloudflare HTTPS edge** adds:

- public network owners, ASNs, and RIPE profile links;
- the egress network name identified from the public IP address;
- official websites for verified Kyivstar, Google, Cloudflare, and Quad9 networks;
- the code and name of the edge location serving a separate Cloudflare HTTPS request.

Registry ownership may differ from the retail ISP, especially with a VPN.
Other networks receive profile links; their official websites are not guessed.
The Cloudflare location applies only to that separate HTTPS request, not
every website or the selected DNS route. Other services' data centers are
not inferred without confirmation from those services.

Identification can be disabled. When enabled, public IPs are queried
through RIPE; private addresses are not sent.

### Saved reports and logs

- **Saved reports** opens the latest **50 diagnostic reports**, including after a restart.
- **Export TXT** and **Export JSON** save a completed or stopped report. The Windows desktop opens a **Save As** dialog.
- **Settings** provides separate TXT/JSON outage log exports and JSON import that merges entries and skips duplicates.

Outage logs, appearance settings, and diagnostic reports are stored in
`%LOCALAPPDATA%\NetHawk`; reports use its `diagnostics` subfolder. Changing
the build folder does not delete them. If the application fully exits during
a run, its latest saved snapshot appears as **Interrupted** on the next
launch. Hiding the window to the tray does not interrupt the run.

Reports contain IP addresses and diagnostic results; review them before sharing.

## Getting started and updating

### Portable Windows build

1. Extract `NetHawk-Windows-2.2.1.zip` into a new folder.
2. Run `NetHawk.exe` inside the extracted `NetHawk` folder.
3. Keep `_internal` alongside the executable; it is required to run the app.

Python is not required for the portable build. In the local project folder,
`start.bat` launches the current build from `dist`.

### Updates / OTA

**Settings → Updates / OTA → Check updates** checks published GitHub
versions. A Windows ZIP link appears when the corresponding release has a
suitable build. A local ZIP does not mean the release is already published.

Installation is currently manual:

1. Wait for diagnostics to finish or select **Stop & save**.
2. Choose **Exit NetHawk** from the tray menu — × only hides the window.
3. Extract the new build into a separate folder and launch it.

The running executable is not replaced automatically. Saved settings and history remain.

### Building from source

You need **Python 3.12 x64**. Run this from the project folder:

```powershell
.\build.ps1 -PythonPath 'C:\path\to\python.exe'
```

Output: `dist\NetHawk\NetHawk.exe`. The script includes the templates,
icon, and application resources. The desktop interface uses pywebview and
Microsoft Edge WebView2. See [README-Windows.md](README-Windows.md) for details.

## Diagnostic limits and compatibility

**An intermediate hop's missing response does not prove an outage:** it
may filter ICMP while forwarding traffic. RTT measures the time to a responder
and back, not the delay of an individual link. Registry names do not identify
a physical backbone or specific failed equipment. Timed tests repeat probes
at the initial route depths; a changed route may require a new run.
IPv6, VPN, and application-specific routes may differ.

The application has been tested on **Windows 10 x64**. Native Windows 11
corner rounding has not yet been tested on a separate computer. Validation
includes a one-minute run, restoring reports after restart, early stopping,
icon loading, and hiding/restoring the window through the tray.
See [VERIFICATION.md](VERIFICATION.md) for details.

## Version history

| Version | Main changes |
| --- | --- |
| **2.2.1** | Hawk/Wi-Fi icon for the executable and tray replaces the temporary NH icon. |
| **2.2.0** | Tray with Open NetHawk, Settings, Exit NetHawk; hiding the window keeps background monitoring active. |
| **2.1.1** | Desktop TXT/JSON export fix: Windows Save As dialog. |
| **2.1.0** | Timed monitoring, 50 saved reports, TXT/JSON, network names, and Cloudflare edge location. |
| 2.0.10 | Removed the extra light frame on Windows 10, reduced corner radius and redraws; requested native Windows 11 rounding. |
| 2.0.9 | Initial rounded window contour. |
| 2.0.8 | Route diagnostics, DNS/TCP checks, and report export. |
| 2.0.7 | Simplified navigation and entrance/exit animations. |
| 2.0.6 | Static, Aurora, and Waves backgrounds. |
| 2.0.5 | Internal scrolling for lists and dialogs. |
| 2.0.4 | Frameless window with custom controls. |
| 2.0.1–2.0.3 | Windows port, compact interface, Settings, themes, logs, and Speedtest fixes. |
