# 🎧 Headset KeepAlive

A lightweight Windows tray app that prevents your **Xbox Wireless Headset** (and similar Bluetooth/wireless headsets) from auto-powering off due to audio inactivity.

## How it works

Every X minutes, the app checks whether any audio is actually playing (using Windows Core Audio peak metering - a muted or paused video does **not** count). If silence is detected, it plays an almost inaudible tone (~1% volume, 200ms) to keep the headset alive.

## Features

- Starts silently in the system tray
- Detects real audio output via peak metering (not just open audio sessions)
- Configurable interval: 1–60 minutes (default: 2 min)
- "Check now" button to trigger an immediate check
- Shows timestamp of last keepalive
- Pause / resume at any time
- Minimal CPU and memory footprint

## Installation

### Option A - Portable EXE (recommended)

Download `HeadsetKeepAlive.exe` from the [latest release](../../releases/latest) and run it. No installation needed.

### Option B - Run from source

**Requirements:** Python 3.9+

```bash
pip install pycaw pystray pillow sounddevice numpy comtypes
python headset_keepalive.py
```

## Building the EXE yourself

```bash
# Create a clean virtual environment
python -m venv env_build
env_build\Scripts\activate

# Install dependencies
pip install pyinstaller pycaw pystray pillow sounddevice numpy comtypes

# Build
pyinstaller --onefile --windowed --name "HeadsetKeepAlive" headset_keepalive.py

deactivate
```

The resulting executable will be in the `dist/` folder.

## Usage

The app starts **minimized to the tray**. Look for the headphone icon in your system tray (you may need to expand hidden icons).

- **Left-click / double-click** the tray icon → opens the window
- **Right-click** the tray icon → quick menu (open, pause, quit)

## License

MIT
