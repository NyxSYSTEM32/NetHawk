# NetHawk for Windows — 2.2.1

Portable network monitoring with a compact Liquid Glass desktop interface.

**[English update notes](README-UPDATE.en.md)** · **[Українською](README-UPDATE.md)**

## Run

Extract `NetHawk-Windows-2.2.1.zip` and run `NetHawk/NetHawk.exe`.
Keep `_internal` alongside the executable. Python is not required for the portable build.
In the local project folder, `start.bat` launches the latest bundled build.

## Features

- Adapter-specific IPv4 monitoring, latency charts, outage logs, and Speedtest.
- Liquid Glass intensity, four themes, Static/Aurora/Waves backgrounds, and animated dialogs.
- Router, DNS, TCP and route diagnostics with Quick or 1/5/10-minute sessions.
- Aggregate probe results, Stop & save, and persistent history of 50 reports.
- TXT/JSON diagnostic exports and JSON/TXT outage log exports.
- Optional RIPE network names and profiles, known-provider website links, and a separately verified Cloudflare HTTPS edge location.
- Windows tray with Open, Settings and Exit; closing hides the window while monitoring continues.
- Hawk/Wi-Fi icon for the executable and tray.
- Manual Windows update downloads through Settings when a suitable GitHub release exists.

Logs, appearance settings, and diagnostic reports are stored under `%LOCALAPPDATA%/NetHawk`.
The desktop server listens only on localhost using an automatically allocated port.

## Limits

Missing ICMP responses do not prove link failure. Registry ownership may differ
from the retail ISP, and the Cloudflare location is specific to its HTTPS check.
Physical backbone, failed equipment and other services' data centers are not inferred.
Monitoring samples the initial route depths; changed routes may require a new run.
IPv6, VPN and application-specific paths may differ.

Tested on Windows 10 x64. Windows 10 corners use a small pixel-region radius;
Windows 11 native corner preference has not been visually tested on a separate host.

Build with Python 3.12 x64: `.\build.ps1 -PythonPath 'C:\path\to\python.exe'`.
See [README-Windows.md](README-Windows.md) for source modes and
[VERIFICATION.md](VERIFICATION.md) for validation details.
