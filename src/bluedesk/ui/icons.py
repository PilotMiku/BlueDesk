"""Vector glyphs and application icon helpers."""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import QWidget

from ..models import DeviceType
from .theme import color, dark


def _pen(color: QColor, width: float) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def draw_bluetooth_rune(painter: QPainter, rect: QRectF, color: QColor, width: float = 2.4) -> None:
    painter.setPen(_pen(color, width))
    painter.setBrush(Qt.NoBrush)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    top = QPointF(x + w * 0.52, y + h * 0.1)
    bottom = QPointF(x + w * 0.52, y + h * 0.9)
    upper_right = QPointF(x + w * 0.76, y + h * 0.33)
    lower_left = QPointF(x + w * 0.26, y + h * 0.67)
    lower_right = QPointF(x + w * 0.76, y + h * 0.67)
    upper_left = QPointF(x + w * 0.26, y + h * 0.33)
    painter.drawLine(top, upper_right)
    painter.drawLine(upper_right, lower_left)
    painter.drawLine(upper_left, lower_right)
    painter.drawLine(lower_right, bottom)
    painter.drawLine(bottom, top)


def draw_device_glyph(
    painter: QPainter,
    rect: QRectF,
    device_type: DeviceType,
    color: QColor,
    width: float = 2.0,
) -> None:
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(_pen(color, width))
    painter.setBrush(Qt.NoBrush)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()

    def r(rx: float, ry: float, rw: float, rh: float) -> QRectF:
        return QRectF(x + w * rx, y + h * ry, w * rw, h * rh)

    if device_type is DeviceType.HEADPHONES:
        painter.drawArc(r(0.16, 0.22, 0.68, 0.62), 0, 180 * 16)
        painter.drawRoundedRect(r(0.17, 0.52, 0.17, 0.32), 4, 4)
        painter.drawRoundedRect(r(0.66, 0.52, 0.17, 0.32), 4, 4)
    elif device_type in (DeviceType.SPEAKER, DeviceType.CAR_AUDIO):
        if device_type is DeviceType.SPEAKER:
            painter.drawRoundedRect(r(0.25, 0.16, 0.5, 0.68), 6, 6)
            painter.drawEllipse(r(0.38, 0.52, 0.24, 0.24))
            painter.drawEllipse(r(0.44, 0.28, 0.12, 0.12))
        else:
            path = QPainterPath()
            path.moveTo(x + w * 0.12, y + h * 0.62)
            path.lineTo(x + w * 0.2, y + h * 0.43)
            path.cubicTo(x + w * 0.3, y + h * 0.32, x + w * 0.62, y + h * 0.32, x + w * 0.72, y + h * 0.43)
            path.lineTo(x + w * 0.88, y + h * 0.62)
            path.lineTo(x + w * 0.78, y + h * 0.62)
            path.lineTo(x + w * 0.7, y + h * 0.72)
            path.lineTo(x + w * 0.28, y + h * 0.72)
            path.lineTo(x + w * 0.2, y + h * 0.62)
            path.closeSubpath()
            painter.drawPath(path)
            painter.drawEllipse(r(0.24, 0.64, 0.14, 0.14))
            painter.drawEllipse(r(0.62, 0.64, 0.14, 0.14))
    elif device_type is DeviceType.MOUSE:
        painter.drawRoundedRect(r(0.31, 0.12, 0.38, 0.76), 12, 12)
        painter.drawLine(QPointF(x + w * 0.5, y + h * 0.14), QPointF(x + w * 0.5, y + h * 0.42))
        painter.drawArc(r(0.38, 0.2, 0.24, 0.26), 0, 180 * 16)
    elif device_type is DeviceType.KEYBOARD:
        painter.drawRoundedRect(r(0.1, 0.3, 0.8, 0.4), 6, 6)
        for row, count in ((0.4, 4), (0.52, 5), (0.62, 4)):
            for index in range(count):
                cx = x + w * (0.2 + index * (0.6 / max(1, count - 1)))
                painter.drawPoint(QPointF(cx, y + h * row))
    elif device_type is DeviceType.GAMEPAD:
        path = QPainterPath()
        path.moveTo(x + w * 0.2, y + h * 0.36)
        path.cubicTo(x + w * 0.38, y + h * 0.24, x + w * 0.62, y + h * 0.24, x + w * 0.8, y + h * 0.36)
        path.cubicTo(x + w * 0.92, y + h * 0.48, x + w * 0.82, y + h * 0.76, x + w * 0.7, y + h * 0.76)
        path.cubicTo(x + w * 0.6, y + h * 0.76, x + w * 0.58, y + h * 0.64, x + w * 0.5, y + h * 0.64)
        path.cubicTo(x + w * 0.42, y + h * 0.64, x + w * 0.4, y + h * 0.76, x + w * 0.3, y + h * 0.76)
        path.cubicTo(x + w * 0.18, y + h * 0.76, x + w * 0.08, y + h * 0.48, x + w * 0.2, y + h * 0.36)
        painter.drawPath(path)
        painter.drawLine(QPointF(x + w * 0.3, y + h * 0.44), QPointF(x + w * 0.3, y + h * 0.56))
        painter.drawLine(QPointF(x + w * 0.24, y + h * 0.5), QPointF(x + w * 0.36, y + h * 0.5))
        painter.drawEllipse(r(0.63, 0.43, 0.08, 0.08))
        painter.drawEllipse(r(0.71, 0.52, 0.08, 0.08))
    elif device_type is DeviceType.WEARABLE:
        painter.drawRoundedRect(r(0.3, 0.3, 0.4, 0.4), 10, 10)
        painter.drawRoundedRect(r(0.4, 0.1, 0.2, 0.2), 5, 5)
        painter.drawRoundedRect(r(0.4, 0.7, 0.2, 0.2), 5, 5)
        painter.drawLine(QPointF(x + w * 0.5, y + h * 0.42), QPointF(x + w * 0.5, y + h * 0.52))
        painter.drawLine(QPointF(x + w * 0.5, y + h * 0.52), QPointF(x + w * 0.58, y + h * 0.56))
    elif device_type is DeviceType.PHONE:
        painter.drawRoundedRect(r(0.3, 0.12, 0.4, 0.76), 7, 7)
        painter.drawLine(QPointF(x + w * 0.44, y + h * 0.2), QPointF(x + w * 0.56, y + h * 0.2))
        painter.drawEllipse(r(0.46, 0.79, 0.08, 0.03))
    else:
        draw_bluetooth_rune(painter, rect.adjusted(4, 4, -4, -4), color, width)
    painter.restore()


