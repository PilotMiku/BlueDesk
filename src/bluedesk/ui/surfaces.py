"""Qt desktop artwork and keyboard-accessible animated selectors."""
from __future__ import annotations

import math

from PySide6.QtCore import Qt, QRectF, QSize, QVariantAnimation, QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QLinearGradient, QPen, QPolygonF
from PySide6.QtWidgets import QComboBox, QListView, QStyle, QStyledItemDelegate, QTabBar, QWidget

from .theme import color, dark, reduced_motion


class Desktop(QWidget):
    """Soft ribbons behind the toolbar and cards. Redrawn only on exposure."""

    def paintEvent(self, event):
        p = QPainter(self)
        if self.property("continuous"):
            p.fillRect(self.rect(), QColor("#101b31" if dark() else "#edf3fb"))
            p.end()
            return
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.width(), self.height())
        sky = QLinearGradient(0.08, 0, 0.4, 0.95)
        shades = ("#124069", "#172b53", "#101e35", "#11182b") if dark() else (
            "#c1e4ff", "#daeeff", "#e3edfa", "#ecebf9")
        for pos, shade in zip((0, .24, .63, 1), shades):
            sky.setColorAt(pos, QColor(shade))
        p.fillRect(QRectF(0, 0, 1, 1), sky)
        p.setPen(Qt.NoPen)
        for y, bend, left, right, opacity in (
            (.10, -.23, "#41e1fb", "#5885ff", .48),
            (.32, -.19, "#77a8fb", "#955aff", .35),
            (.53, .35, "#2bc9dc", "#eaa4ff", .28),
        ):
            path = QPainterPath(QPointF(-.1, y))
            path.cubicTo(.33, y+.26, .58, bend, 1.12, bend+.1)
            path.lineTo(1.12, bend+.45)
            path.cubicTo(.67, bend-.12, .32, y+.63, -.1, y+.03)
            path.closeSubpath()
            g = QLinearGradient(.04, 0, 1, 0)
            g.setColorAt(0, QColor(left))
            g.setColorAt(1, QColor(right))
            p.setOpacity(opacity * (.51 if dark() else .9))
            p.fillPath(path, g)
        p.end()


