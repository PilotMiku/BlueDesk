"""Communication / application log panel."""
from __future__ import annotations

import html
import time
from pathlib import Path
from typing import List

from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from .surfaces import ChoiceBox
from .theme import color
from .widgets import PlainLabel as QLabel
from ..controller import AppController
from ..models import LogEntry
from .widgets import make_button, make_pill

CATEGORIES = (
    ("", "全部", "All"),
    ("connect", "连接", "Connection"),
    ("gatt", "GATT", "GATT"),
    ("scan", "扫描", "Scan"),
    ("audio", "音频", "Audio"),
    ("data", "数据", "Data"),
    ("platform", "平台", "Platform"),
    ("device", "设备", "Device"),
    ("demo", "演示", "Demo"),
    ("log", "日志", "Logs"),
)

LEVEL_COLORS = {
    "DEBUG": "faint",
    "INFO": "accent",
    "DATA": "cyan",
    "WARN": "amber",
    "ERROR": "red",
}


def _entry_count(count: int) -> str:
    return tr("%d 条", "%d entry" if count == 1 else "%d entries") % count


class LogPanel(QWidget):
    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._entries: List[LogEntry] = list(controller.log_store.entries)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)

        header = QHBoxLayout()
        title = QLabel(tr("通信与运行日志", "Activity log"))
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        self.count_pill = make_pill(_entry_count(len(self._entries)), "blue")
        header.addWidget(self.count_pill)
        header.addStretch(1)
        self.filter = ChoiceBox(tr("日志分类", "Log category"))
        self.filter.setMinimumWidth(136)
        for code, chinese, english in CATEGORIES:
            self.filter.addItem(tr(chinese, english), code)
        self.filter.currentIndexChanged.connect(self._rebuild)
        header.addWidget(self.filter)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("过滤日志…", "Filter logs…"))
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(190)
        self.search.textChanged.connect(self._rebuild)
        header.addWidget(self.search)
        layout.addLayout(header)

        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(False)
        self.view.setFont(QFont("SF Mono, Menlo, Consolas, monospace", 11))
        self.view.document().setMaximumBlockCount(2500)
        layout.addWidget(self.view, 1)

        self.hint = QLabel(tr(
            "通信详情仅保留在本次会话。磁盘日志和默认导出会隐藏设备身份及通信内容。",
            "Details stay in this session. Saved logs and standard exports hide device IDs and message contents.",
        ))
        self.hint.setObjectName("Faint")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        footer = QHBoxLayout()
        self.include_sensitive = QCheckBox(tr("包含设备身份和通信内容", "Include device IDs and message contents"))
        self.include_sensitive.setToolTip(tr(
            "仅在确实需要完整调试数据时勾选；请勿将完整日志公开分享。",
            "Only include sensitive data when needed for debugging. Keep full logs private.",
        ))
        footer.addWidget(self.include_sensitive)
        footer.addStretch(1)
        export = make_button(tr("导出日志", "Export logs"), "ghost")
        export.clicked.connect(self._export)
        clear = make_button(tr("清空", "Clear"), "ghost")
        clear.clicked.connect(self._clear)
        footer.addWidget(export)
        footer.addWidget(clear)
        layout.addLayout(footer)

        self._rebuild()

    def add_entry(self, entry: LogEntry) -> None:
        self._entries.append(entry)
        if len(self._entries) > 3000:
            self._entries = self._entries[-3000:]
        if self._accepts(entry):
            self._append(entry)
        self.count_pill.setText(_entry_count(len(self._entries)))

    def _accepts(self, entry: LogEntry) -> bool:
        category = self.filter.currentData() or ""
        if category and entry.category != category:
            return False
        needle = self.search.text().strip().lower()
        if needle:
            haystack = " ".join(
                [entry.message, entry.address, entry.category, entry.level, entry.data]
            ).lower()
            if needle not in haystack:
                return False
        return True

    def _append(self, entry: LogEntry) -> None:
        bar = self.view.verticalScrollBar()
        at_bottom = bar.value() >= bar.maximum() - 6
        stamp = time.strftime("%H:%M:%S", time.localtime(entry.timestamp))
        level_color = color(LEVEL_COLORS.get(entry.level, "muted"))
        category = html.escape(entry.category)
        message = html.escape(entry.message).replace("\n", "<br>")
        address = html.escape(entry.address[:22]) if entry.address else ""
        row = (
            '<div style="margin:3px 0; font-family: SF Mono, Menlo, Consolas, monospace; font-size:12px;">'
            '<span style="color:%s;">%s</span>&nbsp;&nbsp;'
            '<span style="color:%s; font-weight:600;">%s</span>&nbsp;&nbsp;'
            '<span style="color:%s;">[%s]</span> '
            '%s<span style="color:%s;">%s</span></div>'
            % (
                color("faint"),
                stamp,
                level_color,
                html.escape(entry.level),
                color("faint"),
                category,
                ('<span style="color:%s;">%s</span> ' % (color("muted"), address)) if address else "",
                color("text"),
                message,
            )
        )
        self.view.append(row)
        if at_bottom:
            self.view.moveCursor(QTextCursor.End)

    def _rebuild(self) -> None:
        self.view.clear()
        for entry in self._entries:
            if self._accepts(entry):
                self._append(entry)
        self.view.moveCursor(QTextCursor.End)

    def _export(self) -> None:
        default = str(Path.home() / "Desktop" / time.strftime("bluedesk-logs-%Y%m%d-%H%M.csv"))
        path, _selected = QFileDialog.getSaveFileName(
            self,
            tr("导出日志", "Export logs"),
            default,
            tr("CSV 文件 (*.csv);;JSON 文件 (*.json);;文本文件 (*.txt)", "CSV files (*.csv);;JSON files (*.json);;Text files (*.txt)"),
        )
        if path:
            try:
                self.controller.export_logs(path, include_sensitive=self.include_sensitive.isChecked())
            except OSError as exc:
                QMessageBox.warning(self, tr("导出失败", "Export failed"), str(exc))

    def _clear(self) -> None:
        self.controller.clear_logs()
        self._entries.clear()
        self.view.clear()
        self.count_pill.setText(_entry_count(0))
