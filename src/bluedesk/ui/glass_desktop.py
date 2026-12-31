"""Present the existing overview and navigation in the local macOS glass surface."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QTimer, Qt

from ..i18n import tr
from ..models import DeviceType, rssi_to_bars
from . import glass_host
from .theme import dark, reduced_motion

_SECTIONS = ("controls", "gatt", "logs")
_DEVICE_TOOLS_HEIGHT = 72 + 40 + 14  # Title bar, selectors, bottom margin in screen.css.


class GlassDesktop(QObject):
    """One web view stays mounted as the user moves between the two pages.

    Only a small display snapshot leaves Qt. Device addresses, stored identities,
    GATT data and the application log stay in the native application.
    """

    def __init__(self, window, layout):
        super().__init__(layout.parentWidget())
        self.window = window
        self.active = False
        self.host = None
        self._addresses = {}
        self._next_id = 0
        self._last = None
        self._popup = ""
        self._menu_device = None
        self._choice = None
        if not glass_host.supported():
            return
        try:
            html = Path(__file__).with_name("resources").joinpath("overview.html").read_text(encoding="utf-8")
        except OSError:
            return
        self.host = glass_host.GlassHost(html, layout.parentWidget())
        # Keep the working Qt view in place until the document has rendered.
        self.host.resize(1, 1)
        layout.parentWidget().installEventFilter(self)
        self.host.action.connect(self.action)
        self.host.failed.connect(self._fallback)
        self.host.ready.connect(self.sync)
        window.detail.tabs.currentChanged.connect(self.sync)
        for box in (window.sidebar.type_combo, window.detail.log.filter):
            box.open_menu = self._open_choice
            box.installEventFilter(self)

    def eventFilter(self, obj, event):
        if self.active and obj == self._choice and event.type() in (QEvent.Resize, QEvent.Move, QEvent.Hide):
            self._close_choice()
            QTimer.singleShot(0, self.sync)
        elif event.type() == QEvent.Resize and self.active and obj == self.host.parentWidget():
            self._place_host()
        return False

    def _open_choice(self, box):
        if not self.active or not box.isVisible() or self.window.glass is not self:
            return False
        self._choice = box
        self._popup = "choice"
        self.sync()
        self.host.focus_document()
        return True

    def _close_choice(self):
        box, self._choice = self._choice, None
        self._popup = ""
        box.hidePopup()  # Reset Qt's internal combo state after a custom popup.
        if box.isVisible():
            box.setFocus(Qt.PopupFocusReason)

    def _choice_state(self):
        box = self._choice
        if box is None:
            return None
        pos = box.mapTo(self.host.parentWidget(), QPoint())
        device_types = box == self.window.sidebar.type_combo
        options = [dict(label=box.itemText(i), value=str(i), icon=box.itemData(i) if device_types else None)
                   for i in range(box.count())]
        return dict(x=pos.x(), y=pos.y(), width=box.width(), height=box.height(), label=box.accessibleName(),
                    deviceTypes=device_types, value=str(box.currentIndex()), options=options)

    def _place_host(self):
        # Only the toolbar takes up layout space. The transparent area under an
        # open menu catches an outside press without moving the native inspector.
        root = self.host.parentWidget()
        full = self._popup or self.window.navigation.currentIndex() == 0
        self.host.resize(root.width(), root.height() if full else _DEVICE_TOOLS_HEIGHT)

    def _layout(self):
        w = self.window
        overview = w.navigation.currentIndex() == 0
        w.centralWidget().setProperty("continuous", self.active)
        w.controls.setVisible(not self.active)
        w.sidebar.strip.setVisible(not self.active)
        w.detail.tabs.tabBar().setVisible(not self.active)
        w.detail.more_btn.setVisible(not self.active)
        w.pages.setVisible(not (self.active and overview))
        w.statusBar().setVisible(not (self.active and overview))
        inset = _DEVICE_TOOLS_HEIGHT if self.active and not overview else 0
        w.centralWidget().layout().setContentsMargins(0, inset, 0, 0)
        self._place_host()
        if self.active and overview:
            w.overview.mark.animate(False)

    def _fallback(self, _reason):
        if self.window.glass is self:
            self.active = False
            if self._choice:
                self._close_choice()
            self._layout()
            self.host.hide()
            self.host = None
            self.window._schedule_refresh()

    def _rows(self, rows):
        # Stable, session-local handles. Reject delayed clicks on vanished rows.
        previous = {address: key for key, address in self._addresses.items()}
        self._addresses.clear()
        result = []
        for row in rows:
            token = previous.get(row.address)
            if token is None:
                self._next_id += 1
                token = str(self._next_id)
            self._addresses[token] = row.address
            caption = row.kind.short_label
            if row.default:
                caption += tr(" · 默认设备", " · Default")
            elif row.paired:
                caption += tr(" · 已配对", " · Paired")
            result.append(dict(id=token, name=row.name, kind=row.kind.value, caption=caption,
                               state=row.state, connected=row.connected, signal=row.signal,
                               bars=rssi_to_bars(row.signal) if row.signal is not None else 0,
                               battery=row.battery))
        return result

    def snapshot(self):
        w = self.window
        c, view = w.controller, w.overview
        overview = w.navigation.currentIndex() == 0
        rows = self._rows(view.devices.rows.items) if overview and view.counts["all"] else []
        if not rows:
            self._addresses.clear()
        counts = view.counts
        section = None
        if not overview:
            if w.stack.currentWidget() == w.detail:
                section = _SECTIONS[w.detail.tabs.currentIndex()]
            # Counts include the native filters. Keep the query (possibly a device address) in Qt.
            query, kind = w.sidebar.query(), w.sidebar.device_type()
            if query or kind:
                counts = {mode: len(c.filtered_devices(mode, query, kind)) for mode in view.counts}
        return dict(w.display_options, reduceMotion=reduced_motion(), inset=w.full_content,
                    page="overview" if overview else "devices", lang=tr("zh", "en"),
                    dark=dark(), demo=c.demo_mode, scanning=c.scanning, loading=c.paired_loading,
                    types={t.value: t.label for t in DeviceType} if overview else {},
                    preferences=dict(language=w.language, appearance=w.appearance,
                                     autoScan=c.settings.auto_scan, reduceMotion=c.settings.reduce_motion),
                    choice=self._choice_state(),
                    status=w.sidebar.mode(), section=section, counts=counts, rows=rows, error=view.error[:400],
                    emptyTitle=view.title.text(), emptyMessage=view.description.text(),
                    notice=w.status_label.text() if w._status_timer.isActive() and not c.demo_mode else "")

    def sync(self):
        if self.host is None or self.window.glass is not self:
            return
        if self.active:
            self._layout()
        data = self.snapshot()
        if self._last != data:
            self._last = data
            self.host.update_state(data)

    def action(self, name, value=""):
        w = self.window
        if w.glass is not self or self.host is None or w._shutdown_done:
            return
        if name == "painted":
            self.active = True
            self.host.raise_()
            self._layout()
            return
        if not self.active:
            return
        if name == "popup" and not self._choice and value in ("settings", "device"):
            self._popup = value
            self._menu_device = w.controller.selected if value == "device" else None
            self._place_host()
        elif name == "closed" and value == self._popup:
            if self._choice:
                self._close_choice()
                self.sync()
                return
            self._popup = ""
            self._menu_device = None
            self._place_host()
        elif name == "choose" and self._choice and self._choice.isVisible():
            box = self._choice
            if value in {str(i) for i in range(box.count())}:
                box.setCurrentIndex(int(value))
        elif name == "shortcut":
            if value in ("1", "2"):
                w.navigation.setCurrentIndex(int(value)-1)
            elif value == "f":
                w._focus_search()
            elif value == ",":
                w._options_menu()
            elif value == "r":
                w.controller.toggle_scan()
        elif name == "page" and value in ("overview", "devices"):
            w.navigation.setCurrentIndex(int(value == "devices"))
        elif name == "filter" and w.navigation.currentIndex() == 0 and value in w.overview.tiles:
            w._browse(value)
        elif name == "status" and w.navigation.currentIndex() == 1 and value in w.overview.tiles:
            w.sidebar.set_mode(value)
            w._refresh_devices()
        elif (name == "section" and w.navigation.currentIndex() == 1
              and w.stack.currentWidget() == w.detail and value in _SECTIONS):
            w.detail.tabs.setCurrentIndex(_SECTIONS.index(value))
        elif name == "device" and value in self._addresses:
            w._open_device(self._addresses[value])
        elif self._popup == "settings" and name in ("language", "appearance", "motion", "automatic", "demo"):
            if name == "language" and value in ("system", "zh", "en"):
                w._preferences("language", value)
            elif name == "appearance" and value in ("system", "light", "dark"):
                w._preferences("appearance", value)
            elif name == "motion" and value in ("true", "false"):
                w._preferences("reduce_motion", value == "true")
            elif name == "automatic" and value in ("true", "false"):
                w._save_auto_scan(value == "true")
                self.sync()
            elif name == "demo" and not w.controller.demo_mode:
                w._load_demo()
        elif (name == "more" and self._popup == "device" and w.navigation.currentIndex() == 1
              and w.stack.currentWidget() == w.detail and self._menu_device is not None
              and self._menu_device is w.controller.selected is w.detail.device):
            if value == "copy":
                w.detail._copy_address()
            elif value == "refresh":
                w.controller.refresh_telemetry(self._menu_device.address)
            elif value == "sound":
                w.controller.open_sound_settings()
        elif name == "bluetooth":
            w.controller.open_bluetooth_settings()
        elif name == "refresh" and not w.controller.demo_mode:
            w.controller.load_paired_async()
        elif name == "scan" and not w.controller.demo_mode:
            w.controller.toggle_scan()
        elif name == "live" and w.controller.demo_mode:
            w.controller.use_real_devices()
        elif name == "stop":
            w.controller.stop_scan()
        elif name == "zoom" and not w.isFullScreen():
            QTimer.singleShot(0, w.showNormal if w.isMaximized() else w.showMaximized)
