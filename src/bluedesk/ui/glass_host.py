"""Offline WKWebView surface for the embedded BlueDesk controls on macOS."""
from __future__ import annotations

from collections.abc import Callable
from functools import cache
import json
import re
import sys
import weakref

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import QApplication, QWidget
from shiboken6 import isValid


# All resources are in the app. Do not grant file access, open a local server,
# or let device data leave this document via web requests.
_CSP = (
    '<meta http-equiv="Content-Security-Policy" content="'
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; font-src data:; base-uri 'none'; form-action 'none'"
    '">'
)


def _offline(html: str) -> str:
    head = re.search(r"<head\b[^>]*>", html, flags=re.I)
    pos = head.end() if head else 0
    return html[:pos] + _CSP + html[pos:]


def supported() -> bool:
    if sys.platform != "darwin" or not QApplication.instance() or QApplication.platformName() != "cocoa":
        return False
    try:
        _webkit()
    except Exception:
        return False
    return True


def _block(*types):
    """PyObjC metadata for the two WebKit callbacks absent from Cocoa."""
    arguments = {i: {"type": t} for i, t in enumerate((b"^v", *types))}
    return {"callable": {"retval": {"type": b"v"}, "arguments": arguments}}


@cache
def _webkit():
    # Lazy loading keeps offscreen tests and other platforms independent of Cocoa.
    import objc
    from Foundation import NSBundle, NSObject

    bundle = NSBundle.bundleWithPath_("/System/Library/Frameworks/WebKit.framework")
    if not bundle or not bundle.load():
        raise RuntimeError("Cannot load system WebKit")
    web_view = objc.lookUpClass("WKWebView")

    # PyObjC resolves an implementing method against its superclass. Scope
    # this metadata to our own subclass, not all Cocoa delegates.
    class BlueDeskDelegateBase(NSObject):
        pass

    objc.registerMetaDataForSelector(
        b"BlueDeskDelegateBase", b"webView:decidePolicyForNavigationAction:decisionHandler:",
        {"arguments": {4: _block(objc._C_NSInteger)}},
    )
    objc.registerMetaDataForSelector(
        b"WKWebView", b"takeSnapshotWithConfiguration:completionHandler:",
        {"arguments": {3: _block(b"@", b"@")}},
    )

    class BlueDeskWebDelegate(BlueDeskDelegateBase):
        @objc.typedSelector(b"v@:@@@?")
        def webView_decidePolicyForNavigationAction_decisionHandler_(self, view, navigation, decide):
            frame, url = navigation.targetFrame(), navigation.request().URL()
            allow = (not self.started and frame is not None and frame.isMainFrame()
                     and url is not None and url.absoluteString() == "about:blank")
            self.started |= allow
            decide(1 if allow else 0)

        @objc.typedSelector(b"v@:@@")
        def userContentController_didReceiveScriptMessage_(self, controller, message):
            host = self.owner()
            if host is None or not isValid(host) or host._view != message.webView():
                return
            frame = message.frameInfo()
            url = frame.request().URL()
            if not frame.isMainFrame() or url is None or url.absoluteString() != "about:blank":
                return
            data = message.body()
            if hasattr(data, "get"):
                host._receive(data.get("action"), data.get("value", ""))

        @objc.typedSelector(b"v@:@")
        def webViewWebContentProcessDidTerminate_(self, view):
            host = self.owner()
            if host is not None and isValid(host) and host._view == view:
                host._fail("WebKit content process stopped")

        @objc.typedSelector(b"v@:@@@")
        def webView_didFailNavigation_withError_(self, view, navigation, error):
            host = self.owner()
            if host is not None and isValid(host) and host._view == view:
                host._fail(str(error.localizedDescription()))

        @objc.typedSelector(b"v@:@@@")
        def webView_didFailProvisionalNavigation_withError_(self, view, navigation, error):
            self.webView_didFailNavigation_withError_(view, navigation, error)

    return web_view, BlueDeskWebDelegate


def _detach(view) -> None:
    view.setNavigationDelegate_(None)
    view.configuration().userContentController().removeScriptMessageHandlerForName_("blueDesk")
    view.stopLoading()
    view.removeFromSuperview()


