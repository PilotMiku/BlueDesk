"""Bluetooth keyboard control panel."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QSlider

from ...i18n import tr
from ..surfaces import ChoiceBox
from ..theme import color
from ..widgets import PlainLabel as QLabel
from ..widgets import MetricTile, make_button, make_pill
from .base import ControlPanel


class KeyboardPanel(ControlPanel):
    def _build(self) -> None:
        top = QHBoxLayout()
        top.setSpacing(13)
        light, light_body = self.card(
            tr("背光亮度", "Backlight"), tr("调节键盘背光与灯效", "Brightness and effects"), (tr("需要厂商协议", "Needs vendor support"), "red"), add=False
        )
        row = QHBoxLayout()
        self.light_value = QLabel("%d%%" % int(self.device.metadata.get("backlight") or 65))
        self.light_value.setObjectName("PercentBig")
        self.light_value.setStyleSheet("color: %s;" % color("green"))
        row.addWidget(self.light_value)
        row.addStretch(1)
        self.light_state = make_pill(tr("未加载协议", "No protocol"), "red")
        row.addWidget(self.light_state, 0, Qt.AlignVCenter)
        light_body.addLayout(row)
        self.light_slider = QSlider(Qt.Horizontal)
        self.light_slider.setRange(0, 100)
        self.light_slider.setValue(int(self.device.metadata.get("backlight") or 65))
        self.light_slider.setEnabled(False)
        self.light_slider.valueChanged.connect(lambda value: self.light_value.setText("%d%%" % value))
        light_body.addWidget(self.light_slider)
        mode_row = QHBoxLayout()
        self.mode = ChoiceBox(tr("背光效果", "Lighting effect"))
        self.mode.addItems([tr("常亮", "Steady"), tr("呼吸", "Breathing"), tr("涟漪", "Ripple"), tr("星光", "Starlight"), tr("关闭", "Off")])
        self.mode.setEnabled(False)
        mode_row.addWidget(self.mode, 1)
        self.apply = make_button(tr("应用", "Apply"), "primary")
        self.apply.setEnabled(False)
        mode_row.addWidget(self.apply)
        light_body.addLayout(mode_row)
        top.addWidget(light, 2)

        self.battery = self.battery_card()
        self.battery.setMinimumWidth(205)
        top.addWidget(self.battery, 1)
        self.layout.addLayout(top)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.signal_tile = MetricTile(tr("信号强度", "Signal"), "—", "RSSI")
        self.layout_tile = MetricTile(tr("布局", "Layout"), str(self.device.metadata.get("layout") or "—"), "ANSI / ISO")
        self.link_tile = MetricTile(tr("连接状态", "Connection"), tr("未连接", "Disconnected"), "BLE HID")
        metrics.addWidget(self.signal_tile)
        metrics.addWidget(self.layout_tile)
        metrics.addWidget(self.link_tile)
        self.layout.addLayout(metrics)

        mapping, mapping_body = self.card(
            tr("按键映射", "Key mapping"),
            tr("把物理按键映射到功能或组合键", "Assign functions or shortcuts to keys"),
            (tr("需要厂商协议", "Needs vendor support"), "red"),
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.addWidget(self._muted(tr("物理按键", "Key")), 0, 0)
        grid.addWidget(self._muted(tr("映射功能", "Function")), 0, 1)
        grid.addWidget(self._muted(tr("状态", "Status")), 0, 2)
        rows = (
            ("F1 – F12", tr("媒体键 / 宏", "Media keys / macros"), tr("需要厂商配置工具", "Vendor app required")),
            ("Caps Lock", "Ctrl / Esc", tr("系统可重映射", "System mapping")),
            (tr("右侧 Alt", "Right Alt"), "Command / Win", tr("系统可重映射", "System mapping")),
            (tr("Fn 组合键", "Fn shortcuts"), tr("亮度 / 音量", "Brightness / volume"), tr("固件层控制", "Firmware")),
        )
        for index, (key, action, state) in enumerate(rows, start=1):
            grid.addWidget(QLabel(key), index, 0)
            value = QLabel(action)
            value.setStyleSheet("color: %s;" % color("muted"))
            grid.addWidget(value, index, 1)
            status = QLabel(state)
            status.setObjectName("Faint")
            grid.addWidget(status, index, 2)
        mapping_body.addLayout(grid)

        self.notice(
            tr("背光与按键映射依赖厂商 HID/GATT 协议", "Lighting and key mapping require a vendor HID or GATT protocol"),
            tr(
                "标准 BLE HID 只定义输入报告，不定义背光或按键重映射。"
                "Blueprint 层已预留 set_backlight() / set_key_mapping() 接口；"
                "接入厂商协议后可替换为真实读写。",
                "Standard BLE HID does not define backlighting or key mapping. A compatible adapter can"
                " use the set_backlight() and set_key_mapping() interfaces.",
            ),
        )

    @staticmethod
    def _muted(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Faint")
        return label

    def refresh(self) -> None:
        self.signal_tile.set_value(
            "%d dBm" % self.device.rssi if self.device.rssi is not None else "—",
            "RSSI",
        )
        self.link_tile.set_value(self.device.state.label, self.device.transport.label)
        self.refresh_battery()
