# NetHawk — Windows Update

**Current version: 2.0.10** · A portable application for network monitoring and diagnostics.

The Windows version introduces a compact Liquid Glass interface, a dedicated
desktop window, appearance settings, and detailed route diagnostics.

## What's new

### Monitoring and Speedtest

- Detection of network adapters with an IPv4 address and a default gateway.
- Separate router and external connectivity checks using each adapter's source IP address.
- A latency chart and a history of connection outages.
- Speedtest with progress stages, download and upload speeds, and latency.
  Service errors are displayed on the adapter card.

### Interface and Settings

- A compact window with custom controls and no standard Windows title bar.
- The dashboard fits the window; long lists and dialogs scroll internally.
- Navigation contains **Overview** and **Settings**. Adapters and outage history are available on the dashboard.
- Liquid Glass intensity from 0 to 100%, with Titanium, Ocean, Violet, and Amber themes.
- **Static**, **Aurora**, and **Waves** backgrounds, with intensity linked to Liquid Glass.
- Entrance and exit animations for the interface and dialogs, respecting the system's reduced-motion preference.
- JSON/TXT outage log export and JSON import that merges entries and skips duplicates.

### Route diagnostics

Click **Diagnostics** on an adapter card, choose Google, Cloudflare, or Quad9,
and select **Run diagnostics**. Results include:

- ICMP responses from the router and three external IP addresses;
- TCP connectivity to the external addresses on port 443;
- responses from configured IPv4 DNS servers to a query over UDP/53;
- a route showing hop IP addresses, average round-trip times, and response counts;
- a conclusion describing a possible local connectivity, DNS, or external network issue;
- a TXT report available through **Export report**.

Three probes are sent per hop, with a maximum of 24 hops. One diagnostic run
can be active at a time, and a run may take about 80 seconds. If the adapter's
IPv4 DNS configuration is unavailable, a public DNS comparison is clearly labeled.

**A missing response from an intermediate hop does not prove an outage.**
A router may filter diagnostic packets while continuing to forward normal traffic.
RTT measures the time to a responder and back, not the delay of an individual cable.
The application does not identify IP ownership, a physical backbone, or specific
failed equipment. IPv6, VPN, and application-specific routes may differ.

## Getting started

### Portable build

1. Extract `NetHawk-Windows-2.0.10.zip` into a new folder.
2. Run `NetHawk.exe` inside the extracted `NetHawk` folder.
3. Keep `_internal` alongside the executable; it is required to run the application.

Python is not required for the portable build. In the local project folder,
you can also run `start.bat` to launch the current build from `dist`.

Drag the logo or status area to move the window. Double-click the logo to
maximize or restore it. Press Escape to close dialogs.

### Building from source

You need **Python 3.12 x64**. Run the following from the project folder:

```powershell
.\build.ps1 -PythonPath 'C:\path\to\python.exe'
```

Output: `dist\NetHawk\NetHawk.exe`. The desktop interface uses pywebview;
Microsoft Edge WebView2 is the recommended rendering engine.
See [README-Windows.md](README-Windows.md) for more details.

## Updating

Use **Settings → Updates / OTA → Check updates** to check for published versions
on GitHub. A Windows ZIP download link appears when a suitable build is available
in the release.

Installation is currently manual: close the old application, extract the new
build into a separate folder, and launch it. The running executable is not
replaced automatically. A local ZIP file does not mean the release has already
been published on GitHub.

Outage logs and appearance settings are stored in `%LOCALAPPDATA%\NetHawk`,
so changing the build folder does not delete them. Diagnostic reports remain
in memory only until the application closes; export any reports you want to keep.

## Version history

| Version | Main changes |
| --- | --- |
| 2.0.1–2.0.3 | Windows port, compact interface, Settings, themes, logs, and Speedtest fixes. |
| 2.0.4 | Frameless window with custom window controls. |
| 2.0.5 | Internal scrolling for lists and dialogs instead of the entire page. |
| 2.0.6 | Static, Aurora, and Waves background options. |
| 2.0.7 | Simplified navigation and entrance/exit animations. |
| 2.0.8 | Route diagnostics, DNS/TCP checks, and report export. |
| 2.0.9 | Initial rounded window contour implementation. |
| **2.0.10** | Disabled the extra system frame on Windows 10, reduced the corner radius and unnecessary redraws. Native system rounding is requested on Windows 11. |

## Compatibility and validation

The application and portable build have been tested on **Windows 10 x64**.
On Windows 10, corners use a small radius without edge antialiasing. The 2.0.10
fix removed the light edge artifacts in user testing. Native corner rounding
on Windows 11 has not yet been tested on a separate computer.

Network probes, diagnostic conclusions, test limits, report export, and portable
build startup have been checked. See [VERIFICATION.md](VERIFICATION.md) for details.
