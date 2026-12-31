"""The desktop presentation receives only the data and actions it needs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import Qt, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from bluedesk.controller import AppController
from bluedesk.i18n import set_language
from bluedesk.models import DeviceType
from bluedesk.ui import glass_host, main_window
from bluedesk.ui.theme import apply_theme, color, reduced_motion


class TestSurface(QWidget):
    __test__ = False
    ready = Signal()
    action = Signal(str, str)
    failed = Signal(str)

    def __init__(self, html, parent):
        super().__init__(parent)
        assert "window.blueDeskUpdate" in html
        assert "Content-Security-Policy" in html
        self.snapshots = []
        self.focus_document = Mock()
        self.open_preferences = Mock()

    def update_state(self, payload):
        self.snapshots.append(payload)


@pytest.fixture
def desktop(qt_application, monkeypatch, tmp_path):
    monkeypatch.setenv("BLUEDESK_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(glass_host, "supported", lambda: True)
    monkeypatch.setattr(glass_host, "GlassHost", TestSurface)
    monkeypatch.setattr(main_window, "accessibility", lambda: {
        "increaseContrast": True, "reduceMotion": True, "reduceTransparency": True,
    })
    set_language("en")
    c = AppController(demo_mode=True, auto_scan=False)
    c.toggle_connection = Mock()
    c.scan_service.start = Mock()
    w = main_window.MainWindow(c, language="en", appearance="light")
    w.resize(980, 680)
    w.show()
    try:
        host = w.glass.host
        assert w.controls.isVisible() and w.overview.isVisible()
        host.ready.emit()
        host.action.emit("painted", "")
        qt_application.processEvents()
        yield w
        c.toggle_connection.assert_not_called()
        c.scan_service.start.assert_not_called()
    finally:
        w.close()
        w.deleteLater()
        set_language("zh")
        apply_theme(qt_application)


def test_glass_header_and_device_navigation(desktop, qt_application):
    w = desktop
    c, host = w.controller, w.glass.host
    assert not w.controls.isVisible() and not w.pages.isVisible()
    assert host.height() == w.height()
    data = host.snapshots[-1]
    assert data["increaseContrast"] and data["reduceTransparency"] and data["reduceMotion"]
    assert reduced_motion() and not c.settings.reduce_motion
    assert color("text") == "#000000" and color("panel") == "#ffffff"
    assert data["page"] == "overview" and data["demo"]
    assert data["types"]["keyboard"] == "Keyboard"
    assert data["counts"]["all"] == len(data["rows"]) == 8
    assert all(d.address not in json.dumps(data["rows"]) for d in c.devices())
    target = data["rows"][0]
    host.action.emit("filter", "unexpected")
    host.action.emit("device", "invalid")
    assert w.navigation.currentIndex() == 0
    host.action.emit("device", target["id"])
    qt_application.processEvents()
    assert w.navigation.currentIndex() == 1 and w.pages.isVisible()
    assert host.height() == w.pages.y() == 126
    assert not w.sidebar.strip.isVisible() and not w.detail.tabs.tabBar().isVisible()
    assert not w.detail.more_btn.isVisible()
    assert c.selected.display_name == target["name"]
    assert not host.snapshots[-1]["rows"]
    host.action.emit("page", "overview")
    host.action.emit("device", target["id"])
    assert w.navigation.currentIndex() == 0  # old row handles are invalid
    host.action.emit("filter", "connected")
    assert w.sidebar.mode() == "connected" and w.navigation.currentIndex() == 1
    host.failed.emit("process terminated")
    assert w.controls.isVisible() and w.pages.isVisible() and not w.glass.active
    assert not w.sidebar.strip.isHidden() and not w.detail.tabs.tabBar().isHidden()
    assert not w.detail.more_btn.isHidden()
    assert w.navigation.currentIndex() == 1


def test_choice_menus_keep_filters_and_log_data_native(desktop, qt_application):
    w = desktop
    host = w.glass.host
    host.action.emit("filter", "all")
    w.controller.select("demo:mxkeys")
    qt_application.processEvents()
    w.sidebar.search.setText("demo:mxkeys")
    box = w.sidebar.type_combo
    before = w.pages.geometry()
    box.showPopup()
    assert host.height() == w.centralWidget().height() and w.pages.geometry() == before
    data = host.snapshots[-1]
    assert data["choice"]["deviceTypes"] and "demo:mxkeys" not in json.dumps(data)
    host.action.emit("choose", "-1")
    assert box.currentIndex() == 0
    option = next(item for item in data["choice"]["options"] if item["icon"] == "keyboard")
    host.action.emit("choose", option["value"])
    host.action.emit("closed", "choice")
    assert host.height() == w.pages.y() and host.snapshots[-1]["choice"] is None
    host.action.emit("status", "paired")
    assert w.sidebar.device_type() == DeviceType.KEYBOARD
    assert w.sidebar.query() == "demo:mxkeys" and w.sidebar.mode() == "paired"
    assert host.snapshots[-1]["counts"]["all"] == 1
    host.action.emit("section", "logs")
    assert w.detail.tabs.currentIndex() == 2 and host.snapshots[-1]["section"] == "logs"
    w.detail.log.search.setText("sample log query")
    w.detail.log.filter.showPopup()
    data = host.snapshots[-1]
    assert not data["choice"]["deviceTypes"] and "sample log query" not in json.dumps(data)
    host.action.emit("choose", "2")
    host.action.emit("closed", "choice")
    assert w.detail.log.filter.currentData() == "gatt"
    host.action.emit("section", "invalid")
    assert w.detail.tabs.currentIndex() == 2
    w.detail.tabs.setCurrentIndex(1)
    assert host.snapshots[-1]["section"] == "gatt"


def test_hiding_the_field_cancels_its_menu(desktop, qt_application):
    w = desktop
    host = w.glass.host
    host.action.emit("filter", "all")
    w.controller.select("demo:mxkeys")
    host.action.emit("section", "logs")
    qt_application.processEvents()
    box = w.detail.log.filter
    box.showPopup()
    assert host.snapshots[-1]["choice"] is not None
    w.detail.tabs.setCurrentIndex(0)
    qt_application.processEvents()
    assert host.snapshots[-1]["choice"] is None and host.height() == w.pages.y()
    host.action.emit("choose", "2")
    assert box.currentIndex() == 0


def test_choice_keyboard_after_webkit_fails(desktop, qt_application):
    w = desktop
    host = w.glass.host
    host.action.emit("filter", "all")
    qt_application.processEvents()
    box = w.sidebar.type_combo
    box.showPopup()
    host.failed.emit("process terminated")
    qt_application.processEvents()
    assert not w.glass.active and box.isVisible()
    box.showPopup()
    assert box.view().isVisible()
    QTest.keyClick(box.view(), Qt.Key_End)
    QTest.keyClick(box.view(), Qt.Key_Return)
    assert box.currentIndex() == box.count() - 1
    box.showPopup()
    QTest.keyClick(box.view(), Qt.Key_Home)
    QTest.keyClick(box.view(), Qt.Key_Escape)
    assert not box.view().isVisible() and box.currentIndex() == box.count() - 1


def test_menu_actions_require_current_context(desktop, qt_application):
    w = desktop
    host = w.glass.host
    w._options_menu()
    host.open_preferences.assert_called_once()
    original = w.controller.settings.auto_scan
    host.action.emit("automatic", str(not original).lower())
    assert w.controller.settings.auto_scan == original
    host.action.emit("popup", "settings")
    host.action.emit("language", "invalid")
    host.action.emit("automatic", str(not original).lower())
    assert host.snapshots[-1]["preferences"]["autoScan"] == (not original)
    host.action.emit("closed", "settings")
    host.action.emit("filter", "all")
    w.controller.select("demo:mxkeys")
    qt_application.processEvents()
    w.detail._copy_address = Mock()
    host.action.emit("popup", "device")
    host.action.emit("more", "copy")
    w.detail._copy_address.assert_called_once()
    w.controller.select("demo:miband8")
    host.action.emit("more", "copy")
    w.detail._copy_address.assert_called_once()
    host.action.emit("closed", "device")
    assert host.height() == 126


def test_offline_script_matches_policy():
    import base64
    import re

    html = (Path(glass_host.__file__).parent / "resources" / "overview.html").read_text(encoding="utf-8")
    scripts = re.findall("<script>(.*?)</script>", html, re.DOTALL)
    assert len(scripts) == 1
    digest = base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()
    assert "default-src 'none'" in html and f"script-src 'sha256-{digest}'" in html
    assert "<script src=" not in html
