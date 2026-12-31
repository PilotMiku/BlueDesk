<p align="center">
  <img src="assets/BlueDesk.png" width="104" height="104" alt="BlueDesk app icon">
</p>

<h1 align="center">BlueDesk</h1>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center">
  Manage Bluetooth devices on macOS and Windows. Check battery levels and signal strength, control audio and inspect Bluetooth Low Energy (BLE) services.
</p>

<p align="center">
  <a href="https://github.com/PilotMiku/BlueDesk/releases">Download v0.2.0</a> · <a href="#try-the-demo">Try the demo</a> · <a href="#run-from-source">Run from source</a> · <a href="LICENSE">MIT license</a>
</p>

<img src="docs/screenshots/overview-en.png" width="100%" alt="BlueDesk with a list of simulated Bluetooth devices, connection details and device controls">
<p align="center"><sub>The screenshot uses simulated devices and data.</sub></p>

## Install

Choose a ZIP for your operating system and processor under **Assets** on [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases). Check the release notes for available builds, minimum system versions and signing details. These packages include Python and Qt.

- **macOS** — Unzip and move `BlueDesk.app` to Applications. Use `arm64` for Apple silicon or `x86_64` for Intel when available.
- **Windows** — Extract the entire ZIP. Keep the contents together and open `BlueDesk.exe` inside the `BlueDesk` folder.

Local builds use an ad hoc signature on macOS and have no Apple notarization or Windows publisher signature. If your system blocks the download or no build matches your computer, [run from source](#run-from-source).

## Try the demo

A normal launch lists paired devices and starts a BLE scan. Choose **Try demo** to explore eight simulated devices. To start directly in demo mode without Bluetooth access, launch the extracted app with `--demo`.

```sh
# macOS, after moving the app to Applications
/Applications/BlueDesk.app/Contents/MacOS/BlueDesk --demo
```

```powershell
# Windows PowerShell, inside the extracted BlueDesk folder
.\BlueDesk.exe --demo
```

Select headphones to try the audio controls, then a wearable to explore **GATT services**. The demo simulates connections, volume and data transfer. **Exit demo and scan** returns to live mode and starts a scan. The next normal launch also uses real devices.

### Language and appearance

Open **Preferences → Language** or **偏好设置 → 语言**. Choose English, 简体中文 or System default. **Appearance** follows the system or uses Light or Dark. Enable **Reduce motion** to turn off the sliding animation on filters and tabs. Preferences are saved locally.

## Using your devices

Search by name or address, filter by connection status or type, then select a device. **Controls** adapts to the device. Battery, heart rate and firmware appear when the device or system reports them. EQ, DPI and backlighting require compatible vendor protocols.

| Feature | macOS | Windows |
| --- | --- | --- |
| BLE | CoreBluetooth. Allow Bluetooth access when prompted. | WinRT. Check Bluetooth and app permissions if discovery fails. |
| Classic Bluetooth | Connect or disconnect supported paired devices via IOBluetooth, with optional `blueutil` support. | View paired devices and use Windows Settings to connect or disconnect. |
| Audio | System output volume and playback in Music or Spotify. Playback may require Automation permission. | System output volume via `pycaw` and `comtypes`, plus media keys. |

Use system settings to pair a new device. The volume slider changes the **current system output**. Select **GATT services** to view the characteristics a connected BLE device exposes. Write only values documented for that device.

## Privacy

Settings can include recent device names and addresses. Saved logs and default CSV, JSON and TXT exports replace device addresses with aliases and omit message contents. **Include device IDs and message contents** exports sensitive session details. Review the file before sharing it.

Local data lives in `~/Library/Application Support/BlueDesk/` on macOS or `%APPDATA%\BlueDesk\` on Windows. Set `BLUEDESK_DATA_DIR` to use another folder.

## Run from source

BlueDesk uses Python 3.11+ and PySide6. The examples use Python 3.14. Your OS must support the selected Python and Qt versions.

```sh
git clone https://github.com/PilotMiku/BlueDesk.git
cd BlueDesk
```

**macOS**

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m bluedesk --demo --language en --appearance light
.venv/bin/python -m pytest -q
```

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[windows,dev]"
.\.venv\Scripts\python.exe -m bluedesk --demo --language en --appearance light
.\.venv\Scripts\python.exe -m pytest -q
```

Omit `--demo` to use real devices. `--no-scan` skips the initial BLE scan while still loading paired devices.

### Package a build

On the target OS, activate a separate, clean Python 3.14 virtual environment and run these commands in the repository root.

```sh
python -m pip install --only-binary=:all: -r requirements-build.txt
python -m pip check
python scripts/package.py
```

The script builds with PyInstaller, extracts the ZIP and launches the packaged demo in both languages. It writes the verified archive and `SHA256SUMS.txt` to `dist/release/`. Demo checks do not validate a physical device.

[Technical reference for v0.1.0 (Chinese)](REFERENCE.zh-CN.md) · [License](LICENSE)
