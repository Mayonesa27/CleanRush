"""Limpieza de archivos con validación de seguridad y modo simulación."""

from __future__ import annotations

import os
import stat
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Sequence

from . import safety, system
from .models import CleanReport, DeletionResult, FileEntry

ProgressHook = Callable[[int, int, str], None]
CancelHook = Callable[[], bool]

SIMULATION = "modo simulación"


@dataclass
class CleanOptions:
    """Parámetros de la limpieza."""

    mode: str = "recycle"  # "recycle" o "permanent"
    dry_run: bool = False
    stop_on_error: bool = False
    clear_readonly: bool = True


def _clear_readonly(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IWRITE)
    except OSError:
        pass


def _delete_permanently(path: Path, clear_readonly: bool) -> None:
    try:
        path.unlink()
    except PermissionError:
        if not clear_readonly:
            raise
        _clear_readonly(path)
        path.unlink()


def delete_entry(
    entry: FileEntry,
    *,
    options: CleanOptions,
    allowed_roots: Sequence[Path],
) -> DeletionResult:
    """Elimina un archivo aplicando las comprobaciones de seguridad."""
    path = entry.path
    if options.dry_run:
        ok, reason = safety.check_deletable(path, allowed_roots)
        return DeletionResult(path, entry.size, ok, None if ok else reason or SIMULATION)

    ok, reason = safety.check_deletable(path, allowed_roots)
    if not ok:
        return DeletionResult(path, entry.size, False, reason or "Ruta no permitida")

    try:
        if options.mode == "recycle":
            if system.send_to_recycle_bin(path):
                return DeletionResult(path, entry.size, True)
            if options.clear_readonly:
                _clear_readonly(path)
                if system.send_to_recycle_bin(path):
                    return DeletionResult(path, entry.size, True)
            return DeletionResult(
                path, entry.size, False, "Windows no pudo moverlo a la papelera"
            )
        _delete_permanently(path, options.clear_readonly)
    except FileNotFoundError:
        return DeletionResult(path, entry.size, False, "El archivo ya no existía")
    except PermissionError as exc:
        return DeletionResult(path, entry.size, False, f"Sin permisos: {exc}")
    except OSError as exc:
        return DeletionResult(path, entry.size, False, f"Error del sistema: {exc}")
    return DeletionResult(path, entry.size, True)


def clean(
    entries: Iterable[FileEntry],
    *,
    options: CleanOptions | None = None,
    allowed_roots: Sequence[Path] | None = None,
    on_progress: ProgressHook | None = None,
    should_cancel: CancelHook | None = None,
) -> CleanReport:
    """Elimina una lista de archivos y devuelve el informe."""
    options = options or CleanOptions()
    roots = list(allowed_roots or [])
    report = CleanReport(mode=options.mode, dry_run=options.dry_run)
    started = time.perf_counter()
    pending = list(entries)

    for index, entry in enumerate(pending, start=1):
        if should_cancel is not None and should_cancel():
            report.cancelled = True
            break
        result = delete_entry(entry, options=options, allowed_roots=roots)
        report.results.append(result)
        if on_progress is not None:
            on_progress(index, len(pending), str(result.path))
        if not result.ok and options.stop_on_error:
            report.cancelled = True
            break

    report.duration = time.perf_counter() - started
    return report


def entries_for_roots(entries: Iterable[FileEntry], allowed_roots: Sequence[Path]) -> list[FileEntry]:
    """Filtra entradas que quedan dentro de las raíces autorizadas."""
    return [
        entry for entry in entries if any(safety.is_within(entry.path, root) for root in allowed_roots)
    ]