class GlassHost(QWidget):
    ready = Signal()
    failed = Signal(str)
    action = Signal(str, str)

    def __init__(self, html: str, parent=None):
        super().__init__(parent)
        self._html = html
        self._view = None
        self._ready = self._failed = False
        self._pending = None
        self._deadline = QTimer(self, singleShot=True, interval=10000)
        self._deadline.timeout.connect(lambda: self._fail("WebKit startup timeout"))
        self._delivery = QTimer(self, singleShot=True, interval=0)
        self._delivery.timeout.connect(self._flush)
        self.setAttribute(Qt.WA_DontCreateNativeAncestors)
        self.setAttribute(Qt.WA_NativeWindow)

    def _mount(self):
        import objc
        from AppKit import NSViewHeightSizable, NSViewWidthSizable

        view_class, delegate_class = _webkit()
        host = objc.objc_object(c_void_p=int(self.winId()))
        delegate = delegate_class.alloc().init()
        delegate.owner = weakref.ref(self)
        delegate.started = False
        config = objc.lookUpClass("WKWebViewConfiguration").alloc().init()
        config.setWebsiteDataStore_(objc.lookUpClass("WKWebsiteDataStore").nonPersistentDataStore())
        config.userContentController().addScriptMessageHandler_name_(delegate, "blueDesk")
        view = view_class.alloc().initWithFrame_configuration_(host.bounds(), config)
        # macOS WebKit paints a white page behind transparent HTML by default.
        # A clear view lets a menu extend over Qt without copying native content.
        view.setValue_forKey_(False, "drawsBackground")
        self._view = view
        self.destroyed.connect(lambda: _detach(view))
        view.setNavigationDelegate_(delegate)
        view.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
        host.addSubview_(view)
        self._deadline.start()
        view.loadHTMLString_baseURL_(_offline(self._html), None)
        self._html = ""

    def showEvent(self, event):
        super().showEvent(event)
        if self._failed:
            return
        try:
            if self._view is None:
                if not supported():
                    self._fail("System WebKit unavailable")
                    return
                self._mount()
            else:
                self._view.setHidden_(False)
                self._delivery.start()
        except Exception as exc:
            self._fail(str(exc))

    def hideEvent(self, event):
        if self._view is not None:
            self._view.setHidden_(True)
        super().hideEvent(event)

    def save_snapshot(self, target: str, complete: Callable[[bool], None]) -> None:
        """Capture this WKWebView only. QWidget.grab() misses native subviews."""
        if self._failed or not self._ready or self._view is None:
            complete(False)
            return

        def save(image, error):
            from AppKit import NSBitmapImageRep, NSBitmapImageFileTypePNG

            written = False
            if image is not None and error is None:
                try:
                    bitmap = NSBitmapImageRep.imageRepWithData_(image.TIFFRepresentation())
                    png = bitmap.representationUsingType_properties_(NSBitmapImageFileTypePNG, {})
                    written = bool(png.writeToFile_atomically_(str(target), True))
                except Exception:
                    pass
            complete(written)

        try:
            self._view.takeSnapshotWithConfiguration_completionHandler_(None, save)
        except Exception:
            complete(False)

    def _fail(self, detail):
        if self._failed:
            return
        self._failed = True
        self._deadline.stop()
        self._delivery.stop()
        if self._view is not None:
            self._view.setHidden_(True)
        self.failed.emit(detail)

    def _receive(self, action, value):
        if self._failed or not isinstance(action, str) or not isinstance(value, str):
            return
        if action == "ready":
            if not self._ready:
                self._deadline.stop()
                self._ready = True
                self._delivery.start()
                self.ready.emit()
        elif action == "failed":
            self._fail("WebKit document failed")
        elif self._ready and (self.isVisible() or action == "painted"):
            if action == "drag":
                window = self.window()
                handle = window.windowHandle()
                if handle is not None and not window.isFullScreen():
                    handle.startSystemMove()
            else:
                self.action.emit(action, value)

    def update_state(self, payload: dict) -> None:
        if not self._failed:
            self._pending = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            if self._ready and self.isVisible():
                self._delivery.start()

    def focus_document(self):
        self._view.window().makeFirstResponder_(self._view)

    def open_preferences(self):
        if self._ready and self.isVisible() and not self._failed:
            self.focus_document()
            self._view.evaluateJavaScript_completionHandler_("document.getElementById('preferences').click()", None)

    def _flush(self):
        if self._failed or self._pending is None or not self._ready or not self.isVisible():
            return
        script = ("try { window.blueDeskUpdate(" + self._pending + "); } catch (_) { "
                  "window.webkit.messageHandlers.blueDesk.postMessage({action:'failed'}); }")
        self._pending = None
        try:
            self._view.evaluateJavaScript_completionHandler_(script, None)
        except Exception as exc:
            self._fail(str(exc))
