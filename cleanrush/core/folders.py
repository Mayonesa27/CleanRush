"""Mapa de uso: cuánto ocupa cada carpeta de una ruta.

Solo lee tamaños; no borra ni modifica nada. El recorrido es iterativo, no sigue
enlaces ni uniones (para no salir de la ruta elegida ni contar dos veces) y se puede
cancelar en cualquier momento. Un fallo de permisos en una carpeta se cuenta como
aviso y el análisis continúa con las demás.
"""

from __future__ import annotations

import os
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .formatting import human_size

ProgressCallback = Callable[[str, int, int], None]
CancelCheck = Callable[[], bool]

_UPDATE_EVERY = 150
_UPDATE_SECONDS = 0.35


@dataclass(frozen=True)
class FolderEntry:
    """Una carpeta de primer nivel con lo que ocupa por dentro."""

    path: str
    name: str
    size: int
    files: int


@dataclass(frozen=True)
class FolderScan:
    """Resultado de medir una ruta."""

    root: str
    folders: tuple[FolderEntry, ...] = ()
    loose_files: int = 0
    loose_size: int = 0
    total_size: int = 0
    total_files: int = 0
    errors: int = 0
    skipped_links: int = 0
    cancelled: bool = False
    duration: float = 0.0

    @property
    def folder_count(self) -> int:
        return len(self.folders)

    def share(self, entry: FolderEntry) -> float:
        """Porcentaje del total que ocupa una carpeta."""
        return (entry.size / self.total_size * 100.0) if self.total_size else 0.0

    def summary(self) -> str:
        text = (
            f"{human_size(self.total_size)} en {self.folder_count} carpetas "
            f"y {human_size(self.loose_size)} en archivos sueltos"
        )
        if self.errors:
            text += f" · {self.errors} carpetas sin permiso"
        if self.skipped_links:
            text += f" · {self.skipped_links} enlaces omitidos"
        if self.cancelled:
            text += " · análisis cancelado, resultados parciales"
        return text


def _is_reparse(entry: os.DirEntry) -> bool:
    """Detecta enlaces simbólicos, uniones y puntos de unión de Windows."""
    try:
        info = entry.stat(follow_symlinks=False)
    except OSError:
        return False
    attributes = getattr(info, "st_file_attributes", 0)
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(flag and attributes & flag)


def _measure(
    folder: Path,
    should_cancel: CancelCheck | None,
    on_progress: ProgressCallback | None,
    name: str,
) -> tuple[int, int, int, int, bool]:
    """Suma tamaños y archivos de *folder* sin seguir enlaces.

    Devuelve (tamaño, archivos, errores, enlaces omitidos, cancelado).
    """
    total_size = 0
    total_files = 0
    errors = 0
    skipped = 0
    stack = [folder]
    counter = 0
    last_update = time.perf_counter()

    while stack:
        if should_cancel is not None and should_cancel():
            return total_size, total_files, errors, skipped, True
        current = stack.pop()
        try:
            with os.scandir(current) as iterator:
                entries = list(iterator)
        except OSError:
            errors += 1
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    if _is_reparse(entry):
                        skipped += 1
                        continue
                    stack.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    total_size += entry.stat(follow_symlinks=False).st_size
                    total_files += 1
            except OSError:
                errors += 1
                continue

            counter += 1
            if on_progress is not None and (
                counter % _UPDATE_EVERY == 0
                or time.perf_counter() - last_update >= _UPDATE_SECONDS
            ):
                on_progress(name, total_files, total_size)
                last_update = time.perf_counter()

    return total_size, total_files, errors, skipped, False


def scan_folders(
    root: str | Path,
    *,
    should_cancel: CancelCheck | None = None,
    on_progress: ProgressCallback | None = None,
) -> FolderScan:
    """Mide las carpetas de primer nivel de *root* y los archivos sueltos.

    Lanza ValueError si la ruta no existe o no es una carpeta. Nunca borra ni abre
    archivos: solo recorre nombres y tamaños.
    """
    started = time.perf_counter()
    base = Path(root)
    if not base.exists():
        raise ValueError(f"La ruta no existe: {base}")
    if not base.is_dir():
        raise ValueError(f"La ruta no es una carpeta: {base}")

    if on_progress is not None:
        on_progress(base.name or str(base), 0, 0)

    folders: list[FolderEntry] = []
    loose_files = 0
    loose_size = 0
    total_files = 0
    errors = 0
    skipped = 0
    cancelled = False

    try:
        entries = list(os.scandir(base))
    except OSError as exc:
        raise ValueError(f"No se pudo leer la carpeta: {exc}") from exc

    for entry in entries:
        if should_cancel is not None and should_cancel():
            cancelled = True
            break
        try:
            if entry.is_dir(follow_symlinks=False):
                if _is_reparse(entry):
                    skipped += 1
                    continue
                name = entry.name
                size, files, inner_errors, inner_skipped, inner_cancelled = _measure(
                    Path(entry.path), should_cancel, on_progress, name
                )
                errors += inner_errors
                skipped += inner_skipped
                if on_progress is not None and not inner_cancelled:
                    on_progress(name, files, size)
                folders.append(
                    FolderEntry(
                        path=str(Path(entry.path)),
                        name=name,
                        size=size,
                        files=files,
                    )
                )
                total_files += files
                if inner_cancelled:
                    cancelled = True
                    break
            elif entry.is_file(follow_symlinks=False):
                loose_size += entry.stat(follow_symlinks=False).st_size
                loose_files += 1
        except OSError:
            errors += 1

    folders.sort(key=lambda item: item.size, reverse=True)
    total_size = sum(item.size for item in folders) + loose_size
    total_files += loose_files
    duration = time.perf_counter() - started

    return FolderScan(
        root=str(base),
        folders=tuple(folders),
        loose_files=loose_files,
        loose_size=loose_size,
        total_size=total_size,
        total_files=total_files,
        errors=errors,
        skipped_links=skipped,
        cancelled=cancelled,
        duration=duration,
    )
