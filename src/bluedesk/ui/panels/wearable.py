"""Smart watch / band panel."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout

from ...i18n import tr
from ..theme import color
from ..widgets import PlainLabel as QLabel
from ..widgets import StatusDot, make_button
from .base import ControlPanel


class WearablePanel(ControlPanel):
    def _build(self) -> None:
        top = QHBoxLayout()
        top.setSpacing(13)
        self.battery = self.battery_card()
        self.battery.setMinimumWidth(190)
        top.addWidget(self.battery, 1)

        heart, heart_body = self.card(
            tr("实时心率", "Heart rate"), "0x2A37", (tr("标准 GATT", "Standard GATT"), "green"),
            add=False, stacked_badge=True,
        )
        row = QHBoxLayout()
        self.heart_value = QLabel("—")
        self.heart_value.setObjectName("PercentBig")
        self.heart_value.setStyleSheet("color: %s;" % color("red"))
        row.addWidget(self.heart_value)
        unit = QLabel("bpm")
        unit.setObjectName("Muted")
        row.addWidget(unit, 0, Qt.AlignBottom)
        row.addStretch(1)
        self.heart_dot = StatusDot()
        self.heart_dot.set_active(False)
        row.addWidget(self.heart_dot)
        heart_body.addLayout(row)
        self.heart_hint = QLabel(tr("连接并订阅后更新", "Subscribe to update"))
        self.heart_hint.setObjectName("Faint")
        self.heart_hint.setWordWrap(True)
        heart_body.addWidget(self.heart_hint)
        top.addWidget(heart, 1)

        steps, steps_body = self.card(
            tr("今日步数", "Steps today"), tr("厂商健康服务", "Vendor service"),
            (tr("需要厂商协议", "Vendor protocol"), "red"), add=False, stacked_badge=True,
        )
        self.steps_value = QLabel("—")
        self.steps_value.setObjectName("PercentBig")
        self.steps_value.setStyleSheet("color: %s;" % color("accent"))
        steps_body.addWidget(self.steps_value)
        self.steps_hint = QLabel(tr("连接后同步", "Sync on connect"))
        self.steps_hint.setObjectName("Faint")
        self.steps_hint.setWordWrap(True)
        steps_body.addWidget(self.steps_hint)
        top.addWidget(steps, 1)
        self.layout.addLayout(top)

        firmware, firmware_body = self.card(tr("设备与固件", "Device and firmware"), "Device Information Service 0x180A")
        self.model_row = kv_row(tr("型号", "Model"), "—")
        self.firmware_row = kv_row(tr("固件版本", "Firmware version"), "—")
        self.serial_row = kv_row(tr("序列号", "Serial number"), "—")
        self.manufacturer_row = kv_row(tr("制造商", "Manufacturer"), "—")
        for row_widget in (self.model_row, self.firmware_row, self.serial_row, self.manufacturer_row):
            firmware_body.addWidget(row_widget)
        actions = QHBoxLayout()
        sync = make_button(tr("同步数据", "Sync data"), "primary")
        sync.clicked.connect(lambda: self.controller.refresh_telemetry(self.device.address))
        gatt = make_button(tr("查看 GATT 服务", "View GATT services"), "ghost")
        gatt.clicked.connect(lambda: self.tab_requested.emit("gatt"))
        actions.addWidget(sync)
        actions.addWidget(gatt)
        actions.addStretch(1)
        firmware_body.addLayout(actions)

        self.notice(
            tr("步数、睡眠、血氧等通常不是标准 GATT", "Some health data requires a vendor protocol"),
            tr(
                "心率与电量可通过公开 GATT 特征值读取；步数、睡眠、压力、血氧、通知同步等"
                "通常依赖小米 / 华为 / Garmin / Fitbit 等厂商私有协议与认证。"
                "当前面板会在数据可用时展示，否则保留占位。",
                "Heart rate and battery level use public GATT characteristics. Steps, sleep, stress, "
                "blood oxygen and notification sync often require a vendor protocol and authentication."
                " Missing values appear as a dash.",
            ),
        )

    def refresh(self) -> None:
        telemetry = self.telemetry
        self.refresh_battery()
        if telemetry and telemetry.heart_rate is not None:
            self.heart_value.setText(str(telemetry.heart_rate))
            self.heart_hint.setText(tr("最近一次通知", "Last notification"))
            self.heart_dot.set_active(True)
        else:
            self.heart_value.setText("—")
            self.heart_hint.setText(tr("连接并订阅后更新", "Subscribe to update"))
            self.heart_dot.set_active(False)
            metadata_hr = self.device.metadata.get("heart_rate")
            if metadata_hr:
                self.heart_value.setText(str(metadata_hr))
                self.heart_hint.setText(tr("演示数据", "Demo data"))
        steps = telemetry.steps if telemetry else None
        if steps is None:
            steps = self.device.metadata.get("steps")
        if steps is not None:
            self.steps_value.setText("{:,}".format(int(steps)))
            self.steps_hint.setText(tr("步", "step" if int(steps) == 1 else "steps"))
        else:
            self.steps_value.setText("—")
            self.steps_hint.setText(tr("连接后同步", "Sync on connect"))
        self.model_row.set_value(
            (telemetry and telemetry.model) or self.device.metadata.get("model") or self.device.name or "—"
        )
        self.firmware_row.set_value(
            (telemetry and telemetry.firmware) or self.device.metadata.get("firmware") or "—"
        )
        self.serial_row.set_value((telemetry and telemetry.serial) or "—")
        self.manufacturer_row.set_value((telemetry and telemetry.manufacturer) or "—")


def kv_row(label: str, value: str):
    from .base import InfoRow

    return InfoRow(label, value)
