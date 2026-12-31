"""Overview navigation uses synthetic OS snapshots, never a Bluetooth backend."""
from __future__ import annotations

from unittest.mock import Mock
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton

from bluedesk.controller import AppController
from bluedesk.i18n import set_language
from bluedesk.models import ConnectionState, DeviceInfo, DeviceType
from bluedesk.platform.base import PlatformAdapter
from bluedesk.settings import SettingsStore
from bluedesk.ui.main_window import MainWindow
from bluedesk.ui.theme import apply_theme


@pytest.fixture
def desktop(tmp_path, monkeypatch, qt_application):
    monkeypatch.setenv("BLUEDESK_DATA_DIR", str(tmp_path))
    set_language("en")
    apply_theme(qt_application, "light")
    controller = AppController(platform=PlatformAdapter(), auto_scan=False)
    controller.scan_service.start = Mock()
    controller.toggle_connection = Mock()
    window = MainWindow(controller, language="en", appearance="light")
    window.resize(980, 680)
    window.show()
    QTest.qWait(310)
    try:
        yield window
    finally:
        window.close()
        window.deleteLater()
        set_language("zh")
        apply_theme(qt_application)


def test_launch_has_no_sample_devices_or_demo_prompt(desktop):
    w = desktop
    assert not w.controller.demo_mode and not w.controller.devices()
    assert w.navigation.currentIndex() == 0
    assert w.overview.empty.isVisible() and w.overview.title.text() == "No devices found"
    assert all(tile.value.text() == "0" for tile in w.overview.tiles.values())
    for widget_type in (QLabel, QPushButton):
        assert not any("demo" in b.text().lower() for b in w.findChildren(widget_type) if b.isVisible())
    w._save_auto_scan(False)
    assert SettingsStore().settings.auto_scan is False
    w._show_scan_error("Bluetooth permission denied")
    w._refresh_devices()
    assert w.overview.title.text() == "Scan unavailable"
    assert "permission denied" in w.overview.description.text()
    w.controller.scan_service.start.assert_not_called()


def test_snapshot_filters_and_battery_navigation(desktop):
    w = desktop
    c = w.controller
    c._on_paired_loaded([
        DeviceInfo(address="A", name="Keyboard", device_type=DeviceType.KEYBOARD, paired=True,
                   state=ConnectionState.CONNECTED, connected=True, metadata={"battery": 85}),
        DeviceInfo(address="B", name="Watch", device_type=DeviceType.WEARABLE, paired=True,
                   metadata={"battery": 0}),
    ], "")
    c._on_device_found(DeviceInfo(address="C", name="Unknown", rssi=-65))
    QTest.qWait(310)
    assert w.navigation.currentIndex() == 0
    assert {k: t.value.text() for k, t in w.overview.tiles.items()} == {
        "all": "3", "paired": "2", "connected": "1", "nearby": "1"}
    assert [row.battery for row in w.overview.batteries.rows.items] == [0, 85]
    for mode, keys in (("paired", {"a", "b"}), ("nearby", {"c"}), ("connected", {"a"}), ("all", {"a","b","c"})):
        w.navigation.setCurrentIndex(0)
        QTest.mouseClick(w.overview.tiles[mode], Qt.LeftButton)
        assert w.navigation.currentIndex() == 1
        assert {card.device.key for card in w.sidebar._cards} == keys
    w.navigation.setCurrentIndex(0)
    QTest.qWait(50)
    view = w.overview.batteries.view
    QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=view.visualRect(view.model().index(0, 0)).center())
    assert w.navigation.currentIndex() == 1
    assert w.detail.device.address == "B"
    c.toggle_connection.assert_not_called()
    c.scan_service.start.assert_not_called()
