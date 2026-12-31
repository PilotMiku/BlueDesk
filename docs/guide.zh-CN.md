# BlueDesk 项目指南

[返回首页](../README.zh-CN.md) · [English](guide.md) · [从源码运行](#从源码运行)

BlueDesk 把系统记录的配对设备和附近扫描到的低功耗蓝牙设备放在同一个窗口。已配对的耳机可能已经关机，附近的传感器也可能从未配对。概览分别统计「已配对」「附近设备」和「已连接」，方便判断下一步该检查电源、连接还是设备本身。

想先熟悉界面，可以用 `--demo` 启动，选择 **Mi Smart Band 8**。在控制面板里查看模拟电量和心率，再打开「GATT 服务」查看设备提供的数据，最后切换到「通信日志」并按 GATT 筛选。整个过程只使用演示数据。

## 安装

在 [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases) 的 **Assets** 下选择适合操作系统和处理器的 ZIP。可用架构、最低系统版本和签名情况以该版本的说明及附件为准。安装包已包含 Python 和 Qt。

- **macOS**　解压后将 `BlueDesk.app` 拖入「应用程序」。Apple 芯片对应 `arm64`，Intel 对应 `x86_64`。
- **Windows**　完整解压 ZIP，保留目录内所有文件，打开 `BlueDesk` 文件夹中的 `BlueDesk.exe`。

本地打包脚本在 macOS 上使用临时签名，未做 Apple 公证，Windows 版也没有发布者签名。如果系统阻止打开，或暂无适合本机的安装包，可[从源码运行](#从源码运行)。

## 设备概览

打开 BlueDesk 即可查看这台电脑上的蓝牙设备。默认会读取系统已配对列表并扫描附近的低功耗蓝牙设备。若只想手动扫描，可关闭「偏好设置 → 启动时自动扫描」。

- 点击「全部设备」「已连接」「已配对」或「附近设备」进入对应列表。同一设备可能出现在多个分类中。
- 「设备电量」按电量从低到高排列，20% 及以下会标红，未上报电量的设备不参与排序。
- 点击列表中的设备即可查看控制面板。查看详情不会主动发起连接。
- 按 `Ctrl+1` 和 `Ctrl+2` 切换概览和设备，按 `Ctrl+F` 搜索。macOS 使用 Command 键代替 Ctrl。

没有设备时，首页会显示当前扫描状态或错误提示。需要试用模拟设备时可选择「偏好设置 → 查看演示设备」，点击「使用真实设备」即可返回。退出应用后不会保留演示模式。

### macOS 菜单与外观

macOS 版把窗口标题和导航合并在一起，保留系统的关闭、最小化和全屏按钮。拖动顶部空白处可移动窗口。点击右上角的齿轮或按 `⌘,` 打开偏好设置。

在 macOS 玻璃界面的「我的设备」旁可以[搜索和选择设备类型](screenshots/types-zh.png)。此筛选只影响左侧列表，右侧仍显示全部电量读数。进入「设备」页后，选中设备即可点击右上角的[「…」菜单](screenshots/actions-zh.png)刷新读数、复制地址或打开通信日志。

macOS 版使用 Liquid Glass UI 的[分级菜单](https://liquidglass.onemorethink.dev/docs/menu)和[下拉菜单](https://liquidglass.onemorethink.dev/docs/dropdown-menu)，并响应系统的「降低透明度」「增强对比度」和「减弱动态效果」。Windows 和无法加载 WebKit 的环境使用 Qt 控件，可在「设备」页的侧栏筛选类型。

在「偏好设置 → 语言」或 **Preferences → Language** 选择简体中文、English 或跟随系统。「外观」可选跟随系统、浅色或深色。开启「减少动态效果」可关闭筛选条和标签页的滑动动画。偏好设置保存在本机。

## 使用真实设备

按名称或地址搜索，按连接状态或类型筛选，再选中一台设备。「控制面板」会随设备类型切换。电量、心率和固件信息取决于设备或系统提供的数据。均衡器、DPI 和背光控制需要兼容的厂商协议。

| 功能 | macOS | Windows |
| --- | --- | --- |
| BLE | 通过 CoreBluetooth 访问，首次使用时按提示授予蓝牙权限。 | 通过 WinRT 访问，发现设备失败时检查蓝牙开关和应用权限。 |
| 经典蓝牙 | 通过 IOBluetooth 连接或断开支持的已配对设备，也可选用 `blueutil`。 | 查看已配对设备，在 Windows 设置中连接或断开。 |
| 音频 | 调整系统输出音量，控制「音乐」或 Spotify 播放，可能需要自动化权限。 | 通过 `pycaw` 和 `comtypes` 调整系统输出音量，支持媒体按键。 |

需要配对时，请使用系统蓝牙设置。音量滑块调整的是**当前系统输出音量**。

### 查看蓝牙服务和通信记录

连接低功耗蓝牙设备后，打开「GATT 服务」并选中一个特征值。属性栏列出设备允许的操作。支持读取时可以查看当前值，支持通知时可以订阅后续变化。写入区可切换 HEX 和文本格式。写入可能改变设备设置，请先核对设备协议。

「通信日志」支持按扫描、连接、GATT 等类别筛选，也可以搜索关键字。排查读数缺失时，先查看连接是否成功，再检查设备是否提供对应的服务和特征值。例如，有些手环提供标准电量服务，步数却需要厂商协议。

## 项目结构

- [桌面程序](../src/bluedesk/controller.py)使用 Python 和 PySide6，集中管理设备列表、筛选条件和当前选择。界面按[设备类型](../src/bluedesk/ui/panels/factory.py)加载音频、键盘、鼠标、手柄、穿戴设备或通用面板。
- [扫描服务](../src/bluedesk/scan_service.py)和[连接管理器](../src/bluedesk/connection_manager.py)通过 Bleak 处理低功耗蓝牙通信。[平台适配层](../src/bluedesk/platform/)负责读取系统配对记录和控制音频。
- macOS 用 WebKit 加载随应用打包的 [Liquid Glass 界面](../glass/README.md)。[界面桥接代码](../src/bluedesk/ui/glass_desktop.py)把菜单选择传回 Qt。设备地址、GATT 数据和日志正文留在桌面程序中。仅修改和重建玻璃界面时需要 Node.js。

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

需要离线预览时，在启动命令末尾添加 `--demo`。`--no-scan` 会跳过启动时的 BLE 扫描，仍会读取系统已配对设备。

### 本地打包

在目标操作系统上单独创建并激活一个干净的 Python 3.14 虚拟环境，然后在仓库根目录运行以下命令。

```sh
python -m pip install --only-binary=:all: -r requirements-build.txt
python -m pip check
python scripts/package.py
```

脚本使用 PyInstaller 构建应用，解压 ZIP 后分别以中英文启动打包后的演示版。验证通过的压缩包和 `SHA256SUMS.txt` 保存在 `dist/release/`。演示检查不涵盖真实设备兼容性。

[macOS 实现说明](macos.md) · [Windows 实现说明](windows.md) · [v0.1.0 技术资料](../REFERENCE.zh-CN.md) · [许可证](../LICENSE)
