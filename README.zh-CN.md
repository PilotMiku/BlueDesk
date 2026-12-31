<p align="center"><img src="assets/BlueDesk.png" width="88" alt="BlueDesk 应用图标"></p>
<h1 align="center">BlueDesk</h1>
<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>
<p align="center">在 macOS 和 Windows 上管理蓝牙设备、查看电量、控制音频和调试低功耗蓝牙服务。</p>
<p align="center">
  <a href="https://github.com/PilotMiku/BlueDesk/releases">下载</a> · <a href="docs/guide.zh-CN.md">项目指南</a> · <a href="docs/guide.zh-CN.md#从源码运行">从源码运行</a> · <a href="LICENSE">MIT 许可证</a>
</p>

<img src="docs/screenshots/overview-zh.png" width="100%" alt="BlueDesk 深色概览，左侧按类型筛选蓝牙设备，右侧按剩余电量排序">
<p align="center"><sub>macOS 版 · main 分支 · 模拟数据</sub></p>

## 用 BlueDesk 做什么

BlueDesk 把系统已配对的设备和附近扫描到的设备放在一起。你可以快速看出哪副耳机还连着电脑、键盘是否该充电，也可以深入查看传感器上报的数据。

- **设备概览**　按连接状态筛选设备。电量从低到高排列，剩余 20% 及以下时标红。
- **控制面板**　调节系统输出音量和媒体播放，查看设备提供的信号强度、固件版本或心率。
- **蓝牙调试**　浏览低功耗蓝牙（BLE）的 GATT 服务，读取特征值、订阅通知或按协议写入。可筛选并导出通信日志。

BlueDesk 使用 Python、PySide6 和 Bleak 开发。macOS 版的[类型筛选](docs/screenshots/types-zh.png)、[更多操作](docs/screenshots/actions-zh.png)和[偏好设置](docs/screenshots/preferences-zh.png)采用本地加载的 Liquid Glass 菜单。Windows 版使用 Qt 控件。

## 开始使用

从 [GitHub Releases](https://github.com/PilotMiku/BlueDesk/releases) 下载对应系统和处理器的 ZIP。macOS 解压后将 `BlueDesk.app` 移入「应用程序」。Windows 完整解压后运行 `BlueDesk.exe`。

启动后默认显示本机设备。想先试用，可选择「偏好设置 → 查看演示设备」。体验图中的最新菜单可[从源码运行](docs/guide.zh-CN.md#从源码运行)并添加 `--demo`。

[平台与设备支持](docs/guide.zh-CN.md#使用真实设备) · [项目结构](docs/guide.zh-CN.md#项目结构) · [数据与隐私](docs/guide.zh-CN.md#数据与隐私) · [离线界面构建](glass/README.md)