class _ChoiceRow(QStyledItemDelegate):
    """Keep the current value marked while the keyboard moves the highlight."""

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        return QSize(size.width() + 46, max(36, size.height() + 8))

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        row = option.rect.adjusted(1, 1, -1, -1)
        current = index.row() == self.parent().currentIndex()
        if option.state & (QStyle.State_Selected | QStyle.State_MouseOver):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(color("choice_hover")))
            painter.drawRoundedRect(row, 10, 10)
        text = row.adjusted(10, 0, -30, 0)
        icon = index.data(Qt.DecorationRole)
        if icon:
            icon.paint(painter, text.left(), text.center().y() - 9, 20, 20)
            text.adjust(28, 0, 0, 0)
        if current:
            font = option.font
            font.setWeight(font.Weight.DemiBold)
            painter.setFont(font)
            x, y = row.right() - 16, row.center().y()
            painter.setPen(QPen(QColor(color("accent")), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPolyline(QPolygonF([QPointF(x-5, y), QPointF(x-1.5, y+4), QPointF(x+5, y-3)]))
        painter.setPen(QColor(color("accent" if current else "text")))
        label = painter.fontMetrics().elidedText(index.data(), Qt.ElideRight, text.width())
        painter.drawText(text, Qt.AlignLeft | Qt.AlignVCenter, label)
        painter.restore()


class ChoiceBox(QComboBox):
    """A native combo with an explicit disclosure arrow and a roomy popup."""

    def __init__(self, label: str):
        super().__init__()
        self.open_menu = None
        self.setAccessibleName(label)
        self.setIconSize(QSize(20, 20))
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMaxVisibleItems(10)
        view = QListView()
        view.setMouseTracking(True)
        view.setUniformItemSizes(True)
        view.setCursor(Qt.PointingHandCursor)
        self.setView(view)
        self.setItemDelegate(_ChoiceRow(self))
        view.window().setAttribute(Qt.WA_TranslucentBackground)

    def showPopup(self):
        if self.open_menu and self.open_menu(self):
            return
        super().showPopup()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.width() - 19, self.height() / 2)
        ink = QColor(color("accent" if self.isEnabled() else "disabled"))
        painter.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPolyline(QPolygonF([QPointF(-4, -1.5), QPointF(0, 2.5), QPointF(4, -1.5)]))
        painter.end()


class SlidingSelection:
    """Animate only the selection backdrop. Qt still owns focus and hit testing."""

    def __init__(self, host: QWidget):
        self.host = host
        self.rect = QRectF()
        self.start = QRectF()
        self.target = QRectF()
        self.motion = QVariantAnimation(host)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.setDuration(380)
        self.motion.valueChanged.connect(self._frame)

    def select(self, target: QRectF):
        if self.target == target:
            return
        self.motion.stop()
        self.start, self.target = self.rect, target
        if self.start.isEmpty() or reduced_motion() or not self.host.isVisible():
            self.rect = target
        else:
            self.motion.start()
        self.host.update()

    def _frame(self, t: float):
        # A brief stretch in transit, then a smaller recoil at the destination.
        u = 1 - (1-t)**3 * math.cos(5.2*t)
        a, b = self.start, self.target
        center = a.center() + (b.center() - a.center()) * u
        stretch = math.sin(t*math.pi*2) * (1-t)**2
        width = a.width() + (b.width()-a.width())*u + stretch * min(36., abs(a.x()-b.x())*.42)
        height = b.height() - stretch*5
        self.rect = QRectF(0, 0, width, height)
        self.rect.moveCenter(center)
        self.host.update()

    def draw(self, p: QPainter, target: QRectF):
        if self.target != target:
            self.motion.stop()
            self.rect = self.target = target
        p.setRenderHint(QPainter.Antialiasing)
        bounds = QRectF(self.host.rect()).adjusted(.5, .5, -.5, -.5)
        radius = bounds.height()/2
        p.setBrush(QColor(color("choice_track")))
        p.setPen(QColor(color("choice_edge")))
        p.drawRoundedRect(bounds, radius, radius)
        if self.rect.isEmpty():
            return
        radius = self.rect.height()/2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 45, 87, 35))
        p.drawRoundedRect(self.rect.translated(0, 1.25), radius, radius)
        p.setBrush(QColor(color("choice_active")))
        p.drawRoundedRect(self.rect, radius, radius)


class FilterStrip(QWidget):
    def __init__(self, group):
        super().__init__()
        self.setFixedHeight(36)
        self.group = group
        self.selection = SlidingSelection(self)
        group.buttonToggled.connect(self._changed)

    def _changed(self, button, checked):
        if checked:
            self.selection.select(QRectF(button.geometry()))

    def paintEvent(self, event):
        current = self.group.checkedButton()
        if current:
            p = QPainter(self)
            self.selection.draw(p, QRectF(current.geometry()))
            p.end()


class SectionTabs(QTabBar):
    def __init__(self, *, compact=False):
        super().__init__()
        self.compact = compact
        self.setExpanding(False)
        self.setDrawBase(False)
        self.setUsesScrollButtons(False)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.selection = SlidingSelection(self)
        self.currentChanged.connect(lambda i: self.selection.select(self._target(i)))

    def tabSizeHint(self, index):
        label = self.fontMetrics().horizontalAdvance(self.tabText(index))
        if self.compact:
            return QSize(max(56, label + 22), 36)
        return QSize(max(110, label + 42), 40)

    def _target(self, index):
        return QRectF(self.tabRect(index)).adjusted(4, 4, -4, -4)

    def paintEvent(self, event):
        p = QPainter(self)
        self.selection.draw(p, self._target(self.currentIndex()))
        for i in range(self.count()):
            active = i == self.currentIndex()
            font = self.font()
            font.setWeight(font.Weight.DemiBold if active else font.Weight.Medium)
            p.setFont(font)
            p.setPen(QColor(color("choice_ink" if active else "muted")))
            p.drawText(self.tabRect(i), Qt.AlignCenter, self.tabText(i))
            if active and self.hasFocus():
                p.setPen(QPen(QColor(color("choice_ink")), 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(self._target(i), 15, 15)
        p.end()
