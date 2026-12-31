"""Device sidebar and device cards."""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .widgets import ElidedLabel, PlainLabel as QLabel
from ..i18n import tr
from ..models import ConnectionState, DeviceInfo, DeviceType, Transport
from .icons import DeviceGlyph
from .theme import color
from .widgets import RssiBars, StatusDot, make_button, make_pill, repolish, plain_tooltip
from .surfaces import FilterStrip


class _AddressLabel(QLabel):
    """Keep the distinguishing suffix visible when several devices share a prefix."""

    _address = ""

    def set_address(self, text: str) -> None:
        self._address = text
        self.setText(self.fontMetrics().elidedText(text, Qt.ElideLeft, self.width()))

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.set_address(self._address)


class DeviceCard(QFrame):
    selected = Signal(str)
    action_requested = Signal(str)
    navigate = Signal(str, int)

    def __init__(self, device: DeviceInfo, is_selected: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.key = device.key
        self._identity = self._status = None
        self.setObjectName("DeviceCard")
        self.setProperty("selected", "true" if is_selected else "false")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("QFrame#DeviceCard:focus { border: 1px solid %s; }" % color("accent"))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QGridLayout(self)
        layout.setContentsMargins(9, 7, 9, 7)
        layout.setHorizontalSpacing(7)
        layout.setVerticalSpacing(3)
        layout.setColumnStretch(1, 1)

        self.glyph = DeviceGlyph(device.device_type, 38)
        layout.addWidget(self.glyph, 0, 0, 2, 1, Qt.AlignCenter)
        self.name = ElidedLabel()
        self.name.setStyleSheet("font-size: 14px; font-weight: 600;")
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        # Keep the entire top line for names, even when the action is "Disconnect".
        layout.addWidget(self.name, 0, 1, 1, 2)

        self.meta = ElidedLabel()
        self.meta.setObjectName("Faint")
        self.meta.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout.addWidget(self.meta, 1, 1)
        self.action = QPushButton()
        self.action.setCursor(Qt.PointingHandCursor)
        self.action.setStyleSheet("font-size: 12px; padding: 4px 11px; border-radius: 13px;")
        self.action.clicked.connect(self._request_action)
        layout.addWidget(self.action, 1, 2, Qt.AlignRight)

        self.rssi_bars = RssiBars(device.rssi)
        layout.addWidget(self.rssi_bars, 2, 0, Qt.AlignCenter)
        signal = QHBoxLayout()
        signal.setSpacing(5)
        self.rssi = QLabel()
        self.rssi.setObjectName("Faint")
        signal.addWidget(self.rssi)
        self.address = _AddressLabel()
        self.address.setObjectName("Faint")
        self.address.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        signal.addWidget(self.address, 1)
        layout.addLayout(signal, 2, 1)

        status = QHBoxLayout()
        status.setSpacing(1)
        status.addStretch(1)
        self.dot = StatusDot()
        status.addWidget(self.dot)
        self.state = QLabel()
        self.state.setObjectName("Faint")
        status.addWidget(self.state)
        layout.addLayout(status, 2, 2)
        self.update_device(device)

    def update_device(self, device: DeviceInfo) -> None:
        """Compare rendered fields because the controller mutates devices in place."""
        self.device = device
        identity = (
            device.address, device.display_name, device.device_type, device.transport, device.paired,
            device.classification_reason, device.confidence, bool(device.metadata.get("demo")),
        )
        if identity != self._identity:
            self._identity = identity
            self.glyph.set_device_type(device.device_type)
            name = " ".join(device.display_name.splitlines())
            self.name.setText(name)
            self.name.setToolTip(device.display_name)
            self.setAccessibleName(name)
            bits = [
                device.device_type.short_label,
                device.transport.label if device.transport is not Transport.UNKNOWN else tr("蓝牙", "Bluetooth"),
            ]
            if device.paired:
                bits.append(tr("已配对", "Paired"))
            self.meta.setText(" · ".join(bits))
            self.meta.setToolTip(self.meta.text())
            self.address.set_address("" if device.metadata.get("demo") else device.short_address)
            self.address.setAccessibleName(device.address)
            self.address.setToolTip(device.address)
            self.setToolTip(plain_tooltip(
                tr("%s\n%s\n识别：%s（%s, %.0f%%）", "%s\n%s\nType: %s (%s, %.0f%%)")
                % (device.display_name, device.address, device.device_type.label,
                   device.classification_label or device.transport.label, device.confidence * 100)
            ))
        if self.rssi_bars.rssi != device.rssi or not self.rssi.text():
            self.rssi_bars.set_rssi(device.rssi)
            self.rssi.setText("—" if device.rssi is None else "%d dBm" % device.rssi)
        status = (device.state, device.connected)
        if status != self._status:
            self._status = status
            self.dot.set_active(device.connected or device.state is ConnectionState.CONNECTING)
            self.state.setText(device.state.label)
            role = {
                ConnectionState.CONNECTED: "green",
                ConnectionState.FAILED: "red",
                ConnectionState.CONNECTING: "amber",
                ConnectionState.DISCONNECTING: "amber",
            }.get(device.state, "faint")
            self.state.setStyleSheet("color: %s; font-size: 11px;" % color(role))
            self._configure_action(device)
        self.action.setAccessibleName("%s · %s" % (self.action.text(), self.name.text()))
        self.setAccessibleDescription("%s · %s · %s" % (self.meta.text(), self.state.text(), self.rssi.text()))

    def _configure_action(self, device: DeviceInfo) -> None:
        busy = device.state in (ConnectionState.CONNECTING, ConnectionState.DISCONNECTING)
        if busy:
            text = tr("连接中", "Connecting") if device.state is ConnectionState.CONNECTING else tr("断开中", "Disconnecting")
        elif device.connected:
            text = tr("断开", "Disconnect")
        elif device.state is ConnectionState.FAILED:
            text = tr("重试", "Retry")
        else:
            text = tr("连接", "Connect")
        self.action.setText(text)
        self.action.setEnabled(not busy)
        self.action.setProperty("variant", "ghost" if busy or device.connected else "primary")
        repolish(self.action)

    def _request_action(self) -> None:
        self.action_requested.emit(self.device.address)

    def set_selected(self, selected: bool) -> None:
        value = "true" if selected else "false"
        if self.property("selected") != value:
            self.setProperty("selected", value)
            repolish(self)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.selected.emit(self.device.address)
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key_Enter, Qt.Key_Return, Qt.Key_Space):
            self.selected.emit(self.device.address)
        elif event.key() in (Qt.Key_Up, Qt.Key_Down):
            self.navigate.emit(self.key, -1 if event.key() == Qt.Key_Up else 1)
        else:
            super().keyPressEvent(event)
            return
        event.accept()


