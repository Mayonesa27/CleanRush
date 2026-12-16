"""Ajustes persistentes de la aplicación."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .locations import Location, custom_location

THEMES = ("dark", "light", "system")
MODES = ("recycle", "permanent")


def config_directory() -> Path:
    """Carpeta de configuración del usuario."""
    base = os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME")
    if base:
        return Path(base) / "CleanRush"
    return Path.home() / ".cleanrush"


@dataclass
class AppSettings:
    """Configuración editable por el usuario."""

    theme: str = "dark"
    clean_mode: str = "recycle"
    confirm_before_clean: bool = True
    min_age_hours: float = 0.0
    include_risky: bool = False
    disabled_locations: list[str] = field(default_factory=list)
    custom_locations: list[dict] = field(default_factory=list)
    history_limit: int = 50
    defaults_version: int = 0

    def normalised(self) -> "AppSettings":
        """Devuelve una copia con los valores dentro de rangos válidos."""
        return AppSettings(
            theme=self.theme if self.theme in THEMES else "dark",
            clean_mode=self.clean_mode if self.clean_mode in MODES else "recycle",
            confirm_before_clean=bool(self.confirm_before_clean),
            min_age_hours=min(max(float(self.min_age_hours or 0.0), 0.0), 24 * 365),
            include_risky=bool(self.include_risky),
            disabled_locations=[str(key) for key in self.disabled_locations if key],
            custom_locations=[item for item in self.custom_locations if isinstance(item, dict)],
            history_limit=int(min(max(int(self.history_limit or 50), 5), 500)),
            defaults_version=int(min(max(int(self.defaults_version or 0), 0), 1000)),
        )

    def extra_locations(self) -> list[Location]:
        """Ubicaciones personalizadas listas para usar."""
        extra: list[Location] = []
        for item in self.custom_locations:
            path = str(item.get("path", "")).strip()
            if not path or not Path(path).is_dir():
                continue
            name = str(item.get("name", "")).strip()
            recursive = bool(item.get("recursive", True))
            extra.append(custom_location(name, path, recursive=recursive))
        return extra

    def to_dict(self) -> dict:
        return asdict(self)


class SettingsStore:
    """Lectura y escritura del archivo de ajustes."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config_directory() / "settings.json")

    def load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self._quarantine()
            return AppSettings()
        if not isinstance(raw, dict):
            return AppSettings()
        known = {field_name for field_name in AppSettings.__dataclass_fields__}
        data = {key: value for key, value in raw.items() if key in known}
        try:
            return AppSettings(**data).normalised()
        except (TypeError, ValueError):
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        settings = settings.normalised()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temporary.replace(self.path)
        except OSError:
            # Nunca se interrumpe la aplicación por no poder guardar ajustes.
            pass

    def _quarantine(self) -> None:
        try:
            self.path.replace(self.path.with_suffix(".invalid"))
        except OSError:
            pass
