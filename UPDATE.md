# <span style="color:#E10600">NetHawk</span> — Windows Update

<p align="center">
  <strong>NetHawk is ready for Windows builds.</strong><br>
  <sub>Native network discovery · Windows ping support · Portable desktop build</sub>
</p>

---

## ✨ What's New

### 🪟 Windows Network Monitoring

- Windows network adapters and their default gateways are discovered through the
  native `Get-NetIPConfiguration` API.
- Connectivity checks now use Windows-compatible `ping` commands and bind to
  the adapter's source IP where available.
- Offline and recovery alerts use the native Windows notification sound.
- Outage logs are stored in `%LOCALAPPDATA%\NetHawk\outages.json`, keeping
  them writable and persistent after installation.

### 📦 Portable Windows Build

`build.ps1` packages the desktop app with PyInstaller. The resulting app is a
portable Windows folder: people run `NetHawk.exe` without installing Python,
Flask, pywebview, or any other development dependency.

The build machine needs **Python 3.12 (64-bit)**. Python 3.15 is not currently
supported by the Windows `pywebview`/`pythonnet` dependency chain.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build.ps1
```

The executable is created at `dist\NetHawk\NetHawk.exe`.

### 🔄 Safer Updates

The source-code OTA updater remains available for development checkouts.
Packaged Windows builds direct people to GitHub Releases instead, avoiding
unsafe replacement of running application files.

---

## 🎨 Titanium Liquid Glass Dashboard

The dashboard now has a responsive control-room layout with glass panels,
adapter cards, live latency plotting, outage history, speed-test actions and
update checks. It uses the Audi-inspired Titanium / Carbon / Chalk / Lava
palette while keeping green, amber and red for network state semantics.
