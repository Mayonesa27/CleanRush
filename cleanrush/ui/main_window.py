"""Ventana principal de CleanRush 2.1."""

from __future__ import annotations

import os
import threading
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QWidget,
)

from .. import APP_NAME, __version__
from ..core import cleaner, history, locations, safety, scanner, system
from ..core.formatting import human_count, human_duration, human_size
from ..core.settings import AppSettings, SettingsStore
from .assets import app_icon, checkmark_icon
from .dashboard import DashboardPage
from .dialogs import AddFolderDialog, ConfirmCleanDialog, FilesDialog, LocationInfoDialog
from .disks_page import DisksPage
from .folders_page import FoldersPage
from .pages import AboutPage, HistoryPage, SettingsPage
from .theme import resolve_theme, stylesheet
from .widgets import Sidebar

# Sube cuando cambien las ubicaciones marcadas por defecto, para que los ajustes
# guardados de una versión anterior no oculten la nueva selección recomendada.
DEFAULTS_VERSION = 3


class ScanWorker(QThread):
    """Análisis en un hilo aparte."""

    progress = pyqtSignal(str, str, int, int)
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, chosen: list, options: scanner.ScanOptions) -> None:
        super().__init__()
        self._chosen = chosen
        self._options = options
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        try:
            report = scanner.scan(
                self._chosen,
                options=self._options,
                on_progress=lambda key, name, count, size: self.progress.emit(
                    key, name, count, size
                ),
                should_cancel=self._cancel.is_set,
            )
        except Exception as exc:  # noqa: BLE001 - se informa en la interfaz
            self.failed.emit(str(exc))
            return
        self.done.emit(report)


class CleanWorker(QThread):
    """Limpieza en un hilo aparte."""

    progress = pyqtSignal(int, int, str)
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, entries: list, options: cleaner.CleanOptions, roots: list[Path]) -> None:
        super().__init__()
        self._entries = entries
        self._options = options
        self._roots = roots
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        try:
            report = cleaner.clean(
                self._entries,
                options=self._options,
                allowed_roots=self._roots,
                on_progress=lambda index, total, path: self.progress.emit(index, total, path),
                should_cancel=self._cancel.is_set,
            )
        except Exception as exc:  # noqa: BLE001 - se informa en la interfaz
            self.failed.emit(str(exc))
            return
        self.done.emit(report)


