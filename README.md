# NetHawk 2.0 🦅

NetHawk is an advanced, real-time multi-interface network monitoring tool designed for seamless internet tracking, especially useful during power outages and ISP switching. 

With a beautiful F1-inspired dark neon UI, NetHawk automatically detects your active network interfaces (like Ethernet, Wi-Fi, or tethered USB phones), pings them to check for connectivity and latency, and logs every single outage.

## ✨ Features

- 🔌 **Dynamic Interface Discovery:** Automatically detects when you plug in a new internet source (like a USB-tethered phone) or unplug one.
- ⚡ **Real-Time Latency Graphs:** Beautiful Chart.js integration showing live ping to the global internet (8.8.8.8).
- 📝 **Outage Logging:** Automatically detects when the internet drops and records the exact start time, end time, duration, and the last hop before the signal died. Logs are saved persistently.
- 🏎️ **F1-Inspired Theme:** A sleek, premium dark mode using Ferrari red and Neon green accents. (Light mode also available).
- 🚀 **Speedtest:** Built-in one-click speedtest to check your current provider's bandwidth.
- 🛰️ **OTA Updates:** Built-in Over-The-Air update system to seamlessly fetch and install new versions from GitHub.

## 🛠️ Installation

1. Clone this repository:
```bash
git clone https://github.com/NyxSYSTEM32/NetHawk.git
cd NetHawk
```

2. Create a virtual environment and install dependencies:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 🚀 Usage

NetHawk comes with three ways to run:

1. **Desktop App (Recommended)**
Runs as a standalone desktop window using `pywebview`.
```bash
python3 desktop_app.py
```

2. **Web Server**
Runs the Flask server only. You can view the dashboard in your regular browser at `http://localhost:5000`.
```bash
python3 app.py
```

3. **Terminal UI (TUI)**
For servers or terminal lovers, runs a text-based monitoring dashboard using `rich`.
```bash
python3 tui_app.py
```

## 📦 Setting up OTA Updates

To make OTA updates work for your fork:
1. Upload this code to your own public GitHub repository.
2. Edit `app.py` and change the `GITHUB_USER` and `GITHUB_REPO` variables to match your repository.
3. When you release a new update, simply update the version number in `version.json` and push to GitHub. NetHawk clients will detect it and update automatically!

## 📜 License

MIT License.
