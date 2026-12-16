"""Reglas de seguridad: qué se puede borrar y qué nunca."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


def _env_path(variable: str) -> Path | None:
    value = os.environ.get(variable)
    return Path(value) if value else None


def _critical_trees() -> tuple[Path, ...]:
    """Árboles del sistema en los que CleanRush no debe borrar nunca.

    No se incluye la raíz de Windows: dentro de ella hay ubicaciones legítimas
    (``Windows\\Temp``, ``Windows\\Logs``, ``Windows\\Prefetch``,
    ``SoftwareDistribution\\Download``). Lo que se protege son sus subárboles
    críticos y los directorios de programas instalados.
    """
    trees: list[Path] = []
    system_root = _env_path("SystemRoot")
    if system_root is not None:
        trees.extend(
            system_root / child
            for child in ("System32", "SysWOW64", "WinSxS", "assembly", "Boot", "Fonts", "INF")
        )
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        path = _env_path(variable)
        if path is not None:
            trees.append(path)
    return tuple(trees)


def _critical_roots() -> tuple[Path, ...]:
    """Carpetas que nunca deben borrarse por completo.

    ``%TEMP%`` y ``%LOCALAPPDATA%`` no están aquí: son destinos legítimos de
    limpieza. Que no se pueda borrar la carpeta en sí se garantiza en
    :func:`check_deletable`, que rechaza la raíz de cada ubicación.
    """
    roots: list[Path] = []
    for variable in ("SystemRoot", "USERPROFILE", "ProgramData"):
        path = _env_path(variable)
        if path is not None:
            roots.append(path)
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        drive = Path(f"{letter}:\\")
        try:
            if drive.exists():
                roots.append(drive)
        except OSError:
            pass
    return tuple(roots)


CRITICAL_TREES: tuple[Path, ...] = _critical_trees()
CRITICAL_ROOTS: tuple[Path, ...] = _critical_roots()


def _normalised(path: str | Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def is_within(path: str | Path, root: str | Path) -> bool:
    """True si *path* está dentro de *root* (o es el propio root)."""
    candidate = _normalised(path)
    base = _normalised(root)
    if candidate == base:
        return True
    return candidate.startswith(base.rstrip("\\/") + os.sep)


def is_protected(path: str | Path) -> bool:
    """True si la ruta pertenece a un árbol crítico del sistema o es una raíz crítica."""
    candidate = _normalised(path)
    for root in CRITICAL_ROOTS:
        if candidate == _normalised(root):
            return True
    for tree in CRITICAL_TREES:
        if is_within(candidate, tree):
            return True
    return False


def is_reparse_point(path: str | Path) -> bool:
    """Detecta enlaces simbólicos y uniones del sistema de archivos."""
    try:
        stat = os.lstat(path)
    except OSError:
        return False
    attributes = getattr(stat, "st_file_attributes", 0)
    file_attribute_reparse = getattr(os.stat_result, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(attributes & file_attribute_reparse) or os.path.islink(path)


def check_deletable(path: str | Path, allowed_roots: Iterable[str | Path]) -> tuple[bool, str]:
    """Comprueba si un archivo concreto se puede borrar.

    Devuelve ``(True, "")`` si es seguro, o ``(False, motivo)``.
    """
    target = Path(path)
    if not allowed_roots:
        return False, "No hay ubicaciones autorizadas."
    if not any(is_within(target, root) for root in allowed_roots):
        return False, "La ruta queda fuera de las ubicaciones autorizadas."
    if any(_normalised(target) == _normalised(root) for root in allowed_roots):
        return False, "No se puede borrar la carpeta raíz de una ubicación."
    if is_protected(target):
        return False, "La ruta pertenece a una zona protegida del sistema."
    if is_reparse_point(target):
        return False, "Es un enlace o unión; no se sigue por seguridad."
    try:
        if not target.is_file():
            return False, "No es un archivo."
    except OSError as exc:
        return False, f"No se pudo comprobar el archivo: {exc}"
    return True, ""


def prune_roots(roots: Iterable[str | Path]) -> list[Path]:
    """Descarta raíces inexistentes o protegidas (defensa en profundidad)."""
    valid: list[Path] = []
    for root in roots:
        path = Path(root)
        if not path.exists() or is_protected(path):
            continue
        valid.append(path)
    return valid
