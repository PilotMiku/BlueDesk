"""Launch and restore behavior with isolated settings and simulated platform events."""
from __future__ import annotations

import json
from threading import Event
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest

from bluedesk import controller as controller_module
from bluedesk.app import parse_args
from bluedesk.controller import AppController
from bluedesk.demo import demo_devices
from bluedesk.models import DeviceInfo
from bluedesk.platform.base import PlatformAdapter
from bluedesk.settings import SettingsStore


@pytest.mark.parametrize(("argv", "demo"), [
    ([], False),
    (["--no-scan"], False),
    (["--demo"], True),
    (["--screenshot", "preview.png"], True),
    (["--real", "--screenshot", "preview.png"], False),
])
def test_demo_requires_an_explicit_request_or_offline_capture(argv, demo):
    assert parse_args(argv).demo is demo


def test_legacy_demo_settings_and_devices_are_not_restored(tmp_path):
    path = tmp_path / "settings.json"
    records = [
        {"address": " DEMO:unknown "},
        {"address": "OLD-DEVICE", "metadata": {"demo": True}},
        {"address": "OLD-SOURCE", "source": "demo"},
        {"address": "OLD-PLATFORM", "platform": "Demo"},
    ]
    real = {"address": "AA:BB", "name": "WH-1000XM5"}
    path.write_text(json.dumps({
        "demo_mode": True, "default_device": "DEMO:unknown", "last_selected": "old-device",
        "recent_devices": records * 3 + [real],
    }), encoding="utf-8")
    store = SettingsStore(path)
    assert not store.settings.default_device
    assert not store.settings.last_selected
    assert [device.address for device in store.recent_devices()] == ["AA:BB"]
    store.remember_device(demo_devices()[0])
    store.set_default("demo:wh1000xm5")
    store.save()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert "demo_mode" not in saved
    assert not saved["default_device"]
    assert [item["address"] for item in saved["recent_devices"]] == ["AA:BB"]


def test_live_view_waits_for_the_current_snapshot(tmp_path, monkeypatch):
    monkeypatch.setenv("BLUEDESK_DATA_DIR", str(tmp_path))
    store = SettingsStore()
    store.remember_device(DeviceInfo(address="AA:BB", name="Old name", paired=True))
    store.set_default("AA:BB")
    store.settings.last_selected = "AA:BB"
    store.save()
    ready = Event()

    def empty_snapshot():
        ready.wait(5)
        return []

    platform = PlatformAdapter()
    platform.paired_devices = empty_snapshot
    controller = AppController(settings_store=store, platform=platform, auto_scan=False)
    changes = []
    controller.devices_changed.connect(lambda: changes.append(controller.paired_loading))
    try:
        assert controller.paired_loading
        assert not controller.demo_mode
        controller.select_default_if_available()
        assert controller.devices() == [] and controller.selected is None
        ready.set()
        for _ in range(100):
            if changes:
                break
            QTest.qWait(10)
        assert changes == [False]
        assert controller.devices() == [] and controller.selected is None
        controller._on_device_found(demo_devices()[0])
        controller._on_paired_loaded(demo_devices(), "")
        assert not controller.devices()
        controller._on_paired_loaded([
            DeviceInfo(address="CC:DD", name="Another device", paired=True),
            DeviceInfo(address="AA:BB", name="WH-1000XM5", paired=True),
        ], "")
        assert controller.selected.address == "AA:BB"
        assert controller.selected.name == "WH-1000XM5"
        assert len(controller.devices()) == 2
        controller.load_demo_devices()
        controller.use_real_devices(scan=False)
        assert controller.devices() == [] and controller.selected is None
        assert controller.settings.default_device == "AA:BB"
        assert controller.settings.last_selected == "AA:BB"
    finally:
        ready.set()
        controller.shutdown()


@pytest.mark.parametrize(("auto_scan", "argv", "expected"), [
    (True, [], True),
    (False, [], False),
    (True, ["--no-scan"], False),
    (True, ["--demo"], False),
])
def test_startup_scan_respects_settings_and_launch_flags(tmp_path, monkeypatch, auto_scan, argv, expected):
    monkeypatch.setenv("BLUEDESK_DATA_DIR", str(tmp_path))
    store = SettingsStore()
    store.settings.auto_scan = auto_scan
    store.save()
    scheduled = []

    class Timer(QTimer):
        @staticmethod
        def singleShot(_delay, callback):
            scheduled.append(callback)

    monkeypatch.setattr(controller_module, "QTimer", Timer)
    load_paired = Mock()
    monkeypatch.setattr(AppController, "load_paired_async", load_paired)
    args = parse_args(argv)
    controller = AppController(platform=PlatformAdapter(), demo_mode=args.demo, auto_scan=args.auto_scan)
    try:
        assert (controller._start_initial_scan in scheduled) is expected
        assert load_paired.called is not args.demo
    finally:
        controller.shutdown()
    assert SettingsStore().settings.auto_scan is auto_scan
