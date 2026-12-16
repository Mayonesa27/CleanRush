"""Recursos gráficos de la aplicación."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPen, QPixmap

from ..core.settings import config_directory
from .icons import sparkle_path

_ICON_SIZE = 16


def _asset(name: str) -> Path | None:
    """Busca un recurso junto al código o dentro del ejecutable de PyInstaller."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    candidates = [
        base / "assets" / name,
        base / name,
        Path(__file__).resolve().parents[2] / "assets" / name,
        Path.cwd() / "assets" / name,
        Path.cwd() / name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def checkmark_icon() -> Path | None:
    """Crea (una sola vez) la marca de las casillas y devuelve su ruta."""
    directory = config_directory() / "ui"
    target = directory / "check-2.1.png"
    if target.is_file() and target.stat().st_size > 0:
        return target

    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None

    pixmap = QPixmap(_ICON_SIZE, _ICON_SIZE)
    if pixmap.isNull():
        return None
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor("#ffffff"))
    pen.setWidthF(2.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(
        [QPointF(3.5, 8.5), QPointF(6.4, 11.6), QPointF(12.5, 4.4)]
    )
    painter.end()

    if pixmap.save(str(target), "PNG"):
        return target
    return None


def _generated_pixmap(size: int = 64) -> QPixmap:
    """Logotipo dibujado: cuadro redondeado con degradado cálido y estrella."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    gradient = QLinearGradient(0, 0, size, size)
    gradient.setColorAt(0.0, QColor("#ffb072"))
    gradient.setColorAt(1.0, QColor("#ef5f16"))
    painter.setBrush(QBrush(gradient))
    painter.setPen(Qt.PenStyle.NoPen)
    radius = size * 0.27
    painter.drawRoundedRect(QRectF(0.6, 0.6, size - 1.2, size - 1.2), radius, radius)

    painter.scale(size / 30.0, size / 30.0)
    painter.translate(3.0, 3.0)
    pen = QPen(QColor("#fff8f2"))
    pen.setWidthF(1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(sparkle_path())
    painter.end()
    return pixmap


def _image_pixmap(size: int) -> QPixmap | None:
    """Carga el logotipo del proyecto, centrado y sin deformar."""
    for name in ("imagen2.png", "imagen2.ico", "imagen1.png", "imagen1.ico"):
        path = _asset(name)
        if path is None:
            continue
        source = QPixmap(str(path))
        if source.isNull():
            continue
        scaled = source.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        canvas = QPixmap(size, size)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        painter.drawPixmap(
            (size - scaled.width()) // 2,
            (size - scaled.height()) // 2,
            scaled,
        )
        painter.end()
        return canvas
    return None


def app_pixmap(size: int = 64) -> QPixmap:
    """Logotipo de CleanRush."""
    external = _image_pixmap(size)
    if external is not None:
        return external
    return _generated_pixmap(size)


def app_icon() -> QIcon:
    """Icono de ventana y del ejecutable."""
    for name in ("imagen1.ico", "imagen1.png"):
        path = _asset(name)
        if path is None:
            continue
        icon = QIcon(str(path))
        if not icon.isNull():
            return icon
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        result.addPixmap(_generated_pixmap(size))
    return result
