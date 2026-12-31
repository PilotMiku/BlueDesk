"""Cocoa window controls and display preferences for the desktop shell."""
from __future__ import annotations

import sys
from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QApplication, QMainWindow


def _cocoa() -> bool:
    app = QApplication.instance()
    return sys.platform == "darwin" and app is not None and app.platformName() == "cocoa"


class _TitleDrag(QObject):
    """Only unhandled clicks reach the main window, leaving controls interactive."""

    def eventFilter(self, window, event):
        if (event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton
                and event.position().y() < 64 and not window.isFullScreen()):
            return window.windowHandle().startSystemMove()
        return False


def configure_window(window: QMainWindow) -> bool:
    """Extend the content under the native titlebar before showing the window."""
    if not _cocoa():
        return False

    import AppKit
    import objc

    # The header reserves the traffic lights' corner. An automatic safe-area
    # margin would inset the entire page and recreate an empty title strip.
    window.setAttribute(Qt.WA_ContentsMarginsRespectsSafeArea, False)
    window.setWindowFlags(window.windowFlags() | Qt.ExpandedClientAreaHint | Qt.NoTitleBarBackgroundHint)
    view = objc.objc_object(c_void_p=int(window.winId()))
    native = view.window()
    native.setTitleVisibility_(AppKit.NSWindowTitleHidden)
    native.setTitlebarSeparatorStyle_(AppKit.NSTitlebarSeparatorStyleNone)
    window.installEventFilter(_TitleDrag(window))
    return True


def accessibility() -> dict[str, bool]:
    """Read display options without altering saved application preferences."""
    if not _cocoa():
        return {"reduceTransparency": False, "increaseContrast": False, "reduceMotion": False}

    from AppKit import NSWorkspace

    workspace = NSWorkspace.sharedWorkspace()
    return {
        "reduceTransparency": bool(workspace.accessibilityDisplayShouldReduceTransparency()),
        "increaseContrast": bool(workspace.accessibilityDisplayShouldIncreaseContrast()),
        "reduceMotion": bool(workspace.accessibilityDisplayShouldReduceMotion()),
    }


def observe_accessibility(window: QMainWindow, callback: Callable[[], None]) -> None:
    """Coalesce macOS display changes and apply them on the next Qt event turn."""
    if not _cocoa():
        return

    from AppKit import NSWorkspace, NSWorkspaceAccessibilityDisplayOptionsDidChangeNotification
    from Foundation import NSOperationQueue

    timer = QTimer(window)
    timer.setSingleShot(True)
    timer.timeout.connect(callback)
    center = NSWorkspace.sharedWorkspace().notificationCenter()
    token = center.addObserverForName_object_queue_usingBlock_(
        NSWorkspaceAccessibilityDisplayOptionsDidChangeNotification,
        None,
        NSOperationQueue.mainQueue(),
        lambda _notification: timer.start(),
    )
    window.destroyed.connect(lambda: center.removeObserver_(token))
