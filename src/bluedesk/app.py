"""BlueDesk application entry point."""
from __future__ import annotations

import argparse
import os
import signal
import sys
import traceback

from PySide6.QtCore import QLocale, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import __version__
from .i18n import LANGUAGES, set_language, tr
from .settings import SettingsStore
from .controller import AppController
from .ui.icons import make_app_icon
from .ui.main_window import MainWindow
from .ui.theme import apply_theme


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="BlueDesk Bluetooth device manager", allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="load simulated devices (no Bluetooth permission required)")
    mode.add_argument("--real", action="store_true", help="use real Bluetooth devices (the default)")
    parser.add_argument("--no-scan", action="store_false", dest="auto_scan", default=None,
                        help="skip automatic BLE scanning for this launch")
    parser.add_argument("--screenshot", metavar="PATH", help="render the UI to PATH and exit (demo unless --real)")
    parser.add_argument("--language", choices=LANGUAGES, help="override the UI language for this launch")
    parser.add_argument("--appearance", choices=("system", "light", "dark"), help="override the appearance for this launch")
    parser.add_argument("--version", action="store_true", help="print version and exit")
    args = parser.parse_args(argv)
    # Screenshots use fixtures unless the caller explicitly requests a live capture.
    if args.screenshot and not args.real:
        args.demo = True
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.version:
        print("BlueDesk %s" % __version__)
        return 0

    app = QApplication([sys.argv[0]])
    app.setApplicationName("BlueDesk")
    settings = SettingsStore()
    language = args.language or settings.settings.language
    appearance = args.appearance or settings.settings.appearance
    set_language(language, QLocale.system().uiLanguages())
    app.setApplicationDisplayName("BlueDesk")
    app.setOrganizationName("BlueDesk")
    app.setWindowIcon(QIcon(make_app_icon(256)))
    apply_theme(app, appearance, settings.settings.reduce_motion)

    controller = AppController(settings_store=settings, demo_mode=args.demo, auto_scan=args.auto_scan)

    def handle_exception(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            controller.log("ERROR", tr("未捕获异常：%s", "Unhandled exception: %s") % text, category="app")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = handle_exception

    window = MainWindow(controller, language=language, appearance=appearance)
    window.show()
    app.aboutToQuit.connect(window.prepare_shutdown)

    if args.screenshot:
        target = os.path.abspath(args.screenshot)

        def finish(ok: bool) -> None:
            if ok:
                print("screenshot:", target)
            window.close()
            app.exit(0 if ok else 1)

        def capture() -> None:
            os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
            if window.glass.active and window.navigation.currentIndex() == 0:
                window.glass.host.save_snapshot(target, finish)
            else:
                finish(window.grab().save(target))

        QTimer.singleShot(3400, capture)

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
