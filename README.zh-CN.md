<p align="center">
  <img src="assets/BlueDesk.png" width="104" height="104" alt="BlueDesk 应用图标">
</p>

<h1 align="center">BlueDesk</h1>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

<p align="center">
  在 macOS 和 Windows 上管理蓝牙设备，查看电量和信号强度、控制音频播放、浏览低功耗蓝牙（BLE）服务。
</p>

<p align="center">
  <a href="https://github.com/PilotMiku/BlueDesk/releases">下载 v0.2.0</a> · <a href="#体验演示模式">体验演示模式</a> · <a href="#从源码运行">从源码运行</a> · <a href="LICENSE">MIT 许可证</a>
</p>

<img src="docs/screenshots/overview-zh.png" width="100%" alt="BlueDesk 主窗口中的模拟设备列表、连接状态和设备控制面板">
<p align="center"><sub>截图中的设备和数据均为模拟值。</sub></p>

## 安装

在 [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases) 的 **Assets** 下选择适合操作系统和处理器的 ZIP。可用架构、最低系统版本和签名情况以该版本的说明及附件为准。安装包已包含 Python 和 Qt。

- **macOS**　解压后将 `BlueDesk.app` 拖入「应用程序」。Apple 芯片对应 `arm64`，Intel 对应 `x86_64`。
- **Windows**　完整解压 ZIP，保留目录内所有文件，打开 `BlueDesk` 文件夹中的 `BlueDesk.exe`。

本地打包脚本在 macOS 上使用临时签名，未做 Apple 公证，Windows 版也没有发布者签名。如果系统阻止打开，或暂无适合本机的安装包，可[从源码运行](#从源码运行)。

## 体验演示模式

正常启动时，应用会列出已配对设备并开始 BLE 扫描。点击「演示数据」可体验八台模拟设备。如果想在启动时直接进入演示模式，跳过蓝牙访问，可带上 `--demo` 参数。

```sh
# macOS，已将应用拖入「应用程序」
/Applications/BlueDesk.app/Contents/MacOS/BlueDesk --demo
```

```powershell
# Windows PowerShell，在解压后的 BlueDesk 文件夹内运行
.\BlueDesk.exe --demo
```

选择耳机试用音频控制，再切换到手环查看「GATT 服务」。演示模式会模拟连接、音量和数据传输。点击「退出演示并扫描」会退出演示并开始扫描。下次正常启动时也会使用真实设备。

### 语言和外观

在「偏好设置 → 语言」或 **Preferences → Language** 选择简体中文、English 或跟随系统。「外观」可选跟随系统、浅色或深色。开启「减少动态效果」可关闭筛选条和标签页的滑动动画。偏好设置保存在本机。

## 使用真实设备

按名称或地址搜索，按连接状态或类型筛选，再选中一台设备。「控制面板」会随设备类型切换。电量、心率和固件信息取决于设备或系统提供的数据。均衡器、DPI 和背光控制需要兼容的厂商协议。

| 功能 | macOS | Windows |
| --- | --- | --- |
| BLE | 通过 CoreBluetooth 访问，首次使用时按提示授予蓝牙权限。 | 通过 WinRT 访问，发现设备失败时检查蓝牙开关和应用权限。 |
| 经典蓝牙 | 通过 IOBluetooth 连接或断开支持的已配对设备，也可选用 `blueutil`。 | 查看已配对设备，在 Windows 设置中连接或断开。 |
| 音频 | 调整系统输出音量，控制「音乐」或 Spotify 播放，可能需要自动化权限。 | 通过 `pycaw` 和 `comtypes` 调整系统输出音量，支持媒体按键。 |

新设备请先在系统设置中配对。音量滑块调整的是**当前系统输出音量**。连接 BLE 设备后，可在「GATT 服务」中浏览设备提供的特征值。只写入设备文档明确支持的数据。

## 数据与隐私

设置中可能保存最近使用的设备名称和地址。磁盘日志以及默认导出的 CSV、JSON、TXT 会用代号替换设备地址，并隐藏通信内容。勾选「包含设备身份和通信内容」会导出本次会话的敏感信息，分享前请检查文件。

默认数据目录为 macOS 的 `~/Library/Application Support/BlueDesk/` 或 Windows 的 `%APPDATA%\BlueDesk\`。可设置 `BLUEDESK_DATA_DIR` 指定其他目录。

## 从源码运行

BlueDesk 使用 Python 3.11 及以上版本和 PySide6。以下示例采用 Python 3.14。操作系统需支持所选的 Python 和 Qt 版本。

```sh
git clone https://github.com/PilotMiku/BlueDesk.git
cd BlueDesk
```

**macOS**

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m bluedesk --demo --language zh --appearance dark
.venv/bin/python -m pytest -q
```

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[windows,dev]"
.\.venv\Scripts\python.exe -m bluedesk --demo --language zh --appearance dark
.\.venv\Scripts\python.exe -m pytest -q
```

去掉 `--demo` 即可使用真实设备。`--no-scan` 会跳过启动时的 BLE 扫描，仍会读取系统已配对设备。

### 本地打包

在目标操作系统上单独创建并激活一个干净的 Python 3.14 虚拟环境，然后在仓库根目录运行以下命令。

```sh
python -m pip install --only-binary=:all: -r requirements-build.txt
python -m pip check
python scripts/package.py
```

脚本使用 PyInstaller 构建应用，解压 ZIP 后分别以中英文启动打包后的演示版。验证通过的压缩包和 `SHA256SUMS.txt` 保存在 `dist/release/`。演示检查不涵盖真实设备兼容性。

[v0.1.0 技术资料与原文索引](REFERENCE.zh-CN.md) · [许可证](LICENSE)
