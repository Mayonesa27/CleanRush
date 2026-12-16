"""Catálogo de ubicaciones que puede analizar CleanRush."""

from __future__ import annotations

import glob
import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Location:
    """Una ubicación de basura conocida.

    ``roots`` son plantillas de ruta que admiten variables de entorno
    (``%TEMP%``) y comodines de un solo nivel (``*``), por ejemplo para cubrir
    todos los perfiles de un navegador.
    """

    key: str
    name: str
    description: str
    category: str
    roots: tuple[str, ...]
    patterns: tuple[str, ...] = ("*",)
    recursive: bool = True
    risky: bool = False
    default_enabled: bool = True
    min_age_hours: float = 0.0
    note: str = ""
    extra: dict[str, object] = field(default_factory=dict)

    def resolved_roots(self) -> list[Path]:
        """Rutas reales que existen en este equipo."""
        found: list[Path] = []
        seen: set[str] = set()
        for template in self.roots:
            expanded = os.path.expandvars(template)
            if "%" in expanded:
                # Variable de entorno no definida en este equipo.
                continue
            matches = glob.glob(expanded) or ([expanded] if os.path.exists(expanded) else [])
            for match in matches:
                path = Path(match)
                normalised = os.path.normcase(os.path.abspath(path))
                if normalised in seen or not path.is_dir():
                    continue
                seen.add(normalised)
                found.append(path)
        return found

    @property
    def root_count(self) -> int:
        return len(self.resolved_roots())


CATALOG: tuple[Location, ...] = (
    # ---------------------------------------------------------------- sistema
    Location(
        key="system-temp",
        name="Temporales del sistema",
        description="Archivos temporales creados por Windows y por instaladores.",
        category="Sistema",
        roots=("%SystemRoot%\\Temp",),
    ),
    Location(
        key="windows-update",
        name="Caché de Windows Update",
        description="Descargas de actualizaciones ya instaladas.",
        category="Sistema",
        roots=("%SystemRoot%\\SoftwareDistribution\\Download",),
    ),
    Location(
        key="cbs-logs",
        name="Registros de instalación",
        description="Registros de mantenimiento de componentes de Windows.",
        category="Sistema",
        roots=("%SystemRoot%\\Logs\\CBS",),
        patterns=("*.log", "*.cab", "*.txt", "*.evtx"),
        min_age_hours=24,
    ),
    Location(
        key="wer-reports",
        name="Informes de errores",
        description="Volcados y notificaciones de errores de aplicaciones.",
        category="Sistema",
        roots=(
            "%ProgramData%\\Microsoft\\Windows\\WER",
            "%LOCALAPPDATA%\\Microsoft\\Windows\\WER",
        ),
        patterns=("*.wer", "*.dmp", "*.hdmp", "*.txt"),
        default_enabled=False,
    ),
    Location(
        key="prefetch",
        name="Datos de Prefetch",
        description="Aceleradores de arranque; se regeneran solos.",
        category="Sistema",
        roots=("%SystemRoot%\\Prefetch",),
        patterns=("*.pf",),
        recursive=False,
        risky=True,
        default_enabled=False,
        note="Borrar Prefetch puede ralentizar el primer arranque de los programas.",
    ),
    Location(
        key="delivery-optimization",
        name="Optimización de entrega",
        description="Caché de actualizaciones compartidas entre equipos.",
        category="Sistema",
        roots=(
            "%SystemRoot%\\ServiceProfiles\\NetworkService\\AppData\\Local\\Microsoft\\Windows\\DeliveryOptimization\\Cache",
        ),
        risky=True,
        default_enabled=False,
    ),
    # ----------------------------------------------------------------- usuario
    Location(
        key="user-temp",
        name="Temporales del usuario",
        description="Archivos temporales de tus programas.",
        category="Usuario",
        roots=("%TEMP%", "%TMP%"),
    ),
    Location(
        key="thumbnails",
        name="Caché de miniaturas",
        description="Miniaturas de imágenes y vídeos del Explorador.",
        category="Usuario",
        roots=("%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer",),
        patterns=("thumbcache_*.db", "iconcache_*.db"),
        recursive=False,
        default_enabled=False,
    ),
    Location(
        key="internet-cache",
        name="Caché de Internet",
        description="Contenido temporal de Internet Explorer y aplicaciones.",
        category="Usuario",
        roots=("%LOCALAPPDATA%\\Microsoft\\Windows\\INetCache",),
        default_enabled=False,
    ),
    Location(
        key="crash-dumps",
        name="Volcados de fallos",
        description="Volcados de memoria de programas que se cerraron mal.",
        category="Usuario",
        roots=("%LOCALAPPDATA%\\CrashDumps",),
        patterns=("*.dmp", "*.mdmp"),
        default_enabled=False,
    ),
    Location(
        key="dx-cache",
        name="Caché de DirectX",
        description="Caché de shaders de DirectX; se regenera al usar juegos.",
        category="Usuario",
        roots=("%LOCALAPPDATA%\\D3DSCache",),
        default_enabled=False,
    ),
    Location(
        key="recent-files",
        name="Accesos recientes",
        description="Accesos directos de la lista de recientes.",
        category="Usuario",
        roots=("%APPDATA%\\Microsoft\\Windows\\Recent",),
        patterns=("*.lnk",),
        recursive=False,
        default_enabled=False,
    ),
    # ------------------------------------------------------------- navegadores
    Location(
        key="chrome-cache",
        name="Google Chrome",
        description="Caché, caché de código y caché de GPU de todos los perfiles.",
        category="Navegadores",
        roots=(
            "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\Cache",
            "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\Code Cache",
            "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\GPUCache",
        ),
        default_enabled=False,
    ),
    Location(
        key="edge-cache",
        name="Microsoft Edge",
        description="Caché, caché de código y caché de GPU de todos los perfiles.",
        category="Navegadores",
        roots=(
            "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\Cache",
            "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\Code Cache",
            "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\GPUCache",
        ),
        default_enabled=False,
    ),
    Location(
        key="firefox-cache",
        name="Mozilla Firefox",
        description="Caché de todos los perfiles de Firefox.",
        category="Navegadores",
        roots=("%LOCALAPPDATA%\\Mozilla\\Firefox\\Profiles\\*\\cache2",),
        default_enabled=False,
    ),
    Location(
        key="brave-cache",
        name="Brave",
        description="Caché de los perfiles de Brave.",
        category="Navegadores",
        roots=(
            "%LOCALAPPDATA%\\BraveSoftware\\Brave-Browser\\User Data\\*\\Cache",
            "%LOCALAPPDATA%\\BraveSoftware\\Brave-Browser\\User Data\\*\\Code Cache",
        ),
        default_enabled=False,
    ),
    Location(
        key="opera-cache",
        name="Opera",
        description="Caché del perfil de Opera.",
        category="Navegadores",
        roots=("%LOCALAPPDATA%\\Opera Software\\Opera Stable\\Cache",),
        default_enabled=False,
    ),
    # --------------------------------------------------------------- desarrollo
    Location(
        key="pip-cache",
        name="Caché de pip",
        description="Paquetes descargados por pip que ya están instalados.",
        category="Desarrollo",
        roots=("%LOCALAPPDATA%\\pip\\cache",),
        default_enabled=False,
    ),
    Location(
        key="npm-cache",
        name="Caché de npm",
        description="Paquetes descargados por npm.",
        category="Desarrollo",
        roots=("%LOCALAPPDATA%\\npm-cache",),
        default_enabled=False,
    ),
    Location(
        key="yarn-cache",
        name="Caché de Yarn",
        description="Paquetes descargados por Yarn.",
        category="Desarrollo",
        roots=("%LOCALAPPDATA%\\Yarn\\Cache",),
        default_enabled=False,
    ),
    Location(
        key="nuget-cache",
        name="Caché de NuGet",
        description="Paquetes descargados por NuGet.",
        category="Desarrollo",
        roots=("%LOCALAPPDATA%\\NuGet\\v3-cache",),
        default_enabled=False,
    ),
    Location(
        key="gradle-cache",
        name="Caché de Gradle",
        description="Dependencias de Gradle; se vuelven a descargar al compilar.",
        category="Desarrollo",
        roots=("%USERPROFILE%\\.gradle\\caches",),
        risky=True,
        default_enabled=False,
        note="La siguiente compilación tardará más porque volverá a descargar dependencias.",
    ),
)

