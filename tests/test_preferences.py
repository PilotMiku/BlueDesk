"""Only use the simulated device set, including for language changes."""
from __future__ import annotations

import json

from PySide6.QtCore import QEvent, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from bluedesk.controller import AppController
from bluedesk.i18n import preferred_language, set_language, tr
from bluedesk.settings import SettingsStore
from bluedesk.ui.main_window import MainWindow
from bluedesk.ui.theme import apply_theme, dark, reduced_motion


def test_language_fallback():
    assert preferred_language(["fr-FR", "en-GB", "zh-Hans"]) == "en"
    assert preferred_language(["zh_CN", "en"]) == "zh"
    assert preferred_language([]) == "en"


def test_preferences_are_optional(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(dict(last_selected="example", language="invalid",
                                    appearance="unknown", reduce_motion="off")), encoding="utf-8")
    settings = SettingsStore(path).settings
    assert (settings.language, settings.appearance, settings.reduce_motion) == ("system", "system", False)
    assert settings.last_selected == "example"


def test_preferences_live_switch(tmp_path, monkeypatch, qt_application):
    monkeypatch.setenv("BLUEDESK_DATA_DIR", str(tmp_path))
    set_language("zh")
    apply_theme(qt_application, "light")
    controller = AppController(demo_mode=True, auto_scan=False)
    window = MainWindow(controller, language="zh", appearance="light")
    window.resize(1040, 720)
    window.show()
    try:
        QTest.qWait(1100)
        assert window.navigation.currentIndex() == 0
        window.navigation.setCurrentIndex(1)
        selected = controller.selected
        assert selected and len(controller.devices()) == 8
        window.sidebar.search.setText(selected.display_name[:3])
        window.sidebar.chip_group.button(1).click()
        window.detail.tabs.setCurrentIndex(1)
        window.detail.gatt.input.setText("draft")
        window.detail.log.search.setText("demo")
        window._preferences("language", "en")
        QTest.qWait(100)
        assert window.settings_btn.text() == "Preferences"
        assert window.detail.tabs.tabText(0) == "Controls"
        assert window.detail.gatt.read_btn.text() == "Read"
        assert tr("简体中文", "English") == "English"
        window._preferences("appearance", "dark")
        window._preferences("reduce_motion", True)
        QTest.qWait(100)
        assert dark() and reduced_motion()
        assert controller.demo_mode and controller.selected.key == selected.key
        assert window.sidebar.mode() == "paired"
        assert window.sidebar.search.text() == selected.display_name[:3]
        assert window.sidebar.query() == selected.display_name[:3].strip()
        assert window.detail.tabs.currentIndex() == 1
        assert window.detail.gatt.input.text() == "draft"
        assert window.detail.log.search.text() == "demo"
        saved = SettingsStore().settings
        assert (saved.language, saved.appearance, saved.reduce_motion) == ("en", "dark", True)
        window.detail.tabs.setCurrentIndex(2)
        assert not window.detail.tabs.tabBar().selection.motion.state().value
        window._preferences("language", "zh")
        assert window.settings_btn.text() == "偏好设置"
        assert window.detail.tabs.currentIndex() == 2
        QTest.qWait(100)  # Let Qt lay out the new central widget before hit testing.
        tile = window.detail.rssi_tile
        QTest.mouseMove(window, QPoint(10, 10))
        QTest.mouseMove(tile, QPoint(18, 20))
        QTest.qWait(40)
        assert tile._pointer is not None
        QTest.mouseMove(window, QPoint(10, 10))
        QApplication.processEvents()
        assert tile._pointer is None
    finally:
        window.close()
        window.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        set_language("zh")
        apply_theme(qt_application)
