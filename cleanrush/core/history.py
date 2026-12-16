"""Historial de limpiezas realizadas."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from .settings import config_directory


@dataclass
class HistoryEntry:
    """Resumen de una limpieza."""

    timestamp: str
    mode: str
    files: int
    size: int
    failed: int
    duration: float
    dry_run: bool = False
    categories: dict[str, int] = field(default_factory=dict)

    @property
    def when(self) -> str:
        try:
            return datetime.fromisoformat(self.timestamp).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            return self.timestamp


class HistoryStore:
    """Archivo JSON con las últimas limpiezas."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config_directory() / "history.json")

    def entries(self) -> list[HistoryEntry]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(raw, list):
            return []
        entries: list[HistoryEntry] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            try:
                entries.append(
                    HistoryEntry(
                        timestamp=str(item.get("timestamp", "")),
                        mode=str(item.get("mode", "recycle")),
                        files=int(item.get("files", 0)),
                        size=int(item.get("size", 0)),
                        failed=int(item.get("failed", 0)),
                        duration=float(item.get("duration", 0.0)),
                        dry_run=bool(item.get("dry_run", False)),
                        categories={
                            str(key): int(value)
                            for key, value in (item.get("categories") or {}).items()
                        },
                    )
                )
            except (TypeError, ValueError):
                continue
        return sorted(entries, key=lambda entry: entry.timestamp, reverse=True)

    def add(self, entry: HistoryEntry, limit: int = 50) -> None:
        entries = self.entries()
        entries.insert(0, entry)
        kept = entries[: max(1, limit)]
        payload = [asdict(item) for item in kept]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temporary.replace(self.path)
        except OSError:
            pass

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass

    def export_csv(self, destination: Path) -> int:
        entries = self.entries()
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle, delimiter=";")
                writer.writerow(
                    ["Fecha", "Modo", "Archivos", "Bytes", "Fallos", "Duración (s)", "Simulación"]
                )
                for entry in entries:
                    writer.writerow(
                        [
                            entry.timestamp,
                            "Papelera" if entry.mode == "recycle" else "Permanente",
                            entry.files,
                            entry.size,
                            entry.failed,
                            f"{entry.duration:.2f}",
                            "sí" if entry.dry_run else "no",
                        ]
                    )
        except OSError:
            return 0
        return len(entries)
