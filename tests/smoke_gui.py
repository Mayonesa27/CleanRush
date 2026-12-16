"""Prueba de humo de la interfaz 2.3 (sin mostrar ventanas)."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication  # noqa: E402

from cleanrush import __version__  # noqa: E402
from cleanrush.core import disks, folders  # noqa: E402
from cleanrush.core.models import FileEntry, LocationScan, ScanReport  # noqa: E402
from cleanrush.core.settings import SettingsStore  # noqa: E402
from cleanrush.ui.main_window import MainWindow  # noqa: E402


def fake_report() -> ScanReport:
    temp = Path(tempfile.gettempdir())
    first = LocationScan(key="user-temp", name="Temporales del usuario", category="Usuario")
    first.files = [
        FileEntry(temp / "prueba_a.tmp", 1024 * 1024 * 3, 0),
        FileEntry(temp / "prueba_b.tmp", 1024 * 512, 0),
    ]
    second = LocationScan(key="system-temp", name="Temporales del sistema", category="Sistema")
    second.files = [FileEntry(temp / "prueba_c.tmp", 1024 * 1024, 0)]
    third = LocationScan(key="thumbnails", name="Caché de miniaturas", category="Usuario")
    report = ScanReport(scans=[first, second, third], duration=1.234)
    return report


def main() -> int:
    application = QApplication(sys.argv)
    store = SettingsStore(Path(tempfile.gettempdir()) / "cleanrush_smoke_settings.json")
    store.path.unlink(missing_ok=True)
    window = MainWindow(settings_store=store)

    problems: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    check(__version__ == "2.3.0", f"versión inesperada: {__version__}")
    check(window.stack.count() == 6, f"páginas: {window.stack.count()}")
    check(
        set(window.sidebar.buttons)
        == {"clean", "disks", "folders", "history", "settings", "about"},
        "botones de navegación incompletos",
    )
    check(window.dashboard.scan_button.isEnabled() is True,
          "Analizar debería estar activo con las ubicaciones marcadas por defecto")
    window.dashboard.location_tree.set_all(False)
    window._update_actions()
    check(window.dashboard.scan_button.isEnabled() is False,
          "Analizar debería desactivarse sin ubicaciones marcadas")
    window.dashboard.location_tree.set_all(True)
    window._update_actions()

    # La página de discos lanza una consulta a Windows; en la prueba de humo se
    # sustituye por datos de ejemplo para que el resultado no dependa del equipo.
    window.disks_page.refresh_if_stale = lambda *_args, **_kwargs: None
    fake_disks = disks.DiskReport(
        disks=(
            disks.PhysicalDisk(
                number=0,
                name="Disco de prueba",
                serial="SN-TEST",
                bus="NVMe",
                media="SSD",
                size=1024 ** 4,
                style="GPT",
                status="Online",
                health="Healthy",
                volumes=(
                    disks.Volume(
                        letter="C",
                        label="Sistema",
                        filesystem="NTFS",
                        drive_type="Fixed",
                        total=1024 ** 4,
                        free=512 * 1024 ** 3,
                    ),
                ),
            ),
        ),
        volumes=(
            disks.Volume(
                letter="C",
                label="Sistema",
                filesystem="NTFS",
                drive_type="Fixed",
                total=1024 ** 4,
                free=512 * 1024 ** 3,
            ),
        ),
        gathered_at="2026-11-14T12:00:00",
    )
    window.disks_page.apply_report(fake_disks)
    check(
        window.disks_page.disk_count_card.value.text() == "1",
        f"discos en la página: {window.disks_page.disk_count_card.value.text()!r}",
    )
    check(
        "volúmenes" in window.disks_page.status_label.text(),
        f"estado de discos: {window.disks_page.status_label.text()!r}",
    )

    fake_scan = folders.FolderScan(
        root=str(ROOT),
        folders=(
            folders.FolderEntry(path=str(ROOT / "cleanrush"), name="cleanrush", size=2048, files=12),
            folders.FolderEntry(path=str(ROOT / "tests"), name="tests", size=1024, files=4),
        ),
        loose_files=1,
        loose_size=512,
        total_size=3584,
        total_files=17,
        duration=0.2,
    )
    window.folders_page._on_done(fake_scan)
    check(
        window.folders_page.table.rowCount() == 2,
        f"carpetas en el mapa: {window.folders_page.table.rowCount()}",
    )
    check(
        "3.5 KB" in window.folders_page.total_card.value.text(),
        f"total del mapa: {window.folders_page.total_card.value.text()!r}",
    )
    check(
        window.folders_page.view_stack.currentWidget()
        is window.folders_page.table_card,
        "la tabla del mapa no está visible",
    )
    map_rows = window.folders_page.table.rowCount()

    for key in ("folders", "disks", "history", "settings", "about", "clean"):
        window._navigate(key)
        check(window.stack.currentWidget() is window.pages[key], f"navegación a {key}")

    window._on_scan_done(fake_report())
    table = window.dashboard.result_table
    check(table.rowCount() == 2, f"filas esperadas 2, hay {table.rowCount()}")
    check(window.dashboard.table_stack.currentIndex() == 1, "tabla no visible tras analizar")
    check(len(table.checked_keys()) == 2, "las filas nuevas deberían venir marcadas")
    check(window.dashboard.clean_button.isEnabled() is True, "Limpiar debería estar activo")
    check("4.5 MB" in window.dashboard.hero.value.text(),
          f"valor del panel: {window.dashboard.hero.value.text()!r}")
    check(window.dashboard.hero.ring._value > 99.0,
          f"anillo: {window.dashboard.hero.ring._value}")

    table.set_all(False)
    window._on_table_changed(None)
    check(window.dashboard.clean_button.isEnabled() is False,
          "Limpiar debería desactivarse sin selección")

    window.dashboard.location_tree.set_all(True)
    check(window.dashboard.scan_button.isEnabled() is True,
          "Analizar debería activarse con ubicaciones marcadas")

    table.mark_cleaned(["user-temp"])
    window.history_page.refresh()

    window.sidebar.set_active("history")
    window._navigate("history")
    check(window.stack.currentWidget() is window.history_page, "no se abrió el historial")

    window.close()
    application.quit()

    if problems:
        print("FALLOS:")
        for item in problems:
            print(f"  - {item}")
        return 1
    print(f"smoke 2.3 OK · versión {__version__} · filas {table.rowCount()} · "
          f"páginas {window.stack.count()} · carpetas {map_rows}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
