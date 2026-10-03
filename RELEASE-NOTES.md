# NetHawk 2.2.1 — Major Windows Update

NetHawk now has a portable Windows desktop build with Liquid Glass,
adapter-specific monitoring, timed diagnostics, persistent reports, and a
system tray. This release collects the Windows improvements from 2.0.1
through 2.2.1.

## Download and run

Download **NetHawk-Windows-2.2.1.zip** from this release, extract it, and run
`NetHawk/NetHawk.exe`. Keep `_internal` beside the executable. Python is not
required. The desktop uses Microsoft Edge WebView2.

**Tested on Windows 10 x64.** Native Windows 11 corner rounding has not yet
been verified on a separate computer.

## What's included

- A frameless desktop window with custom controls, compact and maximized
  layouts, rounded corners, and internal scrolling.
- Liquid Glass intensity from 0 to 100%, four color themes, Static/Aurora/Waves
  backgrounds, and interface/dialog animations respecting reduced motion.
- Source-bound IPv4 adapter monitoring, router and internet checks, a latency
  chart, outage history, and Speedtest with progress and error reporting.
- Router, DNS, TCP/443, and route diagnostics: Quick snapshot or 1/5/10-minute
  monitoring, aggregate statistics, and **Stop & save**.
- The latest **50 diagnostic reports** retained across restarts, with TXT/JSON
  export. Windows exports open a **Save As** dialog.
- Optional RIPE network names and ASN profile links, official website links
  for verified known networks, and the location of a separately measured
  Cloudflare HTTPS edge.
- Outage log export/import and appearance controls in **Settings**, plus
  checking published GitHub updates and downloading suitable Windows ZIPs.
- A Windows tray with **Open NetHawk**, **Settings**, and **Exit NetHawk**.
  Closing the window hides it while monitoring continues; double-click the
  tray icon to restore it.
- The supplied hawk/Wi-Fi icon for the executable and tray.

## Updating from an earlier Windows build

1. Finish diagnostics or choose **Stop & save**.
2. Choose **Exit NetHawk** from the tray. The × button only hides the window.
3. Extract the new build into a separate folder and launch it.

Logs, appearance settings, and saved diagnostic reports remain under
`%LOCALAPPDATA%\NetHawk`. Updates do not automatically replace a running EXE.

## Reading diagnostic results

Missing intermediate ICMP replies do not prove an outage. Network registry
ownership may differ from your retail ISP, especially with a VPN. The
Cloudflare location belongs to its separate HTTPS check; other websites'
data centers, physical backbone links, and specific failed equipment are
not inferred. Timed tests sample the initial trace depths; changed routes
may need a new run.

Network identification is optional. When enabled, public IPs are queried
through RIPE; private addresses are not sent. Reports include IP addresses
and diagnostic evidence, so review them before sharing.

Full instructions are included in the archive:
**README-UPDATE.en.md** and **README-UPDATE.md** (Ukrainian).

---

## Українською

Велике оновлення NetHawk для Windows: Liquid Glass, анімовані фони, робочий
Speedtest, тривалі перевірки мережі, 50 збережених звітів, TXT/JSON,
назви мереж і провайдера, окрема edge-локація Cloudflare, системний трей
та нова іконка яструба з Wi-Fi.

Розпакуйте **NetHawk-Windows-2.2.1.zip** і запустіть `NetHawk/NetHawk.exe`.
Для повного завершення програми виберіть **Exit NetHawk** у треї:
натискання × лише ховає вікно. Українська інструкція — **README-UPDATE.md**
у збірці. Перевірено на Windows 10 x64.
