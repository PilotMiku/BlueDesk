"""A read-only overview of the current device snapshot. Rows open details."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QListView, QStackedWidget,
    QStyle, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from ..i18n import tr
from ..models import DeviceType, rssi_to_bars
from .icons import draw_bluetooth_rune, draw_device_glyph
from .theme import color, dark, reduced_motion
from .widgets import Card, MetricTile, PlainLabel, make_button, make_pill


def _label(text, role):
    label = PlainLabel(text)
    label.setObjectName(role)
    return label


class OverviewTile(MetricTile):
    """Keyboard and mouse operations map to the same sidebar filters."""
    chosen = Signal(str)

    def __init__(self, mode, title, hint, tint):
        super().__init__(title, "0", hint)
        self.mode = mode
        self.tint = tint
        self.setProperty("overview", True)
        self.value.setObjectName("OverviewCount")
        self.setMinimumHeight(104)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(title)
        self.setToolTip(tr("查看列表 · ", "Show devices · ") + title)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.chosen.emit(self.mode)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.chosen.emit(self.mode)
            return
        super().keyPressEvent(event)


@dataclass(frozen=True)
class Row:
    address: str
    name: str
    kind: DeviceType
    state: str
    connected: bool
    paired: bool
    signal: int | None
    battery: int | None
    default: bool


class Rows(QAbstractListModel):
    def __init__(self, parent):
        super().__init__(parent)
        self.items = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.items)

    def data(self, index, role):
        if not index.isValid() or not 0 <= index.row() < len(self.items):
            return None
        item = self.items[index.row()]
        if role == Qt.UserRole:
            return item
        if role in (Qt.DisplayRole, Qt.AccessibleTextRole):
            battery = f" · {item.battery}%" if item.battery is not None else ""
            return f"{item.name} · {item.state}{battery}"
        return None

    def replace(self, rows):
        if rows == self.items:
            return
        if len(rows) == len(self.items) and all(a.address == b.address for a,b in zip(self.items, rows)):
            self.items = rows
            self.dataChanged.emit(self.index(0), self.index(len(rows)-1))
        else:
            self.beginResetModel()
            self.items = rows
            self.endResetModel()


class DeviceDelegate(QStyledItemDelegate):
    def __init__(self, parent, batteries):
        super().__init__(parent)
        self.batteries = batteries

    def sizeHint(self, option, index):
        return QSize(240, 72 if self.batteries else 66)

    def paint(self, painter, option, index):
        row = index.data(Qt.UserRole)
        if not row:
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(option.rect.topLeft())
        w, h = option.rect.width(), option.rect.height()
        cy = h/2
        if option.state & (QStyle.State_MouseOver | QStyle.State_Selected):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(74, 154, 255, 39))
            painter.drawRoundedRect(QRectF(0, 2, w, h-4), 13, 13)
        else:
            painter.setPen(QColor(142,165,195,55))
            painter.drawLine(52,h-1,w-6,h-1)

        ink = QColor(row.kind.accent)
        if not dark():
            ink = ink.darker(148)
        bg = QColor(ink)
        bg.setAlpha(37 if dark() else 22)
        painter.setBrush(bg)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(6,cy-19,38,38),12,12)
        draw_device_glyph(painter,QRectF(10,cy-15,30,30),row.kind,ink,1.8)

        def text(label, x, y, width, role, size=13, bold=False, align=Qt.AlignLeft):
            font = QFont(option.font)
            font.setPixelSize(size)
            font.setWeight(QFont.DemiBold if bold else QFont.Normal)
            painter.setFont(font)
            painter.setPen(QColor(color(role)))
            elided = painter.fontMetrics().elidedText(label, Qt.ElideRight, max(1, int(width)))
            painter.drawText(QRectF(x,y,width,22),align | Qt.AlignVCenter,elided)

        if self.batteries:
            percent = row.battery
            tone = "red" if percent <= 20 else "amber" if percent <= 35 else "green"
            text(row.name,56,cy-20,w-122,"text",14,True)
            text(f"{percent}%",w-61,cy-20,53,tone,14,True,Qt.AlignRight)
            bar = QRectF(56,cy+9,w-64,7)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(color("ring")))
            painter.drawRoundedRect(bar,3.5,3.5)
            if percent:
                bar.setWidth(bar.width()*percent/100.)
                painter.setBrush(QColor(color(tone)))
                painter.drawRoundedRect(bar,3.5,3.5)
        else:
            wide = w >= 506
            limit = w - (282 if wide else 196)
            text(row.name,56,cy-21,limit,"text",14,True)
            caption = row.kind.short_label
            if row.default:
                caption += tr(" · 默认设备", " · Default")
            elif row.paired:
                caption += tr(" · 已配对", " · Paired")
            text(caption,56,cy,limit,"muted",12)
            if wide:
                if row.signal is not None:
                    for i in range(4):
                        height = 4+i*3
                        painter.fillRect(QRectF(w-219+i*5,cy+6-height,3,height),
                                         QColor(color("accent" if i < rssi_to_bars(row.signal) else "ring")))
                value = f"{row.signal} dBm" if row.signal is not None else "—"
                text(value,w-192,cy-11,62,"muted",12)
            text(row.state,w-132,cy-11,104,"green" if row.connected else "muted",
                 12,row.connected,Qt.AlignRight)
            painter.setPen(QPen(QColor(color("faint")),1.5,Qt.SolidLine,Qt.RoundCap))
            painter.drawLine(QPointF(w-15,cy-4),QPointF(w-11,cy))
            painter.drawLine(QPointF(w-11,cy),QPointF(w-15,cy+4))
        painter.restore()


class DevicePanel(Card):
    opened = Signal(str)

    def __init__(self, title, *, batteries=False):
        super().__init__()
        header = QHBoxLayout()
        header.addWidget(_label(title,"SectionTitle"))
        header.addStretch(1)
        self.badge = make_pill("", "blue")
        header.addWidget(self.badge)
        self.layout.addLayout(header)
        self.view = QListView()
        self.view.setObjectName("SummaryList")
        self.view.setFrameShape(QFrame.NoFrame)
        self.view.setMouseTracking(True)
        self.view.setUniformItemSizes(True)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.view.setAccessibleName(title)
        self.view.setCursor(Qt.PointingHandCursor)
        self.rows = Rows(self.view)
        self.view.setModel(self.rows)
        self.view.setItemDelegate(DeviceDelegate(self.view, batteries))
        self.view.clicked.connect(self._open)
        self.view.activated.connect(self._open)
        self.layout.addWidget(self.view, 1)
        self.empty = _label(tr("连接支持电量上报的设备后，这里会显示剩余电量。", "Connect a device that reports battery levels to see its charge here."), "Muted")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        self.layout.addWidget(self.empty, 1)

    def _open(self, index):
        if self.isVisible() and (row := index.data(Qt.UserRole)):
            self.opened.emit(row.address)

    def display(self, rows, caption):
        self.rows.replace(rows)
        self.view.setVisible(bool(rows))
        self.empty.setVisible(not rows)
        self.badge.setText(caption)


class DiscoveryMark(QWidget):
    """The halo moves only while the controller reports an active scan."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(176, 150)
        self.phase = 0.
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self._advance)

    def _advance(self):
        self.phase = (self.phase + .018) % 1
        self.update()

    def animate(self, active):
        if active and not reduced_motion() and self.isVisible():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()
            self.phase = 0.
        self.update()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        center = QPointF(88,75)
        for i in range(3):
            t = (self.phase+i/3) % 1
            radius = 36 + 38*t
            p.setPen(QPen(QColor(30,148,255,int(122*(1-t))),1.6))
            p.setBrush(QColor(69,156,255,9))
            p.drawEllipse(center, radius, radius)
        g = QRadialGradient(QPointF(74,53),66)
        g.setColorAt(0,QColor("#52d8ff"))
        g.setColorAt(.6,QColor("#117df5"))
        g.setColorAt(1,QColor("#3953d9"))
        p.setPen(QPen(QColor(255,255,255,178),1))
        p.setBrush(g)
        p.drawEllipse(center,35,35)
        draw_bluetooth_rune(p,QRectF(63,49,50,52),QColor("white"),3.6)
        p.end()


