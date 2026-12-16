"""CleanRush — punto de entrada (interfaz gráfica y modo consola)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cleanrush import APP_NAME, __version__  # noqa: E402
from cleanrush.core import cleaner, locations, scanner, settings as settings_mod, system  # noqa: E402
from cleanrush.core.formatting import human_count, human_duration, human_size  # noqa: E402


def _chosen_locations(store: settings_mod.SettingsStore, include_risky: bool, only: str | None):
    settings = store.load()
    extra = settings.extra_locations()
    if only:
        location = locations.by_key(only, extra)
        if location is None:
            print(f"No existe la ubicación «{only}». Usa --list-locations.")
            return []
        return [location]
    disabled = set(settings.disabled_locations)
    chosen = [
        location
        for location in locations.all_locations(extra)
        if location.key not in disabled and (include_risky or not location.risky)
    ]
    return chosen


def cmd_list_locations(store: settings_mod.SettingsStore) -> int:
    settings = store.load()
    extra = settings.extra_locations()
    print(f"{'CLAVE':<22} {'CATEGORÍA':<14} {'UBICACIÓN':<34} RUTAS")
    for location in locations.all_locations(extra):
        roots = location.resolved_roots()
        flags = " (arriesgada)" if location.risky else ""
        print(
            f"{location.key:<22} {location.category:<14} "
            f"{(location.name + flags):<34} {len(roots)}"
        )
    return 0


def cmd_scan(store: settings_mod.SettingsStore, args) -> int:
    chosen = _chosen_locations(store, args.risky, args.location)
    if not chosen:
        return 1
    report = scanner.scan(
        chosen,
        options=scanner.ScanOptions(
            min_age_hours=args.min_age, include_risky=args.risky
        ),
        on_progress=lambda key, name, count, size: print(
            f"  {name}: {human_count(count)} archivos ({human_size(size)})", flush=True
        ),
    )
    if args.json:
        payload = {
            "total_files": report.total_files,
            "total_size": report.total_size,
            "duration": report.duration,
            "locations": [
                {
                    "key": scan.key,
                    "name": scan.name,
                    "category": scan.category,
                    "files": scan.count,
                    "size": scan.total_size,
                    "errors": scan.errors,
                }
                for scan in report.scans
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print()
    print(
        f"Total: {human_count(report.total_files)} archivos, "
        f"{human_size(report.total_size)} en {human_duration(report.duration)}."
    )
    if report.errors:
        print(f"Avisos de acceso: {human_count(report.errors)}.")
    return 0


def cmd_clean(store: settings_mod.SettingsStore, args) -> int:
    chosen = _chosen_locations(store, args.risky, args.location)
    if not chosen:
        return 1
    report = scanner.scan(
        chosen,
        options=scanner.ScanOptions(min_age_hours=args.min_age, include_risky=args.risky),
    )
    entries = [entry for scan in report.scans for entry in scan.files]
    if not entries:
        print("No se encontraron archivos para limpiar.")
        return 0
    roots: list[Path] = []
    for location in chosen:
        roots.extend(location.resolved_roots())
    roots = list(dict.fromkeys(roots))

    dry_run = args.dry_run or not args.yes
    if not args.yes and not args.dry_run:
        print("Modo simulación: añade --yes para borrar de verdad.")

    result = cleaner.clean(
        entries,
        options=cleaner.CleanOptions(mode=args.mode, dry_run=dry_run),
        allowed_roots=roots,
    )
    if result.dry_run:
        print(
            f"Simulación: {human_count(result.succeeded)} archivos comprobados, "
            f"{human_size(result.would_free)} liberables, {human_count(result.failed)} con problemas."
        )
    else:
        print(
            f"Limpiados {human_count(result.deleted)} archivos "
            f"({human_size(result.freed)}) con modo {result.mode}."
        )
    for failure in result.failures(10):
        print(f"  {failure.path}: {failure.error}")
    return 0


def cmd_empty_recycle_bin(args) -> int:
    info = system.recycle_bin_info()
    if info is not None:
        print(f"Papelera: {human_count(info.items)} elementos ({human_size(info.size)}).")
    if not args.yes:
        print("Añade --yes para vaciarla.")
        return 0
    if system.empty_recycle_bin():
        print("Papelera vaciada.")
        return 0
    print("No se pudo vaciar la papelera.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cleanrush",
        description="Analiza y limpia archivos temporales de Windows.",
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--list-locations", action="store_true", help="lista las ubicaciones conocidas")
    parser.add_argument("--scan", action="store_true", help="analiza sin borrar nada")
    parser.add_argument("--json", action="store_true", help="salida JSON para --scan")
    parser.add_argument("--clean", action="store_true", help="limpia lo encontrado")
    parser.add_argument(
        "--mode",
        choices=("recycle", "permanent"),
        default="recycle",
        help="papelera de reciclaje o borrado permanente",
    )
    parser.add_argument("--dry-run", action="store_true", help="no borra: solo comprueba")
    parser.add_argument("--yes", action="store_true", help="confirma el borrado real")
    parser.add_argument("--location", help="limita la operación a una ubicación concreta")
    parser.add_argument("--min-age", type=float, default=None, help="antigüedad mínima en horas")
    parser.add_argument("--risky", action="store_true", help="incluye ubicaciones arriesgadas")
    parser.add_argument(
        "--empty-recycle-bin", action="store_true", help="vacía la papelera de reciclaje"
    )
    parser.add_argument("--gui", action="store_true", help="abre la interfaz gráfica")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    store = settings_mod.SettingsStore()

    if args.list_locations:
        return cmd_list_locations(store)
    if args.empty_recycle_bin:
        return cmd_empty_recycle_bin(args)
    if args.scan:
        return cmd_scan(store, args)
    if args.clean:
        return cmd_clean(store, args)

    return run_gui()


def run_gui() -> int:
    from PyQt6.QtWidgets import QApplication

    from cleanrush.ui.main_window import MainWindow

    application = QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    application.setApplicationDisplayName(f"{APP_NAME} {__version__}")
    application.setOrganizationName(APP_NAME)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