class Sidebar(QFrame):
    selection_changed = Signal(str)
    connect_requested = Signal(str)
    filters_changed = Signal()
    scan_toggle_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setMinimumWidth(318)
        self.setMaximumWidth(430)
        self._selected_key = ""
        self._loading = False
        self._scanning = False
        self._scan_message = ""
        self._demo = False
        self._last_filters = None
        self._devices: List[DeviceInfo] = []
        self._cards: List[DeviceCard] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(7)
        title = QLabel(tr("设备", "Devices"))
        title.setStyleSheet("font-size: 17px; font-weight: 700;")
        header.addWidget(title)
        self.count_pill = make_pill("0", "blue")
        self.count_pill.setMinimumWidth(32)
        header.addWidget(self.count_pill)
        header.addStretch(1)
        self.scan_btn = QToolButton()
        self.scan_btn.setObjectName("IconButton")
        self.scan_btn.setText("↻")
        self.scan_btn.setFocusPolicy(Qt.StrongFocus)
        self.scan_btn.setCursor(Qt.PointingHandCursor)
        self.scan_btn.clicked.connect(self.scan_toggle_requested.emit)
        header.addWidget(self.scan_btn)
        layout.addLayout(header)

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("搜索名称或地址…", "Search by name or address"))
        self.search.setAccessibleName(tr("搜索设备", "Search devices"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(lambda _text: self.filters_changed.emit())
        layout.addWidget(self.search)

        self.chip_group = QButtonGroup(self)
        self.chip_group.setExclusive(True)
        self.strip = FilterStrip(self.chip_group)
        chips = QHBoxLayout(self.strip)
        chips.setContentsMargins(3, 3, 3, 3)
        chips.setSpacing(0)
        for index, (label, mode) in enumerate(
            ((tr("全部", "All"), "all"), (tr("已配对", "Paired"), "paired"), (tr("附近", "Nearby"), "nearby"), (tr("已连接", "Connected"), "connected"))
        ):
            chip = QToolButton()
            chip.setObjectName("FilterChip")
            chip.setText(label)
            chip.setFocusPolicy(Qt.StrongFocus)
            chip.setCheckable(True)
            chip.setCursor(Qt.PointingHandCursor)
            chip.setProperty("mode", mode)
            if index == 0:
                chip.setChecked(True)
            self.chip_group.addButton(chip, index)
            chip.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            chips.addWidget(chip)
        self.chip_group.idClicked.connect(lambda _id: self.filters_changed.emit())
        layout.addWidget(self.strip)

        self.type_combo = QComboBox()
        self.type_combo.setAccessibleName(tr("设备类型", "Device type"))
        self.type_combo.addItem(tr("全部设备类型", "All device types"), None)
        for device_type in (
            DeviceType.HEADPHONES,
            DeviceType.SPEAKER,
            DeviceType.CAR_AUDIO,
            DeviceType.MOUSE,
            DeviceType.KEYBOARD,
            DeviceType.GAMEPAD,
            DeviceType.WEARABLE,
        ):
            self.type_combo.addItem(device_type.label, device_type)
        self.type_combo.addItem(DeviceType.PHONE.label, DeviceType.PHONE)
        self.type_combo.addItem(DeviceType.UNKNOWN.label, DeviceType.UNKNOWN)
        self.type_combo.currentIndexChanged.connect(lambda _index: self.filters_changed.emit())
        layout.addWidget(self.type_combo)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 2, 2, 2)
        self.list_layout.setSpacing(7)
        self.empty = QWidget()
        message = QVBoxLayout(self.empty)
        message.setContentsMargins(8, 40, 8, 8)
        message.setSpacing(9)
        self.empty_title = QLabel()
        self.empty_title.setObjectName("SectionTitle")
        self.empty_hint = QLabel()
        self.empty_hint.setObjectName("Faint")
        for label in (self.empty_title, self.empty_hint):
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignCenter)
            message.addWidget(label)
        self.clear_filters = make_button(tr("清除筛选", "Clear filters"), "ghost")
        self.clear_filters.clicked.connect(self._clear_filters)
        message.addWidget(self.clear_filters, 0, Qt.AlignCenter)
        self.list_layout.addWidget(self.empty)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.list_host)
        layout.addWidget(self.scroll, 1)

        self.footer = QLabel()
        self.footer.setObjectName("Faint")
        self.footer.setWordWrap(True)
        layout.addWidget(self.footer)
        self.set_scanning(False)

    # ------------------------------------------------------------------
    def mode(self) -> str:
        button = self.chip_group.checkedButton()
        if button is None:
            return "all"
        return str(button.property("mode") or "all")

    def device_type(self) -> Optional[DeviceType]:
        # Qt can return the string value of a str-based enum from item data.
        value = self.type_combo.currentData()
        return DeviceType(value) if value else None

    def query(self) -> str:
        return self.search.text().strip()

    def apply_filter(self, mode: str) -> None:
        """Replace all filters with one status, publishing a single change."""
        buttons = {b.property("mode"): b for b in self.chip_group.buttons()}
        if mode not in buttons:
            raise ValueError(f"Unknown device filter {mode!r}")
        # Let the child controls refresh their own state (e.g. the clear icon).
        with QSignalBlocker(self):
            self.search.clear()
            self.type_combo.setCurrentIndex(0)
            buttons[mode].setChecked(True)
        self.filters_changed.emit()

    def _clear_filters(self) -> None:
        self.apply_filter("all")
        self.search.setFocus()

    def _navigate(self, key: str, step: int) -> None:
        index = next((i for i, card in enumerate(self._cards) if card.key == key), None)
        if index is None or not 0 <= index + step < len(self._cards):
            return
        card = self._cards[index + step]
        card.setFocus(Qt.OtherFocusReason)
        self.scroll.ensureWidgetVisible(card, 0, 6)
        self.selection_changed.emit(card.device.address)

    def set_loading(self, loading: bool) -> None:
        self._loading = loading
        self._update_empty()

    def set_scanning(self, scanning: bool, message: str = "") -> None:
        self._scanning = scanning
        self.scan_btn.setText("■" if scanning else "↻")
        self.scan_btn.setStyleSheet("color: %s;" % color("red") if scanning else "")
        label = tr("停止扫描", "Stop scanning") if scanning else tr("开始扫描", "Start scanning")
        self.scan_btn.setToolTip(label)
        self.scan_btn.setAccessibleName(label)
        self._scan_message = message
        self._update_footer()
        self._update_empty()

    def _update_empty(self) -> None:
        if self._cards:
            self.empty.hide()
            return
        filtered = bool(self.query() or self.device_type() or self.mode() != "all")
        if filtered:
            title = tr("没有匹配的设备", "No matching devices")
            hint = tr("换个关键词，或清除筛选条件。", "Try another search or clear your filters.")
        elif self._scanning:
            title = tr("正在扫描附近设备…", "Scanning nearby…")
            hint = tr("请让设备保持可被发现。", "Keep your Bluetooth device discoverable.")
        elif self._loading:
            title = tr("正在读取配对设备…", "Loading paired devices…")
            hint = tr("正在获取系统蓝牙列表。", "Checking your system Bluetooth list.")
        else:
            title = tr("尚未发现设备", "No devices found")
            hint = tr("打开蓝牙，点击上方扫描按钮。", "Turn on Bluetooth, then start a scan above.")
        self.empty_title.setText(title)
        self.empty_hint.setText(hint)
        self.clear_filters.setVisible(filtered)
        self.empty.show()

    def set_devices(self, devices: List[DeviceInfo], selected_key: str = "") -> None:
        """Reconcile by stable identity. RSSI-only updates never replace a row."""
        bar = self.scroll.verticalScrollBar()
        position = bar.value()
        filters = (self.mode(), self.query(), self.device_type())
        changed_filter = filters != self._last_filters
        self._last_filters = filters
        self._devices = devices
        self._selected_key = selected_key
        previous = {card.key: card for card in self._cards}
        new_keys = [device.key for device in devices]
        reordered = new_keys != list(previous)
        anchor = None
        if position and reordered and not changed_filter:
            # Keep a still-visible row stationary if devices above it move or disappear.
            remaining = set(new_keys)
            for card in self._cards:
                if card.key in remaining and card.geometry().bottom() >= position:
                    anchor = (card, card.y() - position)
                    break

        rows = []
        for device in devices:
            card = previous.pop(device.key, None)
            if card is None:
                card = DeviceCard(device, device.key == selected_key, self.list_host)
                card.selected.connect(self.selection_changed.emit)
                card.action_requested.connect(self.connect_requested.emit)
                card.navigate.connect(self._navigate)
            else:
                card.update_device(device)
                card.set_selected(device.key == selected_key)
            rows.append(card)

        for card in previous.values():
            self.list_layout.removeWidget(card)
            card.hide()
            card.deleteLater()
        self._cards = rows
        if reordered:
            self.count_pill.setText(str(len(rows)))
            for index, card in enumerate(rows):
                if self.list_layout.itemAt(index).widget() is not card:
                    self.list_layout.removeWidget(card)
                    self.list_layout.insertWidget(index, card)
                    card.show()
        self._update_empty()
        if reordered:
            # Give the scroll range its final size before restoring the anchor.
            height = self.list_layout.sizeHint().height()
            self.list_host.setMinimumHeight(height)
            self.list_host.resize(self.list_host.width(), max(self.scroll.viewport().height(), height))
            self.list_layout.activate()
        if changed_filter:
            bar.setValue(0)
        elif anchor:
            card, offset = anchor
            bar.setValue(card.y() - offset)

    def set_selected(self, key: str) -> None:
        self._selected_key = key
        for card in self._cards:
            card.set_selected(card.key == key)
            if card.key == key:
                self.scroll.ensureWidgetVisible(card, 0, 6)

    def set_demo_visible(self, visible: bool) -> None:
        self._demo = visible
        self.scan_btn.setVisible(not visible)
        self._update_footer()

    def _update_footer(self) -> None:
        if self._demo:
            text = tr("演示模式：设备与数据均为模拟值", "Demo devices and readings are simulated.")
        elif self._scan_message:
            text = self._scan_message
        elif self._scanning:
            text = tr("正在扫描附近 BLE 设备…", "Scanning for nearby BLE devices…")
        else:
            text = tr("BLE 实时扫描 · 经典蓝牙来自系统配对列表", "Live BLE scan and paired Bluetooth devices")
        self.footer.setText(text)
