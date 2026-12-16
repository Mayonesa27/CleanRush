"""Análisis de las ubicaciones de basura."""

from __future__ import annotations

import fnmatch
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

from . import safety
from .locations import Location
from .models import FileEntry, LocationScan, ScanReport

ProgressHook = Callable[[str, str, int, int], None]
CancelHook = Callable[[], bool]


@dataclass
class ScanOptions:
    """Parámetros del análisis."""

    min_age_hours: float | None = None
    include_risky: bool = False
    max_files_per_location: int = 200_000
    follow_reparse_points: bool = False


def _matches(name: str, patterns: Sequence[str]) -> bool:
    lowered = name.lower()
    return any(fnmatch.fnmatch(lowered, pattern.lower()) for pattern in patterns)


def scan_location(
    location: Location,
    *,
    options: ScanOptions,
    on_progress: ProgressHook | None = None,
    should_cancel: CancelHook | None = None,
) -> LocationScan:
    """Analiza una ubicación y devuelve los archivos candidatos."""
    started = time.perf_counter()
    result = LocationScan(key=location.key, name=location.name, category=location.category)
    min_age_hours = options.min_age_hours
    if min_age_hours is None:
        min_age_hours = location.min_age_hours
    threshold = time.time() - min_age_hours * 3600 if min_age_hours > 0 else 0.0
    patterns = location.patterns
    visited: set[str] = set()

    for root in safety.prune_roots(location.resolved_roots()):
        stack = [str(root)]
        while stack:
            current = stack.pop()
            normalised = os.path.normcase(os.path.realpath(current))
            if normalised in visited:
                continue
            visited.add(normalised)
            try:
                entries = list(os.scandir(current))
            except (PermissionError, OSError):
                result.errors += 1
                continue

            for entry in entries:
                if should_cancel is not None and should_cancel():
                    result.duration = time.perf_counter() - started
                    return result
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if not location.recursive:
                            continue
                        if not options.follow_reparse_points and safety.is_reparse_point(entry.path):
                            continue
                        if safety.is_protected(entry.path):
                            continue
                        stack.append(entry.path)
                        continue

                    if not entry.is_file(follow_symlinks=False):
                        continue
                    if patterns != ("*",) and not _matches(entry.name, patterns):
                        continue
                    info = entry.stat(follow_symlinks=False)
                    if threshold and info.st_mtime > threshold:
                        continue
                    result.files.append(FileEntry(Path(entry.path), info.st_size, info.st_mtime))
                except (PermissionError, OSError):
                    result.errors += 1

                if len(result.files) >= options.max_files_per_location:
                    result.truncated = True
                    break
                if on_progress is not None and len(result.files) % 250 == 0:
                    on_progress(location.key, location.name, result.count, result.total_size)

            if result.truncated:
                break
        if result.truncated:
            break

    result.files.sort(key=lambda item: str(item.path).lower())
    result.duration = time.perf_counter() - started
    if on_progress is not None:
        on_progress(location.key, location.name, result.count, result.total_size)
    return result


def scan(
    locations: Iterable[Location],
    *,
    options: ScanOptions | None = None,
    on_progress: ProgressHook | None = None,
    should_cancel: CancelHook | None = None,
) -> ScanReport:
    """Analiza varias ubicaciones y agrupa el resultado."""
    options = options or ScanOptions()
    report = ScanReport()
    started = time.perf_counter()
    pending = [
        location
        for location in locations
        if not location.risky or options.include_risky
    ]

    for location in pending:
        if should_cancel is not None and should_cancel():
            report.cancelled = True
            break
        if on_progress is not None:
            on_progress(location.key, location.name, 0, 0)
        result = scan_location(
            location,
            options=options,
            on_progress=on_progress,
            should_cancel=should_cancel,
        )
        report.scans.append(result)

    report.duration = time.perf_counter() - started
    return report
