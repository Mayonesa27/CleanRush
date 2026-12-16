"""Estructuras de datos compartidas por el núcleo."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class FileEntry:
    """Archivo candidato a limpieza."""

    path: Path
    size: int
    modified: float


@dataclass
class LocationScan:
    """Resultado del análisis de una ubicación."""

    key: str
    name: str
    category: str
    files: list[FileEntry] = field(default_factory=list)
    errors: int = 0
    truncated: bool = False
    duration: float = 0.0

    @property
    def count(self) -> int:
        return len(self.files)

    @property
    def total_size(self) -> int:
        return sum(entry.size for entry in self.files)

    def largest(self, limit: int = 20) -> list[FileEntry]:
        return sorted(self.files, key=lambda entry: entry.size, reverse=True)[:limit]


@dataclass
class ScanReport:
    """Conjunto de resultados de un análisis."""

    scans: list[LocationScan] = field(default_factory=list)
    cancelled: bool = False
    duration: float = 0.0

    @property
    def total_files(self) -> int:
        return sum(scan.count for scan in self.scans)

    @property
    def total_size(self) -> int:
        return sum(scan.total_size for scan in self.scans)

    @property
    def errors(self) -> int:
        return sum(scan.errors for scan in self.scans)

    def scan_for(self, key: str) -> LocationScan | None:
        for scan in self.scans:
            if scan.key == key:
                return scan
        return None

    def by_category(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for scan in self.scans:
            totals[scan.category] = totals.get(scan.category, 0) + scan.total_size
        return totals


@dataclass(frozen=True)
class DeletionResult:
    """Resultado de intentar eliminar un archivo."""

    path: Path
    size: int
    ok: bool
    error: str | None = None


@dataclass
class CleanReport:
    """Resultado completo de una limpieza."""

    results: list[DeletionResult] = field(default_factory=list)
    mode: str = "recycle"
    dry_run: bool = False
    cancelled: bool = False
    duration: float = 0.0

    @property
    def succeeded(self) -> int:
        """Archivos que se pudieron tratar (borrados o simulados)."""
        return sum(1 for result in self.results if result.ok)

    @property
    def failed(self) -> int:
        return sum(1 for result in self.results if not result.ok)

    @property
    def deleted(self) -> int:
        """Archivos realmente borrados (0 en modo simulación)."""
        return 0 if self.dry_run else self.succeeded

    @property
    def freed(self) -> int:
        """Bytes realmente liberados (0 en modo simulación)."""
        if self.dry_run:
            return 0
        return sum(result.size for result in self.results if result.ok)

    @property
    def would_free(self) -> int:
        """Bytes que se liberarían, se haya borrado o no."""
        return sum(result.size for result in self.results if result.ok)

    def failures(self, limit: int = 10) -> list[DeletionResult]:
        return [result for result in self.results if not result.ok][:limit]
