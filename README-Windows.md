# NetHawk for Windows

Run `start.bat` or `dist/NetHawk/NetHawk.exe`. Keep the entire `dist/NetHawk` folder together; the exe depends on `_internal`.

The desktop app listens only on localhost, with an automatically allocated port.
Logs are stored in `%LOCALAPPDATA%/NetHawk/outages.json`.
Network checks use the native Windows IPv4 ICMP API with the source address of each adapter. Routers can block ICMP even when web access works.

Build from source with Python 3.12 x64:

```powershell
.\build.ps1 -PythonPath 'C:\path\to\python.exe'
```

Source modes: `.venv/Scripts/python.exe desktop_app.py`, `app.py`, or `tui_app.py`.
The TUI selects one adapter; the desktop monitors all detected adapters with IPv4 default gateways.
Desktop rendering requires Microsoft Edge WebView2 or the fallback renderer supplied by pywebview.
Packaged builds do not overwrite themselves via source OTA updates.

## Version 2.0.2

Compact 650x750 window and Liquid Glass controls under Appearance. Intensity 0-100% and Off/Soft/Liquid presets are saved to `%LOCALAPPDATA%/NetHawk/appearance.json`. Launch the latest bundled build with `start.bat`. The previous 2.0.1 binary remains in `dist/NetHawk`; the new binary is in `dist/NetHawk-2.0.2`.

## Version 2.0.3

Settings contains glass intensity, four accent themes, JSON/TXT log export, JSON import with merging/deduplication, and GitHub update checks. Animated background intensity follows the glass slider; Off pauses it, and reduced-motion system preferences disable movement. Appearance remains in local app data. Speedtest uses HTTPS, finite request timeouts, stage feedback, and console-stream compatibility for windowed builds.

Windows OTA currently checks published GitHub releases and offers a Windows ZIP when available; installation remains manual. No binary release has been published by this local build. Start the latest build using start.bat (dist/NetHawk-2.0.3/NetHawk.exe).
