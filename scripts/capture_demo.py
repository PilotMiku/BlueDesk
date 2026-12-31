"""Render demo screenshots for documentation and visual regression."""
from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from bluedesk.i18n import set_language
from bluedesk.controller import AppController
from bluedesk.models import ConnectionState, DeviceInfo, DeviceType
from bluedesk.platform.base import PlatformAdapter
from bluedesk.ui.main_window import MainWindow
from bluedesk.ui.theme import apply_theme


class ExamplePlatform(PlatformAdapter):
    """Reproducible overview screenshots with an isolated, synthetic OS snapshot."""
    system = "macOS" if os.sys.platform == "darwin" else "Windows"

    def paired_devices(self):
        examples = (
            ("Arc Keyboard", DeviceType.KEYBOARD, -54, 92),
            ("Studio Headphones", DeviceType.HEADPHONES, -49, 18),
            ("Travel Mouse", DeviceType.MOUSE, -41, 68),
            ("Living Room", DeviceType.SPEAKER, None, 57),
            ("Orbit Watch", DeviceType.WEARABLE, -69, 31),
            ("Wireless Controller", DeviceType.GAMEPAD, None, 79),
        )
        return [DeviceInfo(
            address=f"sample-{i}", name=name, device_type=kind, paired=True, rssi=signal,
            connected=i < 3, state=ConnectionState.CONNECTED if i < 3 else ConnectionState.DISCONNECTED,
            metadata={"battery": level}, source="sample",
        ) for i,(name,kind,signal,level) in enumerate(examples)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/screenshots")
    parser.add_argument("--language", choices=("en", "zh"), default="zh")
    parser.add_argument("--appearance", choices=("light", "dark"), default="light")
    parser.add_argument("--overview-only", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bluedesk-demo-") as folder:
        os.environ["BLUEDESK_DATA_DIR"] = folder
        return capture(args)


def capture(args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    app = QApplication([])
    set_language(args.language)
    apply_theme(app, args.appearance)
    if args.overview_only:
        controller = AppController(platform=ExamplePlatform(), auto_scan=False)
        controller._on_device_found(DeviceInfo(address="sample-6", name="Pocket Audio",
                                               device_type=DeviceType.SPEAKER, rssi=-73))
        controller._on_device_found(DeviceInfo(address="sample-7", name="Desk Sensor",
                                               device_type=DeviceType.UNKNOWN, rssi=-61))
    else:
        controller = AppController(demo_mode=True, auto_scan=False)
    window = MainWindow(controller, language=args.language, appearance=args.appearance)
    if args.overview_only:
        window.resize(1280, 884)
    window.show()
    QTest.qWait(1500)
    if args.overview_only:
        window.navigation.clearFocus()
        target = out / f"overview-{args.language}.png"
        saved = window.grab().save(str(target))
        window.close()
        return 0 if saved else 1
    window.grab().save(str(out / "overview.png"))

    window.navigation.setCurrentIndex(1)
    for address, name in (
        ("demo:wh1000xm5", "audio"),
        ("demo:mxmaster3s", "mouse"),
        ("demo:mxkeys", "keyboard"),
        ("demo:miband8", "wearable"),
        ("demo:unknown", "generic"),
    ):
        controller.select(address)
        QTest.qWait(300)
        window.grab().save(str(out / (name + ".png")))

    controller.select("demo:miband8")
    QTest.qWait(250)
    window.detail.tabs.setCurrentIndex(1)
    QTest.qWait(350)
    battery_item = window.detail.gatt.tree.topLevelItem(2)
    if battery_item is not None and battery_item.childCount():
        window.detail.gatt.tree.setCurrentItem(battery_item.child(0))
        window.detail.gatt.read_btn.click()
        QTest.qWait(250)
    window.grab().save(str(out / "gatt.png"))

    window.detail.tabs.setCurrentIndex(2)
    QTest.qWait(250)
    window.grab().save(str(out / "logs.png"))

    window.prepare_shutdown()
    print("screenshots written to", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
