<p align="center"><img src="assets/BlueDesk.png" width="88" alt="BlueDesk app icon"></p>
<h1 align="center">BlueDesk</h1>
<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>
<p align="center">Manage Bluetooth devices, check batteries, control audio and inspect Bluetooth Low Energy services on macOS and Windows.</p>
<p align="center">
  <a href="https://github.com/PilotMiku/BlueDesk/releases">Download</a> · <a href="docs/guide.md">Project guide</a> · <a href="docs/guide.md#run-from-source">Run from source</a> · <a href="LICENSE">MIT license</a>
</p>

<img src="docs/screenshots/overview-en.png" width="100%" alt="BlueDesk in light mode with a device type filter on the left and battery levels sorted lowest first on the right">
<p align="center"><sub>macOS · main branch · simulated data</sub></p>

## What you can do

BlueDesk brings paired devices and nearby scan results into one window. See which headphones are still connected, find out whether your keyboard needs charging, or inspect the data a sensor reports.

- **Overview** — Filter by connection status and check which devices need charging. Readings at 20% or below appear in red.
- **Controls** — Adjust system volume and media playback. Check signal strength, firmware or heart rate when available.
- **BLE inspection** — Browse GATT services, read characteristics, subscribe to notifications and write documented values. Filter and export the activity log.

BlueDesk uses Python, PySide6 and Bleak. On macOS, it adds local Liquid Glass menus for [device types](docs/screenshots/types-en.png), [device actions](docs/screenshots/actions-en.png) and [preferences](docs/screenshots/preferences-en.png). Windows uses Qt controls.

## Get started

Download the ZIP for your system and processor from [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases). On macOS, unzip and move `BlueDesk.app` to Applications. On Windows, extract the entire ZIP and open `BlueDesk.exe`.

BlueDesk opens with your computer’s devices. Choose **Preferences → Preview demo devices** for a tour. To try the latest menus shown here, [run from source](docs/guide.md#run-from-source) with `--demo`.

[Platform support](docs/guide.md#using-your-devices) · [How it works](docs/guide.md#how-it-works) · [Privacy](docs/guide.md#privacy) · [Offline UI build](glass/README.md)
