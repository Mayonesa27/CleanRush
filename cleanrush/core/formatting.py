"""Formato legible de tamaños, cantidades y tiempos."""

from __future__ import annotations

_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")


def human_size(size: int | float) -> str:
    """Convierte bytes a una cadena corta y legible."""
    value = float(size)
    if value <= 0:
        return "0 B"
    for index, unit in enumerate(_UNITS):
        if value < 1024 or index == len(_UNITS) - 1:
            if index == 0:
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}".replace(".0 ", " ")
        value /= 1024
    return f"{value:.1f} PB"


def human_count(count: int) -> str:
    """Número con separador de miles español."""
    return f"{count:,}".replace(",", ".")


def human_duration(seconds: float) -> str:
    """Duración en segundos con una décima."""
    if seconds < 1:
        return f"{seconds * 1000:.0f} ms"
    if seconds < 60:
        return f"{seconds:.1f} s"
    minutes = int(seconds // 60)
    return f"{minutes} min {int(seconds % 60)} s"
