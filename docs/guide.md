# BlueDesk project guide

[Back to BlueDesk](../README.md) · [简体中文](guide.zh-CN.md) · [Run from source](#run-from-source)

BlueDesk brings your computer’s paired devices and nearby Bluetooth Low Energy advertisements into one window. A paired headset may be switched off. A nearby sensor may never have been paired. The separate **Paired**, **Nearby** and **Connected** views help you decide whether to check power, connectivity or the device itself.

For a hands-on tour, start with `--demo` and select **Mi Smart Band 8**. Check the simulated battery and heart rate in **Controls**, open **GATT services** to inspect the available data, then filter the **Activity log** by GATT. This walkthrough uses simulated devices throughout.

## Install

Choose a ZIP for your operating system and processor under **Assets** on [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases). Check the release notes for available builds, minimum system versions and signing details. These packages include Python and Qt.

- **macOS** — Unzip and move `BlueDesk.app` to Applications. Use `arm64` for Apple silicon or `x86_64` for Intel when available.
- **Windows** — Extract the entire ZIP. Keep the contents together and open `BlueDesk.exe` inside the `BlueDesk` folder.

Local builds use an ad hoc signature on macOS and have no Apple notarization or Windows publisher signature. If your system blocks the download or no build matches your computer, [run from source](#run-from-source).

## Device overview

Open BlueDesk to see the devices your computer reports. The app loads paired devices and starts a Bluetooth Low Energy scan by default. If you prefer to scan manually, turn off **Preferences → Scan on launch**.

- Select **All devices**, **Connected**, **Paired** or **Nearby** to open the matching list. A device can appear in more than one group.
- **Battery levels** shows the lowest readings first and flags devices at 20% or below. Devices without a reading stay out of this list.
- Click a device in either list to see its controls. Viewing details does not initiate a connection.
- Use `Ctrl+1` and `Ctrl+2` for Overview and Devices, or `Ctrl+F` to search. Use Command in place of Ctrl on macOS.

BlueDesk displays an empty state or a scan error when no devices are available. You can explore eight simulated devices under **Preferences → Preview demo devices**. Choose **Use real devices** to return. Demo mode ends when you quit.

### macOS menus and appearance

On macOS the title and navigation share a single row, alongside the standard close, minimize and full-screen controls. Drag the space between controls to move the window. Select the gear icon or press `⌘,` for Preferences.

In the macOS glass interface, use the [type filter](screenshots/types-en.png) beside **My devices** to narrow the list. All battery readings stay visible. On the Devices page, select a device and open the [**…** menu](screenshots/actions-en.png) in the upper right to refresh readings, copy its address or open the activity log.

The macOS interface uses Liquid Glass UI [menus](https://liquidglass.onemorethink.dev/docs/menu) and [dropdowns](https://liquidglass.onemorethink.dev/docs/dropdown-menu). It follows Reduce Transparency, Increase Contrast and Reduce Motion. Windows and systems without WebKit use Qt controls, with a type filter in the Devices sidebar.

Open **Preferences → Language** or **偏好设置 → 语言**. Choose English, 简体中文 or System default. **Appearance** follows the system or uses Light or Dark. Enable **Reduce motion** to turn off the sliding animation on filters and tabs. Preferences are saved locally.

## Using your devices

Search by name or address, filter by connection status or type, then select a device. **Controls** adapts to the device. Battery, heart rate and firmware appear when the device or system reports them. EQ, DPI and backlighting require compatible vendor protocols.

| Feature | macOS | Windows |
| --- | --- | --- |
| BLE | CoreBluetooth. Allow Bluetooth access when prompted. | WinRT. Check Bluetooth and app permissions if discovery fails. |
| Classic Bluetooth | Connect or disconnect supported paired devices via IOBluetooth, with optional `blueutil` support. | View paired devices and use Windows Settings to connect or disconnect. |
| Audio | System output volume and playback in Music or Spotify. Playback may require Automation permission. | System output volume via `pycaw` and `comtypes`, plus media keys. |

Use system Bluetooth settings when pairing is required. The volume slider changes the **current system output**.

### Inspect services and troubleshoot a reading

Connect a BLE device and select a characteristic under **GATT services**. Its properties tell you which operations it supports. Read a value once or subscribe to notifications to track changes. The write control accepts HEX or text. A write can change device settings, so check the device protocol first.

Filter the **Activity log** by scan, connection or GATT events, or search for a keyword. If a reading is missing, check whether the connection succeeded and whether the device exposes the relevant characteristic. For example, a fitness band may report battery level through a standard service while keeping step counts behind a vendor protocol.

## How it works

- The [Python and PySide6 desktop app](../src/bluedesk/controller.py) manages device state, filters and selection. The [panel factory](../src/bluedesk/ui/panels/factory.py) selects audio, keyboard, mouse, gamepad, wearable or generic controls.
- The [scanner](../src/bluedesk/scan_service.py) and [connection manager](../src/bluedesk/connection_manager.py) use Bleak for BLE. [Platform adapters](../src/bluedesk/platform/) read paired devices and control system audio.
- On macOS, WebKit loads the bundled [Liquid Glass interface](../glass/README.md). A [bridge](../src/bluedesk/ui/glass_desktop.py) sends menu selections back to Qt. Device addresses, GATT data and log contents stay in the desktop app. Node.js is only needed to rebuild the glass interface.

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
.venv/bin/python -m bluedesk
.venv/bin/python -m pytest -q
```

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[windows,dev]"
.\.venv\Scripts\python.exe -m bluedesk
.\.venv\Scripts\python.exe -m pytest -q
```

For a one-time offline preview, add `--demo` to the launch command. `--no-scan` skips the initial BLE scan while still loading paired devices.

### Package a build

On the target OS, activate a separate, clean Python 3.14 virtual environment and run these commands in the repository root.

```sh
python -m pip install --only-binary=:all: -r requirements-build.txt
python -m pip check
python scripts/package.py
```

The script builds with PyInstaller, extracts the ZIP and launches the packaged demo in both languages. It writes the verified archive and `SHA256SUMS.txt` to `dist/release/`. Demo checks do not validate a physical device.

[Technical reference for v0.1.0 (Chinese)](../REFERENCE.zh-CN.md) · [License](../LICENSE)
