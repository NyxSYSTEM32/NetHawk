# NetHawk for Windows — 2.0.10

Опис оновлення українською: **[README-UPDATE.md](README-UPDATE.md)**.

Run `start.bat` from this folder. It launches `dist/NetHawk-2.0.10/NetHawk.exe`.
Keep the complete executable folder and its `_internal` directory together.
The portable archive is `NetHawk-Windows-2.0.10.zip`.

Settings includes Liquid Glass (0-100%), four color themes, JSON/TXT log export,
JSON log import with merging, and GitHub update checks/download links.
At 100% glass the background has smooth animated light; Off stops it.
Network state colors remain green/red regardless of accent theme.

Logs and preferences are stored in `%LOCALAPPDATA%/NetHawk`.
Speedtest results and current stage are shown in each adapter card.
The desktop window is 650x750 and uses an automatically allocated localhost port.

See README-Windows.md for building and VERIFICATION.md for validation results.
Windows release installation is currently manual; the local builds have not been
published to GitHub. Earlier builds are retained under dist.

The desktop is frameless. Use the integrated top-right buttons to minimize, maximize/restore or close. Drag the logo or status area to move the window; double-click the logo to maximize/restore. Window controls are hidden in ordinary browser mode.

The dashboard fits the viewport without page scrolling. Adapter lists, outage history and Settings scroll independently when needed.

Settings > Appearance > Background selects Static, Aurora or Waves. Motion follows Liquid Glass intensity and respects reduced-motion preferences.

Navigation now contains Overview and Settings. Dashboard entrance/exit, Settings entrance/exit and button feedback are animated. Escape closes Settings; Alt+F4 requests the animated application exit. Reduced motion disables these animations.

Diagnostics on each adapter card tests router ICMP, three external IPv4 addresses (ICMP and TCP/443), configured IPv4 DNS via UDP/53, and a selected route (Google/Cloudflare/Quad9). Three probes per hop, at most 24 hops; one active run per app. Reports are kept in memory until exit (20 recent reports), exportable as TXT. Silent hops are unknown, not proven failed links. Physical backbone, IP ownership, IPv6 and application routes are not identified. Public DNS comparison is clearly labeled when adapter IPv4 DNS is unavailable.

The native frameless window has a rounded contour (8 logical pixels on Windows 10), including Windows 10. It updates at resize/restoration and uses square corners when maximized.

Windows 10 legacy extended frame/shadow is disabled to avoid light edge artifacts. Its 8px corner fallback is a pixel region, without compositor antialiasing. On Windows 11 the region is cleared and native DWM rounding is requested instead; actual appearance depends on system support. Unchanged size/mode avoids repeated region redraws.
