"""Headphone / speaker / car-audio control panel."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from ...i18n import tr
from ..theme import color
from ..widgets import PlainLabel as QLabel
from ..widgets import MetricTile, make_button
from .base import ControlPanel


class AudioPanel(ControlPanel):
    def _build(self) -> None:
        self._updating_volume = False
        self._muted = False

        top = QHBoxLayout()
        top.setSpacing(13)
        volume, volume_body = self.card(
            tr("输出音量", "Volume"), tr("控制系统当前音频输出", "Current system output"), (tr("系统级", "System"), "blue"), add=False
        )
        percent_row = QHBoxLayout()
        self.percent = QLabel("—")
        self.percent.setObjectName("PercentBig")
        self.percent.setStyleSheet("color: %s;" % color("text"))
        percent_row.addWidget(self.percent)
        percent_row.addStretch(1)
        self.volume_state = QLabel(tr("拖动滑杆调整", "Drag to adjust"))
        self.volume_state.setObjectName("Faint")
        percent_row.addWidget(self.volume_state, 0, Qt.AlignBottom)
        volume_body.addLayout(percent_row)
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(0)
        self.volume_slider.valueChanged.connect(self._volume_changed)
        volume_body.addWidget(self.volume_slider)
        controls = QHBoxLayout()
        self.mute_btn = make_button(tr("静音", "Mute"), "ghost", tr("切换系统静音", "Toggle system mute"))
        self.mute_btn.clicked.connect(self._toggle_mute)
        controls.addWidget(self.mute_btn)
        sound = make_button(tr("声音设置", "Sound settings"), "ghost")
        sound.clicked.connect(self.controller.open_sound_settings)
        controls.addWidget(sound)
        controls.addStretch(1)
        volume_body.addLayout(controls)
        top.addWidget(volume, 2)

        self.battery = self.battery_card()
        self.battery.setMinimumWidth(205)
        top.addWidget(self.battery, 1)
        self.layout.addLayout(top)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.signal_tile = MetricTile(tr("信号强度", "Signal"), "—", "RSSI")
        self.signal_tile.value.setStyleSheet("color: %s;" % color("accent"))
        self.link_tile = MetricTile(tr("连接状态", "Connection"), tr("未连接", "Disconnected"), tr("系统 / GATT", "System / GATT"))
        self.type_tile = MetricTile(tr("音频链路", "Audio link"), self.device.transport.label, "A2DP / AVRCP")
        metrics.addWidget(self.signal_tile)
        metrics.addWidget(self.link_tile)
        metrics.addWidget(self.type_tile)
        self.layout.addLayout(metrics)

        media, media_body = self.card(
            tr("媒体控制", "Playback"),
            tr("发送系统媒体按键；macOS 通过 AppleScript 控制播放器", "Uses system media keys. On macOS, BlueDesk uses AppleScript."),
            (tr("系统级", "System"), "blue"),
        )
        media_row = QHBoxLayout()
        media_row.setSpacing(8)
        for command, icon, label in (
            ("previous", "⏮", tr("上一首", "Previous")),
            ("play_pause", "⏯", tr("播放 / 暂停", "Play / Pause")),
            ("next", "⏭", tr("下一首", "Next")),
            ("stop", "⏹", tr("停止", "Stop")),
        ):
            button = QPushButton("%s\n%s" % (icon, label))
            button.setProperty("variant", "media")
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(52)
            button.clicked.connect(lambda _checked=False, cmd=command: self.controller.media_command(cmd))
            media_row.addWidget(button)
        media_body.addLayout(media_row)
        hint = QLabel(tr("媒体指令作用于当前系统默认播放器 / 输出设备，不使用蓝牙私有协议。", "Controls the system’s default player and audio output."))
        hint.setObjectName("Faint")
        hint.setWordWrap(True)
        media_body.addWidget(hint)

        self.eq_card, eq_body = self.card(
            tr("音效均衡器", "Equalizer"),
            tr("5 段 EQ · 标准 A2DP 不携带设备 EQ 指令", "5 bands · A2DP lacks device EQ controls"),
            (tr("需要厂商协议", "Needs vendor support"), "red"),
        )
        eq_row = QHBoxLayout()
        eq_row.setSpacing(16)
        self.eq_sliders = []
        for frequency in ("60", "230", "910", "3600", "14000"):
            column = QVBoxLayout()
            column.setSpacing(5)
            slider = QSlider(Qt.Vertical)
            slider.setRange(-12, 12)
            slider.setValue(0)
            slider.setFixedHeight(108)
            slider.setEnabled(False)
            value_label = QLabel("0 dB")
            value_label.setObjectName("Faint")
            value_label.setAlignment(Qt.AlignCenter)
            slider.valueChanged.connect(
                lambda value, label=value_label: label.setText("%+d dB" % value)
            )
            name = QLabel("%s Hz" % frequency)
            name.setObjectName("Faint")
            name.setAlignment(Qt.AlignCenter)
            column.addWidget(slider, 0, Qt.AlignHCenter)
            column.addWidget(value_label)
            column.addWidget(name)
            eq_row.addLayout(column)
            self.eq_sliders.append(slider)
        eq_row.addStretch(1)
        eq_body.addLayout(eq_row)
        apply_row = QHBoxLayout()
        apply = make_button(tr("应用到设备", "Apply to device"), "primary")
        apply.setEnabled(False)
        reset = make_button(tr("重置", "Reset"), "ghost")
        reset.setEnabled(False)
        apply_row.addWidget(apply)
        apply_row.addWidget(reset)
        apply_row.addStretch(1)
        eq_body.addLayout(apply_row)

        self.notice(
            tr("高级音频功能需要厂商协议", "Advanced audio requires a vendor protocol"),
            tr(
                "音量与媒体传输使用系统能力。EQ、降噪、空间音频、固件升级通常依赖 Sony / Bose / "
                "Jabra / Apple 等厂商私有 GATT 或 RFCOMM 协议，当前版本只提供可替换的协议适配层与界面占位。",
                "Volume and playback use system controls. EQ, noise cancellation, spatial audio and "
                "firmware updates often require a manufacturer’s own GATT or RFCOMM protocol. These "
                "controls are placeholders until an adapter is available.",
            ),
        )

        QTimer.singleShot(0, self._load_volume)

    # ------------------------------------------------------------------
    def _load_volume(self) -> None:
        value = self.controller.get_volume()
        if value is not None:
            self._updating_volume = True
            self.volume_slider.setValue(value)
            self.percent.setText("%d%%" % value)
            self._updating_volume = False

    def _volume_changed(self, value: int) -> None:
        if self._updating_volume:
            return
        self.percent.setText("%d%%" % value)
        self.controller.set_volume(value)

    def _toggle_mute(self) -> None:
        self._muted = not self._muted
        self.mute_btn.setText(tr("取消静音", "Unmute") if self._muted else tr("静音", "Mute"))
        self.controller.set_muted(self._muted)

    def refresh(self) -> None:
        self.signal_tile.set_value(
            "%d dBm" % self.device.rssi if self.device.rssi is not None else "—",
            "RSSI",
        )
        self.link_tile.set_value(self.device.state.label, self.device.transport.label)
        self.type_tile.set_value(self.device.transport.label, "A2DP / AVRCP")
        self.refresh_battery()
