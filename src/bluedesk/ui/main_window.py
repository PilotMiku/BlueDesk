"""Main application window."""
from __future__ import annotations

import base64
from typing import Optional

from PySide6.QtCore import QLocale, QTimer, Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from .widgets import PlainLabel as QLabel
from ..controller import AppController
from ..models import DeviceInfo
from ..i18n import tr, set_language
from .surfaces import Desktop, SectionTabs
from .overview import Overview
from .glass_desktop import GlassDesktop
from .mac_window import accessibility, configure_window, observe_accessibility
from .. import __version__
from .device_detail import DeviceDetail
from .device_list import Sidebar
from .icons import make_app_icon
from .theme import color, apply_theme
from .widgets import EmptyState, StatusDot, make_button, make_pill


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController, parent=None, *, language=None, appearance=None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._shutdown_done = False
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._reset_status)

        self.language = language or controller.settings.language
        self.appearance = appearance or controller.settings.appearance
        self.setWindowIcon(QIcon(make_app_icon(256)))
        self.resize(1280, 850)
        self.setMinimumSize(980, 680)
        self.full_content = configure_window(self)
        self._configure_theme()
        observe_accessibility(self, self._apply_preferences)
        self._wire()
        self._build_content()
        QApplication.instance().styleHints().colorSchemeChanged.connect(self._scheme_changed)
        QTimer.singleShot(2300, self.controller.select_default_if_available)
        QTimer.singleShot(2600, self._demo_tick)
        self._demo_timer = QTimer(self)
        self._demo_timer.setInterval(4500)
        self._demo_timer.timeout.connect(self._demo_tick)
        if self.controller.demo_mode:
            self._demo_timer.start()

        geometry = self.controller.settings.window_geometry
        if geometry:
            try:
                self.restoreGeometry(base64.b64decode(geometry.encode("ascii")))
            except Exception:
                pass

    def _build_content(self):
        self.setWindowTitle(tr("BlueDesk · 蓝牙设备管理", "BlueDesk · Bluetooth devices"))
        root = Desktop()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.controls = self._build_controls()
        layout.addWidget(self.controls)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(16, 4, 16, 12)
        body_layout.setSpacing(8)
        self.sidebar = Sidebar()
        self.detail = DeviceDetail(self.controller)
        self.empty = EmptyState()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.empty)
        self.stack.addWidget(self.detail)
        splitter = QSplitter(Qt.Horizontal)
        self.splitter = splitter
        splitter.setHandleWidth(14)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self.sidebar)
        splitter.addWidget(self.stack)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([366, 872])
        body_layout.addWidget(splitter, 1)
        self.pages = QStackedWidget()
        self.overview = Overview(self.controller)
        self.pages.addWidget(self.overview)
        self.pages.addWidget(body)
        self.navigation.currentChanged.connect(self._switch_page)
        self.overview.filter_requested.connect(self._browse)
        self.overview.device_requested.connect(self._open_device)
        layout.addWidget(self.pages, 1)

        self._build_statusbar()
        self.glass = GlassDesktop(self, layout)
        self._wire_content()
        self._refresh_devices()
        selected = self.controller.selected
        if selected:
            self._on_selection(selected)
        else:
            self.stack.setCurrentWidget(self.empty)
        self._update_scan_ui(self.controller.scan_service.active, "")
        self._update_mode(self.controller.demo_mode)

    def _switch_page(self, index):
        self.pages.setCurrentIndex(index)
        if index == 0:
            self.overview.refresh(self.controller.devices())
            self.glass.sync()
        else:
            self._refresh_devices()

    def _browse(self, mode):
        self.sidebar.apply_filter(mode)
        self.navigation.setCurrentIndex(1)
        devices = self.controller.filtered_devices(mode=mode)
        if devices and self.controller.selected not in devices:
            self.controller.select(devices[0].address)
        self._refresh_devices()

    def _open_device(self, address):
        if self.controller.device(address):
            self.sidebar.apply_filter("all")
            self.controller.select(address)
            self.navigation.setCurrentIndex(1)
            self._refresh_devices()

    def _focus_search(self):
        self.navigation.setCurrentIndex(1)
        self.sidebar.search.setFocus()
        self.sidebar.search.selectAll()

    def _scheme_changed(self, *_args):
        if self.appearance == "system":
            self._apply_preferences()

    def _preferences(self, key, value):
        setattr(self.controller.settings, key, value)
        self.controller.settings_store.save()
        if key in ("language", "appearance"):
            setattr(self, key, value)
        self._apply_preferences()

    def _configure_theme(self):
        self.display_options = accessibility()
        apply_theme(QApplication.instance(), self.appearance,
                    self.controller.settings.reduce_motion or self.display_options["reduceMotion"],
                    opaque=self.display_options["reduceTransparency"],
                    contrast=self.display_options["increaseContrast"])

    def _apply_preferences(self):
        # Recreate the localized views around the same running controller. No
        # disconnect, re-scan or hardware command is part of a language switch.
        sidebar, detail = self.sidebar, self.detail
        page = self.navigation.currentIndex()
        error = self.overview.error
        sizes = self.splitter.sizes()
        old = self.takeCentralWidget()
        old.hide()
        self._status_timer.stop()
        set_language(self.language, QLocale.system().uiLanguages())
        self._configure_theme()
        self._build_content()
        self.overview.error = error
        self.navigation.setCurrentIndex(page)
        self.splitter.setSizes(sizes)
        self.sidebar.search.setText(sidebar.search.text())
        self.sidebar.type_combo.setCurrentIndex(sidebar.type_combo.currentIndex())
        self.sidebar.chip_group.button(sidebar.chip_group.checkedId()).setChecked(True)
        self._refresh_timer.stop()
        self._refresh_devices()
        self.detail.log.search.setText(detail.log.search.text())
        self.detail.log.filter.setCurrentIndex(detail.log.filter.currentIndex())
        self.detail.log.include_sensitive.setChecked(detail.log.include_sensitive.isChecked())
        self.detail.tabs.setCurrentIndex(detail.tabs.currentIndex())
        new, previous = self.detail.gatt, detail.gatt
        if new.device and previous.device and new.device.key == previous.device.key:
            new.mode.setCurrentIndex(previous.mode.currentIndex())
            new.input.setText(previous.input.text())
            new.with_response.setChecked(previous.with_response.isChecked())
            new.output.setPlainText(previous.output.toPlainText())
            new._subscribed = previous._subscribed.copy()
            current = previous.tree.currentIndex()
            if current.isValid():
                parent = current.parent()
                model = new.tree.model()
                idx = model.index(current.row(), 0, model.index(parent.row(), 0)) if parent.isValid() else model.index(current.row(), 0)
                new.tree.setCurrentIndex(idx)
        old.deleteLater()

    def _options_menu(self):
        if self.glass.active:
            self.glass.host.open_preferences()
            return
        menu = QMenu(self)
        menu.setAttribute(Qt.WA_TranslucentBackground)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        settings = self.controller.settings
        for title, key, choices in (
            (tr("语言", "Language"), "language", (("system", tr("跟随系统", "System default")),
                ("zh", "简体中文"), ("en", "English"))),
            (tr("外观", "Appearance"), "appearance", (("system", tr("跟随系统", "System default")),
                ("light", tr("浅色", "Light")), ("dark", tr("深色", "Dark")))),
        ):
            group = menu.addMenu(title)
            group.setAttribute(Qt.WA_TranslucentBackground)
            for value, label in choices:
                action = group.addAction(label)
                action.setCheckable(True)
                action.setChecked(getattr(self, key) == value)
                action.triggered.connect(lambda _, k=key, v=value: self._preferences(k, v))
        motion = menu.addAction(tr("减少动态效果", "Reduce motion"))
        motion.setCheckable(True)
        motion.setChecked(settings.reduce_motion)
        motion.triggered.connect(lambda checked: self._preferences("reduce_motion", checked))
        automatic = menu.addAction(tr("启动时自动扫描", "Scan on launch"))
        automatic.setCheckable(True)
        automatic.setChecked(settings.auto_scan)
        automatic.triggered.connect(self._save_auto_scan)
        if not self.controller.demo_mode:
            menu.addSeparator()
            menu.addAction(tr("查看演示设备", "Preview demo devices"), self._load_demo)
        anchor = self.settings_btn.mapToGlobal(self.settings_btn.rect().bottomLeft())
        menu.popup(anchor)

    # ------------------------------------------------------------------
    def _save_auto_scan(self, enabled):
        self.controller.settings.auto_scan = enabled
        self.controller.settings_store.save()

    def _build_controls(self) -> QWidget:
        top = QFrame()
        top.setObjectName("TopBar")
        top.setFixedHeight(66)
        layout = QHBoxLayout(top)
        layout.setContentsMargins(92 if self.full_content else 18, 8, 18, 8)
        layout.setSpacing(8)
        app_title = QLabel("BlueDesk")
        app_title.setObjectName("AppTitle")
        layout.addWidget(app_title)
        self.demo_pill = make_pill(tr("演示模式", "Demo"), "amber")
        self.demo_pill.setVisible(False)
        layout.addWidget(self.demo_pill, 0, Qt.AlignVCenter)
        app_title.setToolTip(self.controller.platform_summary() + "\n" + self.controller.platform.permission_hint())
        layout.addStretch(1)

        self.navigation = SectionTabs()
        self.navigation.addTab(tr("概览", "Overview"))
        self.navigation.addTab(tr("设备", "Devices"))
        self.navigation.setAccessibleName(tr("主导航", "Main navigation"))
        layout.addWidget(self.navigation, 0, Qt.AlignVCenter)
        layout.addStretch(1)
        self.scan_dot = StatusDot()
        layout.addWidget(self.scan_dot)
        self.scan_status = QLabel(tr("准备就绪", "Ready"))
        self.scan_status.setObjectName("Faint")
        self.scan_status.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.scan_status.setMaximumWidth(220)
        self.scan_status.setMinimumWidth(64)
        layout.addWidget(self.scan_status)

        self.scan_btn = make_button(tr("扫描设备", "Scan"), "primary")
        self.scan_btn.setMinimumWidth(96)
        self.scan_btn.clicked.connect(self.controller.toggle_scan)
        layout.addWidget(self.scan_btn)
        self.demo_btn = make_button(tr("使用真实设备", "Use real devices"), "primary")
        self.demo_btn.setToolTip(tr("退出演示并扫描真实设备", "Exit the demo and scan real devices"))
        self.demo_btn.clicked.connect(self._toggle_mode)
        layout.addWidget(self.demo_btn)
        bluetooth = make_button(tr("蓝牙设置", "Bluetooth settings"), "ghost")
        bluetooth.clicked.connect(self.controller.open_bluetooth_settings)
        layout.addWidget(bluetooth)
        self.settings_btn = make_button(tr("偏好设置", "Preferences"), "ghost")
        self.settings_btn.setProperty("variant", "ghost")
        self.settings_btn.clicked.connect(self._options_menu)
        layout.addWidget(self.settings_btn)
        return top

    def _build_statusbar(self) -> None:
        bar = QStatusBar()
        bar.setSizeGripEnabled(False)
        self.status_label = QLabel(tr("BlueDesk 已就绪", "BlueDesk is ready"))
        self.status_label.setObjectName("Faint")
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bar.addWidget(self.status_label, 1)
        self.count_label = QLabel("")
        self.count_label.setObjectName("Faint")
        bar.addPermanentWidget(self.count_label)
        version = QLabel("v%s · %s" % (__version__, self.controller.platform.system))
        version.setObjectName("Faint")
        bar.addPermanentWidget(version)
        self.setStatusBar(bar)

    # ------------------------------------------------------------------
    def _wire_content(self) -> None:
        self.sidebar.selection_changed.connect(self.controller.select)
        self.sidebar.connect_requested.connect(self._quick_connect)
        self.sidebar.filters_changed.connect(self._schedule_refresh)
        self.sidebar.scan_toggle_requested.connect(self.controller.toggle_scan)
        self.empty.scan_requested.connect(self.controller.toggle_scan)

    def _wire(self) -> None:
        self.controller.devices_changed.connect(self._schedule_refresh)
        self.controller.device_updated.connect(self._device_updated)
        self.controller.selection_changed.connect(self._on_selection)
        self.controller.scan_state_changed.connect(self._update_scan_ui)
        self.controller.telemetry_changed.connect(self._telemetry_changed)
        self.controller.services_changed.connect(self._services_changed)
        self.controller.log_entry.connect(self._log_entry)
        self.controller.status_message.connect(self._show_status)
        self.controller.operation_finished.connect(self._operation_finished)
        self.controller.mode_changed.connect(self._mode_changed)
        self.controller.scan_service.error.connect(self._show_scan_error)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(180)
        self._refresh_timer.timeout.connect(self._refresh_devices)

        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.controller.toggle_scan)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=self._options_menu)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        QShortcut(QKeySequence("Ctrl+1"), self, activated=lambda: self.navigation.setCurrentIndex(0))
        QShortcut(QKeySequence("Ctrl+2"), self, activated=lambda: self.navigation.setCurrentIndex(1))
        QShortcut(QKeySequence("Esc"), self, activated=self.controller.stop_scan)

    # ------------------------------------------------------------------
    def _log_entry(self, entry):
        self.detail.log.add_entry(entry)

    def _schedule_refresh(self) -> None:
        if not self._refresh_timer.isActive():
            self._refresh_timer.start()

    def _refresh_devices(self) -> None:
        devices = self.controller.filtered_devices(
            mode=self.sidebar.mode(),
            query=self.sidebar.query(),
            device_type=self.sidebar.device_type(),
        )
        selected = self.controller.selected
        self.sidebar.set_loading(self.controller.paired_loading)
        self.sidebar.set_devices(devices, selected.key if selected else "")
        all_devices = self.controller.devices()
        self.overview.refresh(all_devices)
        connected = sum(d.connected for d in all_devices)
        self.count_label.setText(tr("设备 %d · 已连接 %d", "Devices %d · Connected %d") % (len(all_devices), connected))
        if selected is not None and any(d.key == selected.key for d in devices):
            self.stack.setCurrentWidget(self.detail)
        else:
            self.stack.setCurrentWidget(self.empty)
        self.glass.sync()

    def _device_updated(self, device: DeviceInfo) -> None:
        selected = self.controller.selected
        if selected and device.address == selected.address:
            self.detail.refresh()
        self._schedule_refresh()

    def _on_selection(self, device: Optional[DeviceInfo]) -> None:
        if device is None:
            self.stack.setCurrentWidget(self.empty)
            self.glass.sync()
            return
        self.stack.setCurrentWidget(self.detail)
        self.detail.show_device(device)
        self.sidebar.set_selected(device.key)
        self.detail.tabs.setCurrentIndex(0)
        self.glass.sync()

    def _telemetry_changed(self, address: str, telemetry) -> None:
        self.detail.refresh_telemetry(address)
        self._schedule_refresh()

    def _services_changed(self, address: str, services) -> None:
        self.detail.refresh_services(address)

    def _update_scan_ui(self, active: bool, message: str) -> None:
        self.scan_dot.set_active(active)
        if active:
            self.overview.error = ""
        self._schedule_refresh()
        self.scan_status.setText(tr("扫描中…", "Scanning…") if active else tr("准备就绪", "Ready"))
        self.scan_status.setToolTip(message)
        self.scan_btn.setText(tr("停止扫描", "Stop scan") if active else tr("扫描设备", "Scan"))
        self.scan_btn.setProperty("variant", "danger" if active else "primary")
        self.scan_btn.style().unpolish(self.scan_btn)
        self.scan_btn.style().polish(self.scan_btn)
        self.empty.scan.setText(self.scan_btn.text())
        self.sidebar.set_scanning(active, message)
        if self.controller.demo_mode:
            self.scan_btn.setText(tr("退出演示并扫描", "Exit demo and scan"))
            self.sidebar.set_demo_visible(True)

    def _show_status(self, message: str) -> None:
        self.status_label.setText(message)
        self.status_label.setToolTip(message)
        self.status_label.setStyleSheet("color: %s;" % color("accent"))
        self._status_timer.start(6000)
        self.glass.sync()

    def _show_scan_error(self, message: str) -> None:
        self.overview.error = message
        self._schedule_refresh()
        self._status_timer.stop()
        self.status_label.setText(message)
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: %s;" % color("red"))
        self.status_label.setToolTip(message)

    def _reset_status(self) -> None:
        self.status_label.setText(tr("BlueDesk 已就绪", "BlueDesk is ready"))
        self.status_label.setToolTip("")
        self.status_label.setStyleSheet("")
        self.glass.sync()

    def _operation_finished(self, message: str, ok: bool) -> None:
        self._show_status(message)

    def _quick_connect(self, address: str) -> None:
        self.controller.select(address)
        self.controller.toggle_connection(address)

    def _load_demo(self) -> None:
        self.navigation.setCurrentIndex(0)
        self.controller.load_demo_devices(auto_connect=True)
        self._show_status(tr("演示数据已加载", "Demo devices loaded"))
        QTimer.singleShot(800, self._demo_tick)

    def _toggle_mode(self) -> None:
        if self.controller.demo_mode:
            self.controller.use_real_devices()
        else:
            self._load_demo()

    def _mode_changed(self, demo):
        self.overview.error = ""
        self.navigation.setCurrentIndex(0)
        self.sidebar.apply_filter("all")
        if demo:
            self._demo_timer.start()
        else:
            self._demo_timer.stop()
        self._update_mode(demo)
        self._refresh_devices()

    def _update_mode(self, demo: bool) -> None:
        self.demo_pill.setVisible(demo)
        self.demo_pill.setText(tr("演示模式", "Demo") if demo else tr("真实设备", "Live"))
        self.demo_btn.setVisible(demo)
        self.scan_btn.setVisible(not demo)
        self.scan_dot.setVisible(not demo)
        self.scan_status.setVisible(not demo)
        self.sidebar.set_demo_visible(demo)
        self.empty.scan.setVisible(not demo)
        if demo:
            self._show_status(tr("演示模式 · 设备与数据均为模拟值", "Demo mode · Simulated devices and data"))
        elif self.controller.scanning:
            self._update_scan_ui(True, "")
        else:
            self._reset_status()
        self._schedule_refresh()

    def _demo_tick(self) -> None:
        if not self.controller.demo_mode:
            return
        self.controller.simulate_rssi()
        if self.controller.selected:
            self.detail.refresh()

    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: N802
        self.prepare_shutdown()
        super().closeEvent(event)

    def prepare_shutdown(self) -> None:
        if self._shutdown_done:
            return
        self._shutdown_done = True
        try:
            geometry = bytes(self.saveGeometry().toBase64()).decode("ascii")
            self.controller.settings.window_geometry = geometry
            self.controller.settings_store.save()
        except Exception:
            pass
        self.controller.shutdown()