CATEGORIES: tuple[str, ...] = tuple(dict.fromkeys(location.category for location in CATALOG))

BY_KEY: dict[str, Location] = {location.key: location for location in CATALOG}


def custom_location(name: str, path: str, *, recursive: bool = True) -> Location:
    """Crea una ubicación definida por el usuario.

    La clave se deriva de la ruta con un hash estable: así la misma carpeta
    conserva su identificador entre ejecuciones y los ajustes guardados siguen
    siendo válidos.
    """
    normalised = os.path.normcase(os.path.abspath(path))
    fingerprint = hashlib.sha1(normalised.encode("utf-8")).hexdigest()[:10]
    return Location(
        key=f"custom-{fingerprint}",
        name=name or Path(path).name or "Carpeta personalizada",
        description=f"Carpeta añadida por el usuario: {path}",
        category="Personalizado",
        roots=(path,),
        recursive=recursive,
        default_enabled=False,
        note="Al limpiar se elimina todo su contenido, no solo archivos temporales.",
    )


def all_locations(extra: Sequence[Location] = ()) -> list[Location]:
    """Catálogo completo más las ubicaciones del usuario."""
    return [*CATALOG, *extra]


def by_key(key: str, extra: Sequence[Location] = ()) -> Location | None:
    for location in (*CATALOG, *extra):
        if location.key == key:
            return location
    return None


def grouped(locations: Sequence[Location]) -> dict[str, list[Location]]:
    """Agrupa ubicaciones por categoría conservando el orden."""
    groups: dict[str, list[Location]] = {}
    for location in locations:
        groups.setdefault(location.category, []).append(location)
    return groups
