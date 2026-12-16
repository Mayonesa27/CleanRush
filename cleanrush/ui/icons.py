"""Iconos vectoriales dibujados con QPainter.

No se usan archivos de imagen: cada icono se traza sobre una rejilla de 24x24 y
se convierte en un QIcon del color pedido. Así el mismo icono sirve para el
tema oscuro, el claro y los estados activo/inactivo sin duplicar recursos.
"""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_CACHE: dict[tuple[str, str, int], QIcon] = {}


def sparkle_path() -> QPainterPath:
    """Estrella de cuatro puntas usada como símbolo de la aplicación."""
    path = QPainterPath()
    path.moveTo(12.0, 2.6)
    path.cubicTo(13.1, 8.1, 15.9, 10.9, 21.4, 12.0)
    path.cubicTo(15.9, 13.1, 13.1, 15.9, 12.0, 21.4)
    path.cubicTo(10.9, 15.9, 8.1, 13.1, 2.6, 12.0)
    path.cubicTo(8.1, 10.9, 10.9, 8.1, 12.0, 2.6)
    return path


def icon(name: str, color: str, size: int = 18) -> QIcon:
    """Devuelve el icono *name* del color indicado (con caché)."""
    key = (name, color, size)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color))
    pen.setWidthF(1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.scale(size / 24.0, size / 24.0)

    if name == "spark":
        painter.drawPath(sparkle_path())
    elif name == "grid":
        for x, y in ((3.4, 3.4), (13.6, 3.4), (3.4, 13.6), (13.6, 13.6)):
            painter.drawRoundedRect(QRectF(x, y, 7.0, 7.0), 2.0, 2.0)
    elif name == "clock":
        painter.drawEllipse(QRectF(3.6, 3.6, 16.8, 16.8))
        painter.drawLine(QPointF(12, 7.4), QPointF(12, 12.6))
        painter.drawLine(QPointF(12, 12.6), QPointF(15.8, 14.6))
    elif name == "sliders":
        for y, knob in ((6.6, 9.2), (12.0, 15.4), (17.4, 10.6)):
            painter.drawLine(QPointF(3, y), QPointF(21, y))
            painter.drawEllipse(QPointF(knob, y), 2.1, 2.1)
    elif name == "play":
        path = QPainterPath()
        path.moveTo(8.0, 5.2)
        path.lineTo(19.0, 12.0)
        path.lineTo(8.0, 18.8)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "stop":
        painter.drawRoundedRect(QRectF(6.6, 6.6, 10.8, 10.8), 2.6, 2.6)
    elif name == "trash":
        painter.drawLine(QPointF(3.6, 6.6), QPointF(20.4, 6.6))
        painter.drawLine(QPointF(9.4, 3.6), QPointF(14.6, 3.6))
        painter.drawLine(QPointF(9.4, 3.6), QPointF(9.4, 6.6))
        painter.drawLine(QPointF(14.6, 3.6), QPointF(14.6, 6.6))
        path = QPainterPath()
        path.moveTo(6.4, 6.6)
        path.lineTo(7.4, 20.0)
        path.lineTo(16.6, 20.0)
        path.lineTo(17.6, 6.6)
        painter.drawPath(path)
        painter.drawLine(QPointF(10.2, 10.0), QPointF(10.6, 16.8))
        painter.drawLine(QPointF(13.8, 10.0), QPointF(13.4, 16.8))
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(3.2, 8.0)
        path.cubicTo(3.2, 6.9, 4.1, 6.0, 5.2, 6.0)
        path.lineTo(9.2, 6.0)
        path.lineTo(11.2, 8.0)
        path.lineTo(18.8, 8.0)
        path.cubicTo(19.9, 8.0, 20.8, 8.9, 20.8, 10.0)
        path.lineTo(20.8, 18.0)
        path.cubicTo(20.8, 19.1, 19.9, 20.0, 18.8, 20.0)
        path.lineTo(5.2, 20.0)
        path.cubicTo(4.1, 20.0, 3.2, 19.1, 3.2, 18.0)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "refresh":
        painter.drawArc(QRectF(4.0, 4.0, 16.0, 16.0), 40 * 16, 280 * 16)
        path = QPainterPath()
        path.moveTo(15.6, 3.4)
        path.lineTo(20.0, 5.2)
        path.lineTo(16.4, 8.2)
        painter.drawPath(path)
    elif name == "export":
        painter.drawLine(QPointF(12.0, 3.6), QPointF(12.0, 14.8))
        path = QPainterPath()
        path.moveTo(7.8, 10.8)
        path.lineTo(12.0, 15.0)
        path.lineTo(16.2, 10.8)
        painter.drawPath(path)
        path = QPainterPath()
        path.moveTo(4.0, 16.4)
        path.lineTo(4.0, 18.4)
        path.cubicTo(4.0, 19.5, 4.9, 20.4, 6.0, 20.4)
        path.lineTo(18.0, 20.4)
        path.cubicTo(19.1, 20.4, 20.0, 19.5, 20.0, 18.4)
        path.lineTo(20.0, 16.4)
        painter.drawPath(path)
    elif name == "info":
        painter.drawEllipse(QRectF(3.8, 3.8, 16.4, 16.4))
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(12.0, 8.4), 1.0, 1.0)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPointF(12.0, 11.4), QPointF(12.0, 16.2))
    elif name == "chevron":
        path = QPainterPath()
        path.moveTo(9.0, 5.6)
        path.lineTo(15.4, 12.0)
        path.lineTo(9.0, 18.4)
        painter.drawPath(path)
    elif name == "disk":
        painter.drawRoundedRect(QRectF(3.2, 5.2, 17.6, 13.6), 3.0, 3.0)
        painter.drawLine(QPointF(6.4, 15.0), QPointF(11.4, 15.0))
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(17.0, 15.0), 1.1, 1.1)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPointF(3.2, 9.2), QPointF(20.8, 9.2))
    elif name == "usb":
        painter.drawRoundedRect(QRectF(9.4, 3.0, 5.2, 6.2), 1.4, 1.4)
        painter.drawLine(QPointF(12.0, 9.2), QPointF(12.0, 16.4))
        painter.drawLine(QPointF(12.0, 10.4), QPointF(7.4, 7.6))
        painter.drawLine(QPointF(7.4, 7.6), QPointF(7.4, 5.8))
        painter.drawLine(QPointF(12.0, 13.2), QPointF(16.6, 10.4))
        painter.drawLine(QPointF(16.6, 10.4), QPointF(16.6, 8.8))
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(12.0, 18.6), 1.9, 1.9)
        painter.setBrush(Qt.BrushStyle.NoBrush)
    elif name == "shield":
        path = QPainterPath()
        path.moveTo(12.0, 3.0)
        path.lineTo(19.0, 5.8)
        path.lineTo(19.0, 11.6)
        path.cubicTo(19.0, 16.2, 16.0, 19.4, 12.0, 21.0)
        path.cubicTo(8.0, 19.4, 5.0, 16.2, 5.0, 11.6)
        path.lineTo(5.0, 5.8)
        path.closeSubpath()
        painter.drawPath(path)
        path = QPainterPath()
        path.moveTo(8.8, 12.0)
        path.lineTo(11.2, 14.4)
        path.lineTo(15.4, 9.6)
        painter.drawPath(path)
    elif name == "bolt":
        path = QPainterPath()
        path.moveTo(13.4, 2.6)
        path.lineTo(6.0, 13.2)
        path.lineTo(11.2, 13.2)
        path.lineTo(10.4, 21.4)
        path.lineTo(18.2, 10.4)
        path.lineTo(12.8, 10.4)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "close":
        painter.drawLine(QPointF(6.0, 6.0), QPointF(18.0, 18.0))
        painter.drawLine(QPointF(18.0, 6.0), QPointF(6.0, 18.0))
    else:  # icono de reserva
        painter.drawEllipse(QRectF(5.0, 5.0, 14.0, 14.0))

    painter.end()
    result = QIcon(pixmap)
    _CACHE[key] = result
    return result