def device_type_icon(kind: Optional[DeviceType]) -> QIcon:
    """Compact versions of the device glyphs for the type picker."""
    image = QPixmap(40, 40)
    image.setDevicePixelRatio(2)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    if kind is None:
        painter.setPen(_pen(QColor(color("accent")), 1.6))
        for x in (3, 11.5):
            for y in (3, 11.5):
                painter.drawRoundedRect(QRectF(x, y, 5.5, 5.5), 1.6, 1.6)
    else:
        ink = QColor(kind.accent)
        draw_device_glyph(painter, QRectF(0, 0, 20, 20), kind, ink if dark() else ink.darker(155), 1.6)
    painter.end()
    return QIcon(image)


class DeviceGlyph(QWidget):
    def __init__(self, device_type: DeviceType = DeviceType.UNKNOWN, size: int = 40, parent=None) -> None:
        super().__init__(parent)
        self.device_type = device_type
        self._size = size
        self.setFixedSize(size, size)

    def set_device_type(self, device_type: DeviceType) -> None:
        if device_type is not self.device_type:
            self.device_type = device_type
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(5, 5, self.width() - 10, self.height() - 10)
        color = QColor(self.device_type.accent)
        if not dark():
            color = color.darker(152)
        glow = QColor(color)
        glow.setAlpha(38 if dark() else 24)
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 13, 13)
        draw_device_glyph(painter, rect, self.device_type, color, max(1.8, self.width() / 26.0))


def make_app_icon(size: int = 128) -> QPixmap:
    """Draw the same curved blue tile at Dock, taskbar and toolbar sizes."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(4, 4, 92, 92), 23, 23)
    p.setClipPath(tile)
    ocean = QLinearGradient(12, 0, 65, 100)
    for at, shade in ((0, "#69edff"), (.32, "#058fff"), (.72, "#1740d3"), (1, "#201878")):
        ocean.setColorAt(at, QColor(shade))
    p.fillPath(tile, ocean)
    # A second curved plane catches the light under the radio mark.
    wave = QPainterPath(QPointF(0, 65))
    wave.cubicTo(37, 89, 63, 19, 103, 30)
    wave.lineTo(104, 110)
    wave.lineTo(-5, 110)
    wave.closeSubpath()
    sheen = QLinearGradient(51, 34, 68, 102)
    sheen.setColorAt(0, QColor(166, 241, 255, 200))
    sheen.setColorAt(.35, QColor(34, 164, 255, 180))
    sheen.setColorAt(1, QColor(56, 30, 228, 121))
    p.fillPath(wave, sheen)
    p.setPen(_pen(QColor(218, 253, 255, 108), 1.1))
    p.drawPath(wave)
    p.setPen(_pen(QColor(237, 254, 255, 180), 1.8))
    p.drawPath(tile)
    p.setClipPath(tile)
    for dx, dy, shade, width in ((0, 2, QColor(5, 40, 153, 105), 8),
                                 (0, 0, QColor("#ffffff"), 6.2)):
        p.setPen(_pen(shade, width))
        p.drawPolyline(QPolygonF([QPointF(x+dx,y+dy) for x,y in (
            (30, 32), (66, 66), (49, 82), (49, 18), (66, 34), (30, 68)
        )]))
    p.setPen(_pen(QColor("#a6ffff"), 3.7))
    p.drawArc(QRectF(25, 20, 55, 60), -24*16, 48*16)
    p.end()
    return pixmap
