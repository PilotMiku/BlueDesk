"""Exercise the native page lifecycle and data boundary without opening WebKit."""
from __future__ import annotations

import json
from unittest.mock import Mock

from bluedesk.ui import glass_host


def test_delivery_waits_for_ready_and_keeps_latest_visible_state(qt_application):
    host = glass_host.GlassHost("")
    page = host._view = Mock()
    send = page.evaluateJavaScript_completionHandler_
    actions = []
    host.action.connect(lambda *args: actions.append(args))
    try:
        host.show()
        host.update_state({"name": "outdated"})
        host._receive("scan", "")
        qt_application.processEvents()
        send.assert_not_called()
        assert not actions

        payload = {"name": '设备 "</script>"); alert(1); //\n\\\u2028'}
        host._receive("ready", "")
        host.update_state(payload)
        qt_application.processEvents()
        send.assert_called_once()
        argument = send.call_args.args[0].split("window.blueDeskUpdate(", 1)[1]
        data, end = json.JSONDecoder().raw_decode(argument)
        assert data == payload and argument[end:].startswith(");")
        host._receive("device", 3)
        host._receive("device", "3")
        assert actions == [("device", "3")]

        host.hide()
        host._receive("scan", "")
        host.update_state({"name": "second"})
        qt_application.processEvents()
        assert actions == [("device", "3")]
        send.assert_called_once()
        host.show()
        qt_application.processEvents()
        assert send.call_count == 2 and '"second"' in send.call_args.args[0]
    finally:
        host.close()
        host.deleteLater()


def test_webkit_absent_signals_fallback_once(monkeypatch, tmp_path):
    monkeypatch.setattr(glass_host, "supported", lambda: False)
    host = glass_host.GlassHost("")
    failures, snapshots, ready = [], [], []
    host.failed.connect(failures.append)
    host.ready.connect(lambda: ready.append(True))
    try:
        host.show()
        host.hide()
        host.show()
        host._receive("ready", "")
        host.save_snapshot(str(tmp_path / "screen.png"), snapshots.append)
        assert len(failures) == 1 and not ready and snapshots == [False]
        assert not (tmp_path / "screen.png").exists()
    finally:
        host.close()
        host.deleteLater()