class MainWindow(QMainWindow):
    def __init__(self, settings_store: SettingsStore | None = None) -> None:
        super().__init__()
        self.settings_store = settings_store or SettingsStore()
        self.settings: AppSettings = self.settings_store.load()
        if self.settings.defaults_version < DEFAULTS_VERSION:
            self.settings.disabled_locations = []
            self.settings.defaults_version = DEFAULTS_VERSION
            self.settings_store.save(self.settings)
        self.history_store = history.HistoryStore()
        self.locations = locations.all_locations(self.settings.extra_locations())
        self.report = scanner.ScanReport()
        self._scan_worker: ScanWorker | None = None
        self._clean_worker: CleanWorker | None = None
        self._busy = False

        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.setWindowIcon(app_icon())
        self.resize(1280, 830)
        self.setMinimumSize(1080, 700)

        self._build_ui()
        self.apply_theme()
        self._populate_locations()
        self._refresh_cards()
        self._update_actions()
        self._log(f"{APP_NAME} {__version__} iniciado. {system.summary()}")

    # ------------------------------------------------------------------ #
    # Interfaz
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        shell = QHBoxLayout(central)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigated.connect(self._navigate)
        shell.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        shell.addWidget(self.stack, 1)

        self.dashboard = DashboardPage()
        self.disks_page = DisksPage()
        self.folders_page = FoldersPage()
        self.history_page = HistoryPage(self.history_store)
        self.settings_page = SettingsPage(self.settings)
        self.about_page = AboutPage(__version__)

        self.pages = {
            "clean": self.dashboard,
            "disks": self.disks_page,
            "folders": self.folders_page,
            "history": self.history_page,
            "settings": self.settings_page,
            "about": self.about_page,
        }
        for page in self.pages.values():
            self.stack.addWidget(page)

        self._connect_dashboard()
        self.sidebar.set_active("clean")
        self.stack.setCurrentWidget(self.dashboard)

    def _connect_dashboard(self) -> None:
        page = self.dashboard
        page.location_tree.selection_changed.connect(self._update_actions)
        page.location_tree.info_requested.connect(self._show_location_info)
        page.add_button.clicked.connect(self._add_custom_folder)
        page.all_button.clicked.connect(lambda: page.location_tree.set_all(True))
        page.none_button.clicked.connect(lambda: page.location_tree.set_all(False))
        page.scan_button.clicked.connect(self._start_scan)
        page.cancel_button.clicked.connect(self._cancel_work)
        page.clean_button.clicked.connect(self._start_clean)
        page.details_button.clicked.connect(self._show_files)
        page.empty_bin_button.clicked.connect(self._empty_recycle_bin)
        page.admin_button.clicked.connect(self._relaunch_as_admin)
        page.result_table.itemChanged.connect(self._on_table_changed)
        page.result_table.itemSelectionChanged.connect(self._update_actions)
        self.settings_page.saved.connect(self._apply_settings)

    def apply_theme(self) -> None:
        palette = resolve_theme(self.settings.theme)
        icon = checkmark_icon()
        application = QApplication.instance()
        if application is not None:
            application.setStyleSheet(
                stylesheet(palette, icon.as_posix() if icon else "")
            )
        self.sidebar.apply_colors(palette)
        self.dashboard.apply_colors(palette)
        self.disks_page.apply_colors(palette)
        self.folders_page.apply_colors(palette)
        self.history_page.sessions_card.set_accent(palette.accent)
        self.history_page.freed_card.set_accent(palette.success)
        self.history_page.failed_card.set_accent(palette.danger)
        self._refresh_admin_state()
        self._refresh_storage()

    def _refresh_admin_state(self) -> None:
        admin = system.is_admin()
        page = self.dashboard
        page.admin_badge.setText(
            "Administrador" if admin else "Sin privilegios de administrador"
        )
        page.admin_badge.setObjectName("BadgeOk" if admin else "BadgeWarn")
        page.admin_badge.style().unpolish(page.admin_badge)
        page.admin_badge.style().polish(page.admin_badge)
        page.admin_button.setVisible(not admin)
        page.privilege_note.setVisible(not admin)
        self.sidebar.set_admin(admin)

    def _refresh_storage(self) -> None:
        anchor = Path(self._temp_anchor())
        drives = system.drives()
        chosen = next((drive for drive in drives if Path(drive.root) == anchor), None)
        if chosen is None and drives:
            chosen = drives[0]
        if chosen is None:
            self.sidebar.set_storage("—", "—", 0.0, "")
            return
        ratio = (chosen.used / chosen.total) if chosen.total else 0.0
        self.sidebar.set_storage(
            human_size(chosen.free), human_size(chosen.total), ratio, chosen.root
        )

    def _navigate(self, key: str) -> None:
        page = self.pages.get(key)
        if page is None:
            return
        self.sidebar.set_active(key)
        self.stack.setCurrentWidget(page)
        if key == "disks":
            self.disks_page.refresh_if_stale()
        elif key == "folders":
            self.folders_page.on_show()
        elif key == "history":
            self.history_page.refresh()
        elif key == "about":
            self.about_page.environment_label.setText(system.summary())
        elif key == "settings":
            self.settings_page.load(self.settings)

    def _populate_locations(self) -> None:
        self.dashboard.location_tree.populate(
            self.locations,
            disabled=self.settings.disabled_locations,
            include_risky=self.settings.include_risky,
        )
        if self.report.scans:
            self.dashboard.location_tree.set_sizes(self.report)

    def _show_location_info(self, key: str) -> None:
        location = next((item for item in self.locations if item.key == key), None)
        if location is None:
            return
        LocationInfoDialog(location, self.report.scan_for(key), self).exec()

    def _add_custom_folder(self) -> None:
        """Añade una carpeta propia tras un aviso explícito de lo que se borrará."""
        chosen = QFileDialog.getExistingDirectory(
            self, "Elige la carpeta cuyo contenido quieres poder borrar"
        )
        if not chosen:
            return
        folder = Path(chosen)
        if safety.is_protected(folder) or Path(folder.anchor) == folder:
            QMessageBox.warning(
                self,
                "Carpeta no permitida",
                "Esa carpeta pertenece a una zona protegida del sistema o es una unidad "
                "completa, así que CleanRush no borrará nada dentro de ella.\n\n"
                "Elige una carpeta de datos, de trabajo o de descargas.",
            )
            return
        known = {
            os.path.normcase(os.path.abspath(str(root)))
            for location in self.locations
            for root in location.resolved_roots()
        }
        if os.path.normcase(os.path.abspath(str(folder))) in known:
            QMessageBox.information(
                self,
                "Carpeta ya incluida",
                "Esa carpeta ya está en la lista de ubicaciones, no hace falta añadirla otra vez.",
            )
            return
        if AddFolderDialog(folder, self).exec() != QDialog.DialogCode.Accepted:
            return
        location = locations.custom_location(folder.name, str(folder))
        self.locations.append(location)
        self.dashboard.location_tree.add_location(location)
        self._save_custom_locations()
        self._navigate("clean")
        self._log(f"Carpeta propia añadida y marcada: {folder}")
        self._status(f"Carpeta añadida: {folder}. Pulsa «Analizar» para ver cuánto ocupa.")
        self._update_actions()

    def _save_custom_locations(self) -> None:
        entries: list[dict] = []
        for location in self.locations:
            if not location.key.startswith("custom-") or not location.roots:
                continue
            entries.append(
                {
                    "name": location.name,
                    "path": location.roots[0],
                    "recursive": location.recursive,
                }
            )
        self.settings.custom_locations = entries
        self.settings_store.save(self.settings)

    def _log(self, message: str) -> None:
        self.dashboard.log_view.appendPlainText(f"[{datetime.now():%H:%M:%S}] {message}")

    def _status(self, message: str) -> None:
        self.dashboard.status_label.setText(message)

    # ------------------------------------------------------------------ #
    # Tarjetas y acciones
    # ------------------------------------------------------------------ #

    def _refresh_cards(self) -> None:
        page = self.dashboard
        page.files_card.set_value(
            human_count(self.report.total_files),
            f"{human_size(self.report.total_size)} en total",
        )
        info = system.recycle_bin_info()
        if info is None:
            page.recycle_card.set_value("—", "Windows no devolvió información")
        else:
            page.recycle_card.set_value(
                human_size(info.size), f"{human_count(info.items)} elementos"
            )
        free_text, free_tip = self._free_space()
        page.disk_card.set_value(free_text, free_tip)
        self._refresh_selected()

    def _refresh_selected(self) -> None:
        page = self.dashboard
        keys = page.result_table.checked_keys()
        entries = page.result_table.checked_entries()
        size = sum(entry.size for entry in entries)
        total = self.report.total_size
        percent = (size / total * 100.0) if total else 0.0
        page.hero.set_value(
            human_size(size),
            f"{human_count(len(entries))} archivos · {len(keys)} ubicaciones marcadas",
        )
        page.hero.set_progress(percent, "del total analizado")
        page.selection_label.setText(
            f"{len(keys)} ubicaciones · {human_size(size)}" if keys else ""
        )

    def _free_space(self) -> tuple[str, str]:
        anchor = Path(self._temp_anchor())
        for drive in system.drives():
            if Path(drive.root) == anchor:
                return human_size(drive.free), f"Libre de {human_size(drive.total)} en {drive.root}"
        drives = system.drives()
        if drives:
            return human_size(drives[0].free), drives[0].root
        return "—", "Sin datos de discos"

    @staticmethod
    def _temp_anchor() -> str:
        import tempfile

        return Path(tempfile.gettempdir()).anchor

    def _update_actions(self) -> None:
        page = self.dashboard
        busy = self._busy
        chosen = bool(page.location_tree.checked_keys())
        page.scan_button.setEnabled(not busy and chosen)
        page.clean_button.setEnabled(not busy and bool(page.result_table.checked_keys()))
        page.details_button.setEnabled(
            not busy and page.result_table.selected_key() is not None
        )
        page.empty_bin_button.setEnabled(not busy)
        page.location_tree.setEnabled(not busy)
        page.result_table.setEnabled(not busy)
        page.all_button.setEnabled(not busy)
        page.none_button.setEnabled(not busy)
        page.add_button.setEnabled(not busy)
        if page.result_table.rowCount() == 0 and not busy:
            page.clean_button.setEnabled(False)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        page = self.dashboard
        page.cancel_button.setVisible(busy)
        page.progress.setVisible(busy)
        self._update_actions()

    # ------------------------------------------------------------------ #
    # Análisis
    # ------------------------------------------------------------------ #

    def _selected_locations(self) -> list:
        keys = set(self.dashboard.location_tree.checked_keys())
        return [location for location in self.locations if location.key in keys]

    def _start_scan(self) -> None:
        if self._busy:
            return
        page = self.dashboard
        chosen = self._selected_locations()
        if not chosen:
            QMessageBox.information(
                self, "Sin ubicaciones", "Marca al menos una ubicación para analizar."
            )
            return
        options = scanner.ScanOptions(
            min_age_hours=self.settings.min_age_hours,
            include_risky=self.settings.include_risky,
        )
        self._navigate("clean")
        self._set_busy(True)
        page.progress.setRange(0, 0)
        page.hero.set_busy(True)
        self._status("Analizando ubicaciones seleccionadas…")
        self._log(f"Análisis iniciado en {len(chosen)} ubicaciones.")

        worker = ScanWorker(chosen, options)
        worker.progress.connect(self._on_scan_progress)
        worker.done.connect(self._on_scan_done)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_scan_finished)
        self._scan_worker = worker
        worker.start()

    def _on_scan_progress(self, _key: str, name: str, count: int, size: int) -> None:
        self._status(
            f"Analizando «{name}»… {human_count(count)} archivos ({human_size(size)})"
        )

    def _on_scan_done(self, report: scanner.ScanReport) -> None:
        page = self.dashboard
        self.report = report
        page.hero.set_busy(False)
        page.result_table.populate(report)
        page.location_tree.set_sizes(report)
        page.set_results_visible(report.total_files > 0)
        self._refresh_selected()
        page.progress.setRange(0, 100)
        page.progress.setValue(100)
        text = (
            f"Análisis completado: {human_count(report.total_files)} archivos "
            f"({human_size(report.total_size)}) en {human_duration(report.duration)}."
        )
        if report.cancelled:
            text += " Cancelado por el usuario."
        self._status(text)
        self._log(text)
        self._refresh_cards()
        self._update_actions()

    def _on_scan_finished(self) -> None:
        if self._scan_worker is not None:
            self._scan_worker.wait(1000)
            self._scan_worker.deleteLater()
            self._scan_worker = None
        self._set_busy(False)
        self.dashboard.progress.setVisible(False)
        self.dashboard.progress.setRange(0, 100)

    def _cancel_work(self) -> None:
        if self._scan_worker is not None:
            self._scan_worker.cancel()
        if self._clean_worker is not None:
            self._clean_worker.cancel()
        self._status("Cancelando…")
        self.dashboard.cancel_button.setEnabled(False)
        self._log("Cancelación solicitada.")

    def _on_worker_failed(self, message: str) -> None:
        self._log(f"Error: {message}")
        QMessageBox.critical(self, "Error", f"La operación no se pudo completar:\n\n{message}")
        self._set_busy(False)
        page = self.dashboard
        page.progress.setRange(0, 100)
        page.progress.setValue(0)
        page.hero.set_busy(False)

    # ------------------------------------------------------------------ #
    # Limpieza
    # ------------------------------------------------------------------ #

    def _start_clean(self) -> None:
        if self._busy:
            return
        page = self.dashboard
        keys = page.result_table.checked_keys()
        entries = page.result_table.checked_entries()
        if not entries:
            QMessageBox.information(
                self, "Nada seleccionado", "Marca al menos una ubicación en la tabla."
            )
            return

        roots: list[Path] = []
        for location in self.locations:
            if location.key in keys:
                roots.extend(location.resolved_roots())
        roots = [path for path in dict.fromkeys(roots)]
        if not roots:
            QMessageBox.warning(
                self,
                "Ubicación no disponible",
                "Las carpetas de esas ubicaciones ya no existen. Vuelve a analizar.",
            )
            return

        total = sum(entry.size for entry in entries)
        dry_run = False
        if self.settings.confirm_before_clean:
            dialog = ConfirmCleanDialog(len(entries), total, self.settings.clean_mode, self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            dry_run, _acknowledged = dialog.values()

        options = cleaner.CleanOptions(mode=self.settings.clean_mode, dry_run=dry_run)
        self._set_busy(True)
        page.progress.setRange(0, max(1, len(entries)))
        page.progress.setValue(0)
        self._status("Limpiando…")
        self._log(
            "Limpieza iniciada: "
            + f"{human_count(len(entries))} archivos ({human_size(total)}) "
            + ("en simulación." if dry_run else f"en modo {self.settings.clean_mode}.")
        )

        worker = CleanWorker(entries, options, roots)
        worker.progress.connect(self._on_clean_progress)
        worker.done.connect(self._on_clean_done)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_clean_finished)
        self._clean_worker = worker
        worker.start()

    def _on_clean_progress(self, index: int, total: int, path: str) -> None:
        page = self.dashboard
        page.progress.setValue(index)
        if index % 25 == 0 or index == total:
            self._status(f"Limpiando {human_count(index)} de {human_count(total)}…")
            page.progress.setToolTip(path)

    def _on_clean_done(self, report: cleaner.CleanReport) -> None:
        page = self.dashboard
        started_category = self.report.by_category()
        if not report.dry_run:
            removed = {str(result.path) for result in report.results if result.ok}
            for scan in self.report.scans:
                scan.files = [entry for entry in scan.files if str(entry.path) not in removed]
            self.report.scans = [scan for scan in self.report.scans if scan.files]
            page.result_table.populate(self.report)
            page.location_tree.set_sizes(self.report)
            page.set_results_visible(self.report.total_files > 0)

        entry = history.HistoryEntry(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            mode=report.mode,
            files=report.deleted if not report.dry_run else report.succeeded,
            size=report.freed if not report.dry_run else report.would_free,
            failed=report.failed,
            duration=report.duration,
            dry_run=report.dry_run,
            categories=started_category,
        )
        self.history_store.add(entry, limit=self.settings.history_limit)

        summary = (
            f"Simulación: {human_count(report.succeeded)} archivos comprobados "
            f"({human_size(report.would_free)}), {human_count(report.failed)} con problemas."
            if report.dry_run
            else (
                f"Limpiados {human_count(report.deleted)} archivos "
                f"({human_size(report.freed)}) en {human_duration(report.duration)}. "
                f"Fallos: {human_count(report.failed)}."
            )
        )
        if report.cancelled:
            summary += " Operación cancelada."
        self._log(summary)
        self._status(summary)
        self._refresh_cards()
        self._update_actions()
        self.history_page.refresh()

        box = QMessageBox(self)
        box.setWindowTitle("Simulación completada" if report.dry_run else "Limpieza completada")
        box.setIcon(
            QMessageBox.Icon.Information if report.failed == 0 else QMessageBox.Icon.Warning
        )
        box.setText(summary)
        failures = report.failures(8)
        if failures:
            box.setDetailedText(
                "\n".join(f"{item.path}: {item.error}" for item in failures)
            )
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()

    def _on_clean_finished(self) -> None:
        if self._clean_worker is not None:
            self._clean_worker.wait(1000)
            self._clean_worker.deleteLater()
            self._clean_worker = None
        self._set_busy(False)
        self.dashboard.progress.setVisible(False)

    def _on_table_changed(self, _item) -> None:
        self._refresh_selected()
        self._update_actions()

    def _show_files(self) -> None:
        key = self.dashboard.result_table.selected_key()
        if key is None:
            return
        scan = self.dashboard.result_table.scan_for(key)
        if scan is None:
            return
        FilesDialog(scan, self).exec()

    # ------------------------------------------------------------------ #
    # Papelera y sistema
    # ------------------------------------------------------------------ #

    def _empty_recycle_bin(self) -> None:
        if self._busy:
            return
        info = system.recycle_bin_info()
        if info is not None and info.items == 0:
            QMessageBox.information(self, "Papelera", "La papelera ya está vacía.")
            return
        detail = (
            f"Contiene {human_count(info.items)} elementos ({human_size(info.size)})."
            if info is not None
            else ""
        )
        answer = QMessageBox.question(
            self,
            "Vaciar papelera",
            f"¿Vaciar la papelera de reciclaje de Windows?\n\n{detail}\n\n"
            "Los archivos de la papelera no se podrán recuperar.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ok = system.empty_recycle_bin()
        finally:
            QApplication.restoreOverrideCursor()
        if ok:
            self._log("Papelera de reciclaje vaciada.")
            self._status("Papelera vaciada.")
        else:
            self._log("No se pudo vaciar la papelera.")
            QMessageBox.warning(
                self, "Papelera", "Windows no permitió vaciar la papelera de reciclaje."
            )
        self._refresh_cards()

    def _relaunch_as_admin(self) -> None:
        if system.is_admin():
            return
        answer = QMessageBox.question(
            self,
            "Reiniciar como administrador",
            "Se cerrará esta ventana y se abrirá de nuevo solicitando permisos de "
            "administrador.\n\n¿Continuar?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if system.relaunch_as_admin():
            self.close()
        else:
            QMessageBox.warning(
                self,
                "Permisos",
                "No se pudo solicitar la elevación de permisos. Puedes abrir CleanRush "
                "con el botón derecho → «Ejecutar como administrador».",
            )

    def _apply_settings(self, settings: AppSettings) -> None:
        self.settings = settings
        self.settings_store.save(self.settings)
        self.locations = locations.all_locations(self.settings.extra_locations())
        self.apply_theme()
        self._populate_locations()
        self._refresh_cards()
        self._update_actions()
        self._log("Ajustes guardados.")
        self._status("Ajustes guardados.")

    def _persist_location_choices(self) -> None:
        checked = set(self.dashboard.location_tree.checked_keys())
        disabled = [
            location.key
            for location in self.locations
            if location.key not in checked and not location.risky
        ]
        self.settings.disabled_locations = disabled
        self.settings_store.save(self.settings)

    def closeEvent(self, event) -> None:  # noqa: N802 - API de Qt
        for worker in (self._scan_worker, self._clean_worker):
            if worker is not None:
                worker.cancel()
                worker.wait(3000)
        self.disks_page.stop()
        self.folders_page.stop()
        self._persist_location_choices()
        super().closeEvent(event)