class Overview(QWidget):
    filter_requested = Signal(str)
    device_requested = Signal(str)

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.error = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 6, 18, 12)
        layout.setSpacing(14)
        heading = QHBoxLayout()
        heading.addWidget(_label(tr("设备概览", "Device overview"), "HeroTitle"))
        heading.addStretch(1)
        browse = make_button(tr("查看全部设备", "View all devices"), "ghost")
        browse.clicked.connect(lambda: self.filter_requested.emit("all"))
        heading.addWidget(browse)
        layout.addLayout(heading)
        tiles = QHBoxLayout()
        tiles.setSpacing(12)
        self.tiles = {}
        for mode, title, hint, tint in (
            ("all", tr("全部设备", "All devices"), tr("系统与扫描结果", "System and scan results"), "cyan"),
            ("connected", tr("已连接", "Connected"), tr("当前活动连接", "Active connections"), "green"),
            ("paired", tr("已配对", "Paired"), tr("系统已配对", "Paired with this computer"), "pink"),
            ("nearby", tr("附近设备", "Nearby"), tr("近期收到信号", "Recent signals"), "accent"),
        ):
            tile = OverviewTile(mode, title, hint, tint)
            tile.chosen.connect(self.filter_requested)
            tiles.addWidget(tile, 1)
            self.tiles[mode] = tile
        layout.addLayout(tiles)
        self.body = QStackedWidget()
        layout.addWidget(self.body, 1)
        self.loaded = QWidget()
        panels = QHBoxLayout(self.loaded)
        panels.setContentsMargins(0,0,0,0)
        panels.setSpacing(14)
        self.devices = DevicePanel(tr("我的设备", "My devices"))
        self.batteries = DevicePanel(tr("设备电量", "Battery levels"), batteries=True)
        for panel in (self.devices, self.batteries):
            panel.opened.connect(self.device_requested)
        panels.addWidget(self.devices, 3)
        panels.addWidget(self.batteries, 2)
        self.body.addWidget(self.loaded)
        self.empty = Card()
        self.empty.layout.addStretch(1)
        self.mark = DiscoveryMark()
        self.empty.layout.addWidget(self.mark, 0, Qt.AlignCenter)
        self.title = _label("", "SectionTitle")
        self.description = _label("", "Muted")
        self.description.setWordWrap(True)
        self.description.setFixedWidth(540)
        self.description.setMinimumHeight(44)
        for label in (self.title, self.description):
            label.setAlignment(Qt.AlignCenter)
            self.empty.layout.addWidget(label, 0, Qt.AlignCenter)
        settings = make_button(tr("刷新配对列表", "Refresh paired devices"), "ghost")
        settings.clicked.connect(controller.load_paired_async)
        self.empty.layout.addSpacing(5)
        self.empty.layout.addWidget(settings,0,Qt.AlignCenter)
        self.empty.layout.addStretch(2)
        self.body.addWidget(self.empty)

    def refresh(self, devices):
        c = self.controller
        counts = {"all": len(devices), "connected": sum(d.connected for d in devices),
                  "paired": sum(d.paired for d in devices), "nearby": len(c.filtered_devices(mode="nearby"))}
        for key, count in counts.items():
            self.tiles[key].set_value(str(count))
        self.body.setCurrentWidget(self.loaded if devices else self.empty)
        self.mark.animate(not devices and c.scanning)
        if not devices:
            self.description.setToolTip("")
            if self.error:
                title = tr("扫描未能完成", "Scan unavailable")
                description = self.error[:120]
                self.description.setToolTip(self.error)
            elif c.scanning:
                title = tr("正在查找附近的设备", "Looking for devices")
                description = tr("请打开设备电源，让设备保持在可被发现的状态。", "Turn on your device and make sure it is discoverable.")
            elif c.paired_loading:
                title = tr("正在读取系统设备", "Loading paired devices")
                description = tr("正在检查本机已配对的蓝牙设备。", "Checking this computer’s paired Bluetooth devices.")
            else:
                title = tr("暂未发现设备", "No devices found")
                description = tr("点击上方“扫描设备”查找附近设备。新设备可先在系统蓝牙设置中配对。", "Select Scan to find nearby devices, or pair a new device in Bluetooth settings.")
            self.title.setText(title)
            self.description.setText(description)
            self.description.setMinimumHeight(max(44, self.description.heightForWidth(540)))
            return
        rows = []
        for d in devices:
            telemetry = c.telemetry_for(d.address)
            battery = telemetry.battery if telemetry is not None else None
            if battery is None:
                battery = d.metadata.get("battery")
            if type(battery) not in (int, float) or not 0 <= battery <= 100:
                battery = None
            rows.append(Row(d.address, d.display_name, d.device_type, d.state.label, d.connected,
                            d.paired, d.rssi, int(battery) if battery is not None else None, c.is_default(d.address)))
        self.devices.display(rows, tr("优先显示已连接", "Connected first"))
        batteries = sorted((r for r in rows if r.battery is not None), key=lambda r: r.battery)
        low = sum(r.battery <= 20 for r in batteries)
        self.batteries.display(batteries, tr("%d 台低电量", "%d low") % low if low else tr("电量从低到高", "Lowest first"))
