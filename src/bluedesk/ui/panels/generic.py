"""Generic Bluetooth device panel and gamepad variant."""
from __future__ import annotations

from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout

from ...i18n import tr
from ..theme import color
from ..widgets import PlainLabel as QLabel
from ..widgets import MetricTile, clear_layout, make_button
from .base import ControlPanel, InfoRow


class GenericPanel(ControlPanel):
    def _build(self) -> None:
        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.signal_tile = MetricTile(tr("信号强度", "Signal"), "—", "RSSI")
        self.link_tile = MetricTile(tr("连接状态", "Connection"), tr("未连接", "Disconnected"), tr("GATT / 系统", "GATT / system"))
        self.service_tile = MetricTile(tr("GATT 服务", "GATT services"), "—", tr("连接后发现", "On connection"))
        metrics.addWidget(self.signal_tile)
        metrics.addWidget(self.link_tile)
        metrics.addWidget(self.service_tile)
        self.layout.addLayout(metrics)

        info, info_body = self.card(tr("设备信息", "Device details"), tr("来自扫描广播与系统配对列表", "From advertisements and paired devices"))
        self.address_row = InfoRow(tr("地址 / 设备 ID", "Address / device ID"), self.device.address or "—")
        self.transport_row = InfoRow(tr("传输", "Transport"), self.device.transport.label)
        self.paired_row = InfoRow(tr("配对状态", "Pairing"), tr("已配对", "Paired") if self.device.paired else tr("未配对", "Unpaired"))
        self.source_row = InfoRow(tr("发现来源", "Source"), self.device.source)
        self.confidence_row = InfoRow(tr("类型置信度", "Confidence"), "%.0f%%" % (self.device.confidence * 100))
        for row in (
            self.address_row,
            self.transport_row,
            self.paired_row,
            self.source_row,
            self.confidence_row,
        ):
            info_body.addWidget(row)

        identify, identify_body = self.card(
            tr("设备类型识别", "Device classification"),
            tr("Class of Device · Appearance · Service UUID · 名称", "Class of Device · Appearance · Service UUID · Name"),
            (self.device.device_type.short_label, "blue"),
        )
        self.identify_big = QLabel(self.device.device_type.label)
        self.identify_big.setObjectName("HeroTitle")
        self.identify_big.setStyleSheet("color: %s;" % color("accent"))
        identify_body.addWidget(self.identify_big)
        self.reason = QLabel(self.device.classification_label or tr("未提供识别依据", "No classification details"))
        self.reason.setObjectName("Muted")
        self.reason.setWordWrap(True)
        identify_body.addWidget(self.reason)
        self.identify_source = QLabel(tr("规则来源：%s", "Rule source · %s") % (self.device.classification_source or "fallback"))
        self.identify_source.setObjectName("Faint")
        identify_body.addWidget(self.identify_source)

        services, services_body = self.card(
            tr("服务与特征值", "Services and characteristics"),
            tr("连接后可在 GATT 标签页读写与订阅", "Connect to read, write or subscribe in the GATT tab."),
        )
        self.services_preview = QVBoxLayout()
        self.services_preview.setSpacing(4)
        services_body.addLayout(self.services_preview)
        service_actions = QHBoxLayout()
        gatt = make_button(tr("打开 GATT 浏览器", "Open GATT"), "primary")
        gatt.clicked.connect(lambda: self.tab_requested.emit("gatt"))
        logs = make_button(tr("通信日志", "Activity log"), "ghost")
        logs.clicked.connect(lambda: self.tab_requested.emit("logs"))
        service_actions.addWidget(gatt)
        service_actions.addWidget(logs)
        service_actions.addStretch(1)
        services_body.addLayout(service_actions)

        actions, actions_body = self.card(tr("通用操作", "Actions"), tr("连接、系统设置与设备地址", "Connection, settings and address"))
        row = QHBoxLayout()
        self.connect_btn = make_button(tr("连接设备", "Connect"), "primary")
        self.connect_btn.clicked.connect(self._toggle_connection)
        system = make_button(tr("系统蓝牙设置", "Bluetooth settings"), "ghost")
        system.clicked.connect(self.controller.open_bluetooth_settings)
        copy = make_button(tr("复制地址", "Copy address"), "ghost")
        copy.clicked.connect(self._copy_address)
        log_btn = make_button(tr("记录日志", "Log snapshot"), "ghost")
        log_btn.clicked.connect(self._log_snapshot)
        for button in (self.connect_btn, system, copy, log_btn):
            row.addWidget(button)
        row.addStretch(1)
        actions_body.addLayout(row)

        self.notice(
            tr("通用设备模式", "Generic device"),
            tr(
                "未识别的设备仍可进行连接/断开、RSSI 观察、GATT 服务浏览、特征值读写与通知订阅。"
                "所有写操作都会记录到日志，便于调试硬件协议。",
                "For unrecognized devices, you can still connect, check the signal, browse GATT, read "
                "and write characteristics, and subscribe to notifications. BlueDesk logs all writes.",
            ),
        )

    def _toggle_connection(self) -> None:
        self.controller.toggle_connection(self.device.address)

    def _copy_address(self) -> None:
        QApplication.clipboard().setText(self.device.address)
        self.controller.status_message.emit(tr("设备地址已复制", "Device address copied"))
        self.controller.log("INFO", tr("已复制地址 %s", "Copied address %s") % self.device.address, address=self.device.address)

    def _log_snapshot(self) -> None:
        self.controller.log(
            "INFO",
            tr("设备快照：%s", "Device snapshot · %s") % self.device.to_dict(),
            address=self.device.address,
            category="device",
        )
        self.controller.status_message.emit(tr("设备快照已写入日志", "Device snapshot saved to the log"))

    def _render_services(self) -> None:
        clear_layout(self.services_preview)
        services = self.controller.services_for(self.device.address)
        self.service_tile.set_value(str(len(services)) if services else "—", tr("连接后发现", "On connection"))
        if not services:
            label = QLabel(tr("尚未发现 GATT 服务。连接 BLE 设备后自动读取。", "No GATT services yet. Connect a BLE device to discover them."))
            label.setObjectName("Faint")
            label.setWordWrap(True)
            self.services_preview.addWidget(label)
            return
        shown = 0
        for service in services[:4]:
            chars = len(service.characteristics)
            suffix = tr("%d 个特征值", "%d characteristic" if chars == 1 else "%d characteristics") % chars
            text = "%s  ·  %s" % (service.description or service.uuid, suffix)
            row = QLabel(text)
            row.setWordWrap(True)
            row.setStyleSheet("color: %s;" % color("muted"))
            self.services_preview.addWidget(row)
            shown += 1
        if len(services) > shown:
            remaining = len(services) - shown
            more = QLabel(tr(
                "还有 %d 个服务，请在 GATT 标签页查看。",
                "See %d more service in GATT." if remaining == 1 else "See %d more services in GATT.",
            ) % remaining)
            more.setObjectName("Faint")
            more.setWordWrap(True)
            self.services_preview.addWidget(more)

    def refresh(self) -> None:
        self.signal_tile.set_value(
            "%d dBm" % self.device.rssi if self.device.rssi is not None else "—",
            "RSSI",
        )
        self.link_tile.set_value(self.device.state.label, self.device.transport.label)
        self.address_row.set_value(self.device.address or "—")
        self.transport_row.set_value(self.device.transport.label)
        self.paired_row.set_value(tr("已配对", "Paired") if self.device.paired else tr("未配对", "Unpaired"))
        self.source_row.set_value(self.device.source)
        self.confidence_row.set_value("%.0f%%" % (self.device.confidence * 100))
        self.identify_big.setText(self.device.device_type.label)
        self.identify_big.setStyleSheet("color: %s;" % color("accent"))
        self.reason.setText(self.device.classification_label or tr("未提供识别依据", "No classification details"))
        self.identify_source.setText(tr("规则来源：%s", "Rule source · %s") % (self.device.classification_source or "fallback"))
        self.connect_btn.setText(tr("断开连接", "Disconnect") if self.device.connected else tr("连接设备", "Connect"))
        self.connect_btn.setProperty("variant", "danger" if self.device.connected else "primary")
        self.connect_btn.style().unpolish(self.connect_btn)
        self.connect_btn.style().polish(self.connect_btn)
        self._render_services()
        self.refresh_battery()


