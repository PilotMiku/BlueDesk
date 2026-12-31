"""Interactive GATT service browser and characteristic console."""
from __future__ import annotations

import time
from typing import List, Optional, Set, Tuple

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QSizePolicy,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..ble_uuids import compact_uuid
from ..codecs import CodecError, encode_payload, format_hex, hexdump
from ..controller import AppController
from ..i18n import tr
from ..models import DeviceInfo, GattCharacteristicInfo, GattServiceInfo
from ..security import MAX_GATT_BYTES, MAX_OUTPUT_BLOCKS
from .surfaces import SectionTabs
from .widgets import PlainLabel as QLabel
from .widgets import make_button, make_pill


def _service_count(n: int) -> str:
    return tr("%d 服务", "%d service" if n == 1 else "%d services") % n


class GattBrowser(QScrollArea):
    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.device: Optional[DeviceInfo] = None
        self._services: List[GattServiceInfo] = []
        self._services_key = None
        self._selected_char: Optional[GattCharacteristicInfo] = None
        self._subscribed: Set[Tuple[str, str]] = set()

        # Keep the editor accessible when the window is too short for the full tree.
        self.setFrameShape(QFrame.NoFrame)
        self.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setWidget(body)

        header = QHBoxLayout()
        title = QLabel(tr("GATT 服务浏览器", "GATT browser"))
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        self.count_pill = make_pill(_service_count(0), "blue")
        header.addWidget(self.count_pill)
        self.device_label = QLabel(tr("未选择设备", "No device selected"))
        self.device_label.setObjectName("Faint")
        self.device_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.device_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header.addWidget(self.device_label, 1)
        layout.addLayout(header)

        self.banner = QLabel("")
        self.banner.setObjectName("Faint")
        self.banner.setWordWrap(True)
        self.banner.setVisible(False)
        layout.addWidget(self.banner)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels([tr("服务", "Service"), tr("特征值", "Characteristic"), "UUID", tr("属性", "Properties")])
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setUniformRowHeights(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 170)
        self.tree.setColumnWidth(1, 195)
        self.tree.setColumnWidth(2, 72)
        self.tree.setColumnWidth(3, 130)
        self.tree.itemSelectionChanged.connect(self._selection_changed)
        self.tree.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.tree.setMinimumHeight(124)
        layout.addWidget(self.tree, 2)

        detail = QHBoxLayout()
        self.char_label = QLabel(tr("选择一个特征值以读取、写入或订阅通知", "Choose a characteristic to read, write or subscribe."))
        self.char_label.setObjectName("Muted")
        self.char_label.setWordWrap(True)
        detail.addWidget(self.char_label, 1)
        self.uuid_label = QLabel("")
        self.uuid_label.setObjectName("Faint")
        self.uuid_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        detail.addWidget(self.uuid_label)
        layout.addLayout(detail)

        editor = QHBoxLayout()
        self.mode = SectionTabs(compact=True)
        self.mode.setAccessibleName(tr("写入格式", "Write format"))
        self.mode.addTab("HEX")
        self.mode.addTab(tr("文本", "Text"))
        editor.addWidget(self.mode)
        self.input = QLineEdit()
        self.input.setMaxLength(MAX_GATT_BYTES * 3)
        self.input.setPlaceholderText(tr("写入 HEX 或文本…", "Hex or text…"))
        editor.addWidget(self.input, 1)
        self.with_response = QCheckBox(tr("带响应", "With response"))
        self.with_response.setChecked(True)
        editor.addWidget(self.with_response)
        self.read_btn = make_button(tr("读取", "Read"), "ghost")
        self.read_btn.clicked.connect(self._read)
        self.write_btn = make_button(tr("写入", "Write"), "primary")
        self.write_btn.clicked.connect(self._write)
        self.notify_btn = make_button(tr("订阅", "Subscribe"), "ghost")
        self.notify_btn.clicked.connect(self._notify)
        for button in (self.read_btn, self.write_btn, self.notify_btn):
            button.setEnabled(False)
            editor.addWidget(button)
        layout.addLayout(editor)

        self.output = QTextBrowser()
        self.output.document().setMaximumBlockCount(MAX_OUTPUT_BLOCKS)
        self.output.setOpenExternalLinks(False)
        self.output.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.output.setMinimumHeight(72)
        self.output.setMaximumHeight(112)
        self.output.setFont(QFont("SF Mono, Menlo, Consolas, monospace", 11))
        self.output.setPlaceholderText(tr("读取 / 通知的数据会显示在这里，支持 HEX 与文本视图。", "Readings and notifications appear here in hex and text."))
        layout.addWidget(self.output, 1)

        bottom = QHBoxLayout()
        self.status = QLabel(tr(
            "提示：写入未知特征值前请确认设备协议，错误指令可能改变设备配置。",
            "Check the protocol before writing. An incorrect command can change device settings.",
        ))
        self.status.setObjectName("Faint")
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        clear_btn = make_button(tr("清空输出", "Clear output"), "ghost")
        clear_btn.clicked.connect(self.output.clear)
        bottom.addWidget(clear_btn)
        layout.addLayout(bottom)

        controller.gatt_value.connect(self._on_value)

    # ------------------------------------------------------------------
    def set_device(self, device: Optional[DeviceInfo], services: List[GattServiceInfo]) -> None:
        address_changed = self.device is None or (device and device.address != self.device.address)
        self.device = device
        self._services = list(services or [])
        if address_changed:
            self.output.clear()
            self._subscribed.clear()
        if device is None:
            self.device_label.setText(tr("未选择设备", "No device selected"))
            self.device_label.setToolTip("")
            self.count_pill.setText(_service_count(0))
            self._services_key = None
            self._populate([])
            return
        self.device_label.setText(device.display_name)
        self.device_label.setToolTip(device.display_name)
        self.count_pill.setText(_service_count(len(self._services)))
        if not device.is_ble:
            self.banner.setText(tr(
                "该设备使用经典蓝牙传输。经典蓝牙没有 GATT；请使用系统音量/媒体控制或厂商 RFCOMM 协议。",
                "GATT is unavailable on this Classic Bluetooth connection. "
                "Use system audio controls or the vendor’s RFCOMM protocol.",
            ))
            self.banner.setVisible(True)
        else:
            self.banner.setVisible(False)
        fingerprint = (
            device.address,
            tuple(
                (s.uuid, tuple((c.uuid, tuple(c.properties)) for c in s.characteristics))
                for s in self._services
            ),
        )
        if fingerprint == self._services_key and self.tree.topLevelItemCount():
            return
        self._services_key = fingerprint
        self._populate(self._services)
        if device.connected and not self._services:
            self.status.setText(tr("设备已连接但尚未发现服务，请稍候或重新连接。", "Connected. Waiting for services. Try reconnecting if none appear."))

    def _populate(self, services: List[GattServiceInfo]) -> None:
        self.tree.clear()
        self._selected_char = None
        self._set_actions(None)
        if not services:
            item = QTreeWidgetItem([tr("连接 BLE 设备后可浏览 GATT 服务", "Connect a BLE device to browse services"), "", "", ""])
            item.setDisabled(True)
            self.tree.addTopLevelItem(item)
            item.setFirstColumnSpanned(True)
            return
        for service in services:
            count = len(service.characteristics)
            parent = QTreeWidgetItem(
                [
                    service.description or tr("未知服务", "Unknown service"),
                    "",
                    compact_uuid(service.uuid),
                    tr("%d 个特征值", "%d characteristic" if count == 1 else "%d characteristics") % count,
                ]
            )
            parent.setData(0, Qt.UserRole, {"kind": "service", "uuid": service.uuid})
            parent.setToolTip(0, service.uuid)
            parent.setToolTip(2, service.uuid)
            font = parent.font(0)
            font.setBold(True)
            parent.setFont(0, font)
            self.tree.addTopLevelItem(parent)
            for char in service.characteristics:
                child = QTreeWidgetItem(
                    [
                        "",
                        char.description or tr("特征值", "Characteristic"),
                        compact_uuid(char.uuid),
                        ", ".join(char.properties) or "—",
                    ]
                )
                child.setData(0, Qt.UserRole, {"kind": "characteristic", "char": char})
                child.setToolTip(1, char.uuid)
                child.setToolTip(2, char.uuid)
                parent.addChild(child)
            parent.setExpanded(True)

    def _selection_changed(self) -> None:
        items = self.tree.selectedItems()
        if not items:
            self._set_actions(None)
            return
        data = items[0].data(0, Qt.UserRole) or {}
        if data.get("kind") != "characteristic":
            self._selected_char = None
            self._set_actions(None)
            self.char_label.setText(tr("服务节点：展开后选择特征值", "Expand the service and choose a characteristic"))
            self.uuid_label.setText(data.get("uuid", ""))
            return
        char: GattCharacteristicInfo = data["char"]
        self._selected_char = char
        name = char.description or tr("特征值", "Characteristic")
        self.char_label.setText("%s · %s" % (name, ", ".join(char.properties) or tr("无属性", "No properties")))
        self.uuid_label.setText(char.uuid)
        self._set_actions(char)

    def _set_actions(self, char: Optional[GattCharacteristicInfo]) -> None:
        self.read_btn.setEnabled(bool(char and char.can_read))
        self.write_btn.setEnabled(bool(char and char.can_write))
        self.notify_btn.setEnabled(bool(char and char.can_notify))
        if char and self.device:
            key = (self.device.address, char.uuid)
            self.notify_btn.setText(tr("取消订阅", "Unsubscribe") if key in self._subscribed else tr("订阅", "Subscribe"))

    def _read(self) -> None:
        if not (self.device and self._selected_char):
            return
        self.controller.read_characteristic(self.device.address, self._selected_char.uuid)

    def _write(self) -> None:
        if not (self.device and self._selected_char):
            return
        try:
            data = encode_payload(self.input.text(), "hex" if self.mode.currentIndex() == 0 else "text")
        except CodecError as exc:
            QMessageBox.warning(self, tr("数据格式错误", "Invalid data format"), str(exc))
            return
        if not data:
            QMessageBox.information(self, tr("没有数据", "No data"), tr("请输入要写入的内容。", "Enter the data to write."))
            return
        self.controller.write_characteristic(
            self.device.address,
            self._selected_char.uuid,
            data,
            self.with_response.isChecked(),
        )

    def _notify(self) -> None:
        if not (self.device and self._selected_char):
            return
        key = (self.device.address, self._selected_char.uuid)
        if key in self._subscribed:
            self._subscribed.discard(key)
        else:
            self._subscribed.add(key)
        self._set_actions(self._selected_char)
        self.controller.toggle_notify(self.device.address, self._selected_char.uuid)

    def _on_value(self, address: str, uuid: str, data: object, source: str) -> None:
        if not self.device or address != self.device.address:
            return
        payload = bytes(data) if not isinstance(data, bytes) else data
        if len(payload) > MAX_GATT_BYTES:
            return
        stamp = time.strftime("%H:%M:%S")
        if source == "notify":
            text = tr("%s  通知  %s\n%s", "%s  Notification  %s\n%s") % (stamp, compact_uuid(uuid), hexdump(payload))
        elif source == "write":
            text = tr("%s  写入  %s\n%s", "%s  Write  %s\n%s") % (stamp, compact_uuid(uuid), hexdump(payload))
        else:
            size = len(payload)
            unit = tr("字节", "byte" if size == 1 else "bytes")
            text = "%s  %s  %s  (%d %s)\n%s" % (
                stamp, tr("读取", "Read"), compact_uuid(uuid), size, unit, hexdump(payload)
            )
        try:
            as_text = payload.decode("utf-8")
            if as_text.isprintable() and as_text.strip():
                text += tr("\n文本: %s", "\nText · %s") % as_text
        except UnicodeDecodeError:
            pass
        self.output.moveCursor(QTextCursor.End)
        self.output.insertPlainText(text + "\n")
        self.status.setText(tr("最近数据：%s · %s", "Latest %s · %s") % (source, format_hex(payload)))
