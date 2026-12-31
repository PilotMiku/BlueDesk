"""Bluetooth mouse control panel."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QGridLayout, QHBoxLayout, QPushButton

from ...i18n import tr
from ..surfaces import FilterStrip
from ..theme import color
from ..widgets import PlainLabel as QLabel
from ...codecs import build_dpi_packet
from ..widgets import MetricTile, make_button, make_pill, repolish
from .base import ControlPanel


class MousePanel(ControlPanel):
    def _build(self) -> None:
        self._dpi = int(self.device.metadata.get("dpi") or 1600)
        self._selected_dpi = self._dpi

        top = QHBoxLayout()
        top.setSpacing(13)
        dpi_card, dpi_body = self.card(
            tr("DPI 档位", "DPI presets"), tr("修改指针灵敏度", "Pointer sensitivity"), (tr("需要厂商协议", "Needs vendor support"), "red"), add=False
        )
        current_row = QHBoxLayout()
        self.dpi_value = QLabel(str(self._dpi))
        self.dpi_value.setObjectName("PercentBig")
        self.dpi_value.setStyleSheet("color: %s;" % color("accent"))
        current_row.addWidget(self.dpi_value)
        current_row.addWidget(QLabel("DPI"))
        current_row.addStretch(1)
        self.protocol_state = make_pill(tr("未加载协议", "No protocol"), "red")
        current_row.addWidget(self.protocol_state, 0, Qt.AlignVCenter)
        dpi_body.addLayout(current_row)
        self.dpi_group = QButtonGroup(self)
        self.dpi_group.setExclusive(True)
        presets = FilterStrip(self.dpi_group)
        presets.setAccessibleName(tr("DPI 档位", "DPI presets"))
        dpi_row = QHBoxLayout(presets)
        dpi_row.setContentsMargins(3, 3, 3, 3)
        dpi_row.setSpacing(0)
        for index, value in enumerate((400, 800, 1600, 3200)):
            button = QPushButton(str(value))
            button.setObjectName("FilterChip")
            button.setMinimumHeight(24)
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setChecked(value == self._dpi)
            self.dpi_group.addButton(button, index)
            button.clicked.connect(lambda _checked=False, dpi=value: self._choose_dpi(dpi))
            dpi_row.addWidget(button)
        dpi_body.addWidget(presets)
        apply_row = QHBoxLayout()
        self.apply_dpi = make_button(tr("应用 DPI", "Apply DPI"), "primary")
        self.apply_dpi.clicked.connect(self._apply_dpi)
        self.apply_dpi.setEnabled(bool(self.device.metadata.get("demo") or self.device.metadata.get("vendor_protocol")))
        apply_row.addWidget(self.apply_dpi)
        profile = QLabel(tr("配置档 %s", "Profile %s") % self.device.metadata.get("profile", 1))
        profile.setObjectName("Faint")
        apply_row.addWidget(profile)
        apply_row.addStretch(1)
        dpi_body.addLayout(apply_row)
        top.addWidget(dpi_card, 2)

        self.battery = self.battery_card()
        self.battery.setMinimumWidth(205)
        top.addWidget(self.battery, 1)
        self.layout.addLayout(top)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.signal_tile = MetricTile(tr("信号强度", "Signal"), "—", "RSSI")
        self.poll_tile = MetricTile(
            tr("轮询率", "Polling rate"),
            "%s Hz" % (self.device.metadata.get("polling_rate") or "—"),
            tr("厂商 HID 报告只读", "Read-only HID report"),
        )
        self.link_tile = MetricTile(tr("连接状态", "Connection"), tr("未连接", "Disconnected"), "BLE HID")
        metrics.addWidget(self.signal_tile)
        metrics.addWidget(self.poll_tile)
        metrics.addWidget(self.link_tile)
        self.layout.addLayout(metrics)

        mapping, mapping_body = self.card(
            tr("按键功能配置", "Button mapping"),
            tr("将鼠标按键映射到常用动作", "Assign actions to mouse buttons"),
            (tr("需要厂商协议", "Needs vendor support"), "red"),
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)
        grid.addWidget(self._muted_label(tr("按键", "Button")), 0, 0)
        grid.addWidget(self._muted_label(tr("当前功能", "Current action")), 0, 1)
        grid.addWidget(self._muted_label(tr("可配置动作", "Options")), 0, 2)
        rows = (
            (tr("左键", "Left"), tr("主点击", "Primary click"), tr("默认 / 双击 / 宏", "Default / double-click / macro")),
            (tr("右键", "Right"), tr("辅助点击", "Secondary click"), tr("默认 / 返回 / 宏", "Default / back / macro")),
            (tr("中键", "Middle"), tr("中键点击", "Middle click"), tr("默认 / 粘贴 / 宏", "Default / paste / macro")),
            (tr("侧键 ×2", "Side ×2"), tr("前进 / 后退", "Forward / back"), tr("默认 / 音量 / 媒体", "Default / volume / playback")),
            (tr("滚轮", "Scroll wheel"), tr("垂直滚动", "Vertical scroll"), tr("默认 / 水平滚动 / 缩放", "Default / horizontal scroll / zoom")),
        )
        for index, (key, current, actions) in enumerate(rows, start=1):
            grid.addWidget(QLabel(key), index, 0)
            value = QLabel(current)
            value.setStyleSheet("color: %s;" % color("muted"))
            grid.addWidget(value, index, 1)
            action = QLabel(actions)
            action.setObjectName("Faint")
            grid.addWidget(action, index, 2)
        mapping_body.addLayout(grid)

        self.notice(
            tr("标准 BLE HID 不提供 DPI / 轮询率配置", "Standard BLE HID lacks DPI and polling rate settings"),
            tr(
                "鼠标厂商通常通过 HID++（Logitech）、私有 HID Report 或厂商 GATT 服务读写配置。"
                "BlueDesk 已提供协议适配器接口和示例 DPI 数据帧，但默认不会向未知设备发送写指令，"
                "以免误改设置。",
                "Manufacturers use protocols such as Logitech HID++, custom HID reports and vendor GATT"
                " services. BlueDesk includes an adapter interface and a sample DPI packet. By default,"
                " it skips writes to unknown devices to protect their settings.",
            ),
        )

    @staticmethod
    def _muted_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Faint")
        return label

    def _choose_dpi(self, dpi: int) -> None:
        self._selected_dpi = dpi
        self.dpi_value.setText(str(dpi))

    def _apply_dpi(self) -> None:
        if self.device.metadata.get("demo"):
            self._dpi = self._selected_dpi
            self.device.metadata["dpi"] = self._dpi
            self.controller.log(
                "INFO",
                tr("演示模式：DPI 切换为 %d（未发送真实指令）", "Demo set DPI to %d without sending a command.") % self._dpi,
                address=self.device.address,
                category="vendor",
            )
            self.controller.status_message.emit(tr("演示模式：DPI 已切换为 %d", "Demo DPI set to %d") % self._dpi)
            return
        if not self.device.metadata.get("vendor_protocol"):
            self.controller.status_message.emit(tr("未加载该鼠标的厂商协议，无法应用 DPI", "A vendor protocol is required to change DPI on this mouse."))
            return
        try:
            packet = build_dpi_packet(self._selected_dpi, int(self.device.metadata.get("profile", 1)))
        except Exception as exc:
            self.controller.status_message.emit(str(exc))
            return
        self.controller.write_characteristic(
            self.device.address,
            "0000ffe1-0000-1000-8000-00805f9b34fb",
            packet,
        )

    def refresh(self) -> None:
        self.signal_tile.set_value(
            "%d dBm" % self.device.rssi if self.device.rssi is not None else "—",
            "RSSI",
        )
        self.link_tile.set_value(self.device.state.label, self.device.transport.label)
        if self.device.metadata.get("demo") or self.device.metadata.get("vendor_protocol"):
            self.protocol_state.setText(tr("演示协议", "Demo") if self.device.metadata.get("demo") else tr("已加载协议", "Protocol loaded"))
            self.protocol_state.setProperty("tone", "green")
            repolish(self.protocol_state)
        self.refresh_battery()
        current = self.device.metadata.get("dpi")
        if current:
            self.dpi_value.setText(str(current))