class GamepadPanel(GenericPanel):
    def _build(self) -> None:
        super()._build()
        self.battery = self.battery_card()
        self.layout.insertWidget(0, self.battery)

        mapping, mapping_body = self.card(
            tr("手柄按键与摇杆", "Gamepad controls"),
            tr("标准 HID 输入可以读取，重映射依赖厂商协议", "Standard HID reports are available. Remapping requires a vendor protocol."),
            (tr("需要厂商协议", "Needs vendor support"), "red"),
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.addWidget(self._muted(tr("控件", "Control")), 0, 0)
        grid.addWidget(self._muted(tr("标准能力", "Standard input")), 0, 1)
        grid.addWidget(self._muted(tr("高级配置", "Advanced options")), 0, 2)
        for index, (control, standard, advanced) in enumerate(
            (
                ("A / B / X / Y", tr("按键报告", "Button report"), tr("宏 / 连发", "Macros / turbo")),
                (tr("十字键", "D-pad"), tr("方向报告", "Direction report"), tr("映射", "Remapping")),
                (tr("双摇杆", "Analog sticks"), tr("轴报告", "Axis report"), tr("死区 / 曲线", "Dead zone / curve")),
                (tr("扳机键", "Triggers"), tr("模拟轴", "Analog axis"), tr("触发点", "Activation point")),
                (tr("振动马达", "Rumble motors"), tr("输出报告", "Output report"), tr("强度 / 波形", "Strength / pattern")),
            ),
            start=1,
        ):
            grid.addWidget(QLabel(control), index, 0)
            grid.addWidget(QLabel(standard), index, 1)
            hint = QLabel(advanced)
            hint.setObjectName("Faint")
            grid.addWidget(hint, index, 2)
        mapping_body.addLayout(grid)
        self.layout.insertWidget(1, mapping)

    @staticmethod
    def _muted(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Faint")
        return label
