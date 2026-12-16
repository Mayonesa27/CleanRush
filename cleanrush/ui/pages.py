"""Páginas secundarias: historial, ajustes y acerca de."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME
from ..core import system
from ..core.formatting import human_count, human_duration, human_size
from ..core.history import HistoryStore
from ..core.settings import AppSettings, config_directory
from .assets import app_pixmap
from .icons import icon
from .widgets import MetricCard, _divider

_THEME_LABELS = (("Oscuro", "dark"), ("Claro", "light"), ("Sistema", "system"))
_MODE_LABELS = (("Mover a la papelera", "recycle"), ("Borrar permanentemente", "permanent"))


def _theme_index(value: str) -> int:
    for index, (_label, key) in enumerate(_THEME_LABELS):
        if key == value:
            return index
    return 0


def _mode_index(value: str) -> int:
    for index, (_label, key) in enumerate(_MODE_LABELS):
        if key == value:
            return index
    return 0


def page_header(title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
    """Cabecera común de página: título y descripción."""
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(2)
    heading = QLabel(title)
    heading.setObjectName("PageTitle")
    caption = QLabel(subtitle)
    caption.setObjectName("PageSubtitle")
    caption.setWordWrap(True)
    layout.addWidget(heading)
    layout.addWidget(caption)
    return container, layout


def _card(title: str = "") -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("Card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(9)
    if title:
        label = QLabel(title.upper())
        label.setObjectName("Section")
        layout.addWidget(label)
    return card, layout


def _field(label_text: str, widget: QWidget, hint: str = "") -> QWidget:
    """Fila etiqueta + control, con ayuda opcional debajo."""
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(3)
    row = QHBoxLayout()
    row.setSpacing(10)
    label = QLabel(label_text)
    label.setMinimumWidth(150)
    row.addWidget(label)
    row.addWidget(widget, 1)
    layout.addLayout(row)
    if hint:
        hint_label = QLabel(hint)
        hint_label.setObjectName("Subtle")
        hint_label.setWordWrap(True)
        hint_label.setContentsMargins(160, 0, 0, 0)
        layout.addWidget(hint_label)
    return container


class HistoryPage(QWidget):
    """Historial de limpiezas, con resumen, exportación a CSV y borrado."""

    def __init__(self, store: HistoryStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._store = store
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(14)

        layout.addWidget(
            page_header(
                "Historial",
                "Cada limpieza real queda registrada con su modo, tamaño y fallos.",
            )[0]
        )

        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.sessions_card = MetricCard("Limpiezas", "clock")
        self.freed_card = MetricCard("Espacio liberado", "spark")
        self.failed_card = MetricCard("Archivos con fallo", "shield")
        for card in (self.sessions_card, self.freed_card, self.failed_card):
            stats.addWidget(card, 1)
        layout.addLayout(stats)

        card, card_layout = _card()
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Fecha", "Modo", "Archivos", "Tamaño", "Fallos", "Duración"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        card_layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Todavía no se ha realizado ninguna limpieza.")
        self.empty_label.setObjectName("Subtle")
        card_layout.addWidget(self.empty_label)

        card_layout.addWidget(_divider())
        buttons = QHBoxLayout()
        refresh_button = QPushButton("Actualizar")
        refresh_button.setObjectName("Ghost")
        refresh_button.clicked.connect(self.refresh)
        export_button = QPushButton("Exportar a CSV…")
        export_button.clicked.connect(self._export)
        clear_button = QPushButton("Borrar historial")
        clear_button.setObjectName("Danger")
        clear_button.clicked.connect(self._clear)
        buttons.addWidget(refresh_button)
        buttons.addWidget(export_button)
        buttons.addStretch(1)
        buttons.addWidget(clear_button)
        card_layout.addLayout(buttons)
        layout.addWidget(card, 1)

        self.refresh()

    def refresh(self) -> None:
        entries = self._store.entries()
        self.empty_label.setVisible(not entries)
        self.table.setRowCount(len(entries))
        total_files = 0
        total_size = 0
        total_failed = 0
        for row, entry in enumerate(entries):
            total_files += entry.files
            total_size += entry.size
            total_failed += entry.failed
            values = [
                entry.when,
                "Papelera" if entry.mode == "recycle" else "Permanente",
                human_count(entry.files),
                human_size(entry.size),
                human_count(entry.failed),
                human_duration(entry.duration),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column >= 2:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                if column == 1:
                    item.setForeground(QColor("#8a7d70"))
                self.table.setItem(row, column, item)

        self.sessions_card.set_value(
            human_count(len(entries)), f"{human_count(total_files)} archivos tratados"
        )
        self.freed_card.set_value(human_size(total_size), "Suma de todas las limpiezas")
        self.failed_card.set_value(human_count(total_failed), "Archivos que no se pudieron borrar")

    def _export(self) -> None:
        default = Path.home() / f"cleanrush_historial_{datetime.now():%Y%m%d}.csv"
        destination, _filter = QFileDialog.getSaveFileName(
            self, "Exportar historial", str(default), "CSV (*.csv)"
        )
        if not destination:
            return
        exported = self._store.export_csv(Path(destination))
        if exported:
            QMessageBox.information(
                self, "Historial exportado", f"Se exportaron {exported} registros."
            )
        else:
            QMessageBox.warning(self, "Sin datos", "No hay registros para exportar.")

    def _clear(self) -> None:
        if (
            QMessageBox.question(
                self, "Borrar historial", "¿Eliminar todo el historial de limpiezas?"
            )
            == QMessageBox.StandardButton.Yes
        ):
            self._store.clear()
            self.refresh()


class SettingsPage(QWidget):
    """Preferencias organizadas en tarjetas."""

    saved = pyqtSignal(object)

    def __init__(self, settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(14)

        layout.addWidget(
            page_header(
                "Ajustes",
                "Preferencias de la aplicación. Se guardan en %APPDATA%\\CleanRush.",
            )[0]
        )

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)

        appearance, appearance_layout = _card("Apariencia")
        self.theme_combo = QComboBox()
        for label, _key in _THEME_LABELS:
            self.theme_combo.addItem(label)
        self.theme_combo.setCurrentIndex(_theme_index(settings.theme))
        appearance_layout.addWidget(
            _field("Tema", self.theme_combo, "«Sistema» sigue la preferencia de Windows.")
        )
        appearance_layout.addStretch(1)
        grid.addWidget(appearance, 0, 0)

        cleaning, cleaning_layout = _card("Limpieza")
        self.mode_combo = QComboBox()
        for label, _key in _MODE_LABELS:
            self.mode_combo.addItem(label)
        self.mode_combo.setCurrentIndex(_mode_index(settings.clean_mode))
        cleaning_layout.addWidget(
            _field("Forma de limpiar", self.mode_combo, "La papelera permite recuperar archivos.")
        )

        self.min_age = QDoubleSpinBox()
        self.min_age.setRange(0.0, 24 * 30)
        self.min_age.setSingleStep(1.0)
        self.min_age.setSuffix(" h")
        self.min_age.setValue(float(settings.min_age_hours))
        cleaning_layout.addWidget(
            _field(
                "Antigüedad mínima",
                self.min_age,
                "Ignora los archivos modificados en las últimas horas indicadas. 0 = todos.",
            )
        )

        self.confirm = QCheckBox("Pedir confirmación antes de limpiar")
        self.confirm.setChecked(settings.confirm_before_clean)
        cleaning_layout.addWidget(self.confirm)
        cleaning_layout.addStretch(1)
        grid.addWidget(cleaning, 0, 1)

        locations_card, locations_layout = _card("Ubicaciones")
        self.risky = QCheckBox("Mostrar ubicaciones marcadas como arriesgadas")
        self.risky.setChecked(settings.include_risky)
        locations_layout.addWidget(self.risky)
        locations_layout.addWidget(_divider())

        custom_title = QLabel("CARPETAS PERSONALIZADAS")
        custom_title.setObjectName("Section")
        locations_layout.addWidget(custom_title)

        self.custom_table = QTableWidget(0, 2)
        self.custom_table.setHorizontalHeaderLabels(["Nombre", "Ruta"])
        self.custom_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.custom_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.custom_table.verticalHeader().setVisible(False)
        self.custom_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.custom_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.custom_table.setMinimumHeight(120)
        locations_layout.addWidget(self.custom_table, 1)

        buttons = QHBoxLayout()
        add_button = QPushButton("Añadir carpeta…")
        add_button.setObjectName("Ghost")
        add_button.clicked.connect(self._add_folder)
        remove_button = QPushButton("Quitar")
        remove_button.setObjectName("Ghost")
        remove_button.clicked.connect(self._remove_folder)
        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        buttons.addStretch(1)
        locations_layout.addLayout(buttons)
        grid.addWidget(locations_card, 1, 0)

        data_card, data_layout = _card("Datos")
        self.history_limit = QSpinBox()
        self.history_limit.setRange(5, 500)
        self.history_limit.setValue(int(settings.history_limit))
        data_layout.addWidget(
            _field("Entradas de historial", self.history_limit, "Entre 5 y 500.")
        )
        data_layout.addWidget(_divider())
        folder = QLabel("Carpeta de datos")
        folder.setObjectName("Section")
        data_layout.addWidget(folder)
        path_label = QLabel(str(config_directory()))
        path_label.setObjectName("Subtle")
        path_label.setWordWrap(True)
        data_layout.addWidget(path_label)
        open_button = QPushButton("Abrir carpeta de datos")
        open_button.setObjectName("Ghost")
        open_button.clicked.connect(lambda: system.open_in_explorer(config_directory()))
        data_layout.addWidget(open_button, 0, Qt.AlignmentFlag.AlignLeft)
        data_layout.addStretch(1)
        grid.addWidget(data_card, 1, 1)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid, 1)

        footer = QHBoxLayout()
        self.reset_button = QPushButton("Descartar cambios")
        self.reset_button.setObjectName("Ghost")
        self.reset_button.clicked.connect(lambda: self.load(self._settings))
        self.save_button = QPushButton("Guardar ajustes")
        self.save_button.setObjectName("Primary")
        self.save_button.clicked.connect(self._save)
        footer.addWidget(self.reset_button)
        footer.addStretch(1)
        footer.addWidget(self.save_button)
        layout.addLayout(footer)

        self._fill_custom(settings.custom_locations)

    def load(self, settings: AppSettings) -> None:
        """Vuelve a rellenar los campos con los ajustes indicados."""
        self._settings = settings
        self.theme_combo.setCurrentIndex(_theme_index(settings.theme))
        self.mode_combo.setCurrentIndex(_mode_index(settings.clean_mode))
        self.min_age.setValue(float(settings.min_age_hours))
        self.confirm.setChecked(settings.confirm_before_clean)
        self.risky.setChecked(settings.include_risky)
        self.history_limit.setValue(int(settings.history_limit))
        self._fill_custom(settings.custom_locations)

    def _save(self) -> None:
        settings = self.result_settings()
        self._settings = settings
        self.saved.emit(settings)

    def _fill_custom(self, items: list[dict]) -> None:
        self.custom_table.setRowCount(0)
        for item in items:
            path = str(item.get("path", ""))
            name = str(item.get("name", "")) or Path(path).name
            row = self.custom_table.rowCount()
            self.custom_table.insertRow(row)
            self.custom_table.setItem(row, 0, QTableWidgetItem(name))
            self.custom_table.setItem(row, 1, QTableWidgetItem(path))

    def _add_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta a limpiar")
        if not selected:
            return
        row = self.custom_table.rowCount()
        self.custom_table.insertRow(row)
        self.custom_table.setItem(row, 0, QTableWidgetItem(Path(selected).name))
        self.custom_table.setItem(row, 1, QTableWidgetItem(selected))

    def _remove_folder(self) -> None:
        row = self.custom_table.currentRow()
        if row >= 0:
            self.custom_table.removeRow(row)

    def custom_locations(self) -> list[dict]:
        items: list[dict] = []
        for row in range(self.custom_table.rowCount()):
            name_item = self.custom_table.item(row, 0)
            path_item = self.custom_table.item(row, 1)
            path = path_item.text().strip() if path_item else ""
            if not path:
                continue
            name = name_item.text().strip() if name_item else Path(path).name
            items.append({"name": name, "path": path, "recursive": True})
        return items

    def result_settings(self) -> AppSettings:
        return AppSettings(
            theme=_THEME_LABELS[self.theme_combo.currentIndex()][1],
            clean_mode=_MODE_LABELS[self.mode_combo.currentIndex()][1],
            confirm_before_clean=self.confirm.isChecked(),
            min_age_hours=self.min_age.value(),
            include_risky=self.risky.isChecked(),
            disabled_locations=list(self._settings.disabled_locations),
            custom_locations=self.custom_locations(),
            history_limit=self.history_limit.value(),
            defaults_version=self._settings.defaults_version,
        ).normalised()


class AboutPage(QWidget):
    """Información de la aplicación y del entorno."""

    def __init__(self, version: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(14)

        layout.addWidget(
            page_header("Acerca de", "Un limpiador que enseña antes de borrar.")[0]
        )

        hero = QFrame()
        hero.setObjectName("Hero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(22, 20, 22, 20)
        hero_layout.setSpacing(16)

        logo = QLabel()
        logo.setPixmap(app_pixmap(64))
        logo.setFixedSize(64, 64)
        hero_layout.addWidget(logo)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        name = QLabel(f"{APP_NAME} {version}")
        name.setStyleSheet("font-size: 20px; font-weight: 700; letter-spacing: -0.4px;")
        tagline = QLabel(
            "Analiza primero, enseña exactamente qué va a borrar y solo entonces limpia."
        )
        tagline.setObjectName("PageSubtitle")
        tagline.setWordWrap(True)
        texts.addWidget(name)
        texts.addWidget(tagline)
        hero_layout.addLayout(texts, 1)
        layout.addWidget(hero)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)

        features, features_layout = _card("Qué hace")
        for title, text in (
            ("Análisis con control", "Elige qué ubicaciones revisar y mira el detalle archivo por archivo."),
            ("Dos formas de limpiar", "Papelera de reciclaje o borrado permanente, con modo simulación."),
            ("Seguridad por ruta", "Nunca borra carpetas protegidas ni sigue enlaces o uniones."),
            ("Historial y ajustes", "Registro exportable a CSV y preferencias persistentes."),
        ):
            row = QHBoxLayout()
            row.setSpacing(9)
            bullet = QLabel()
            bullet.setPixmap(icon("shield", "#ff8a3d", 15).pixmap(15, 15))
            row.addWidget(bullet, 0, Qt.AlignmentFlag.AlignTop)
            column = QVBoxLayout()
            column.setSpacing(1)
            head = QLabel(title)
            head.setStyleSheet("font-weight: 600;")
            body = QLabel(text)
            body.setObjectName("Subtle")
            body.setWordWrap(True)
            column.addWidget(head)
            column.addWidget(body)
            row.addLayout(column, 1)
            features_layout.addLayout(row)
        features_layout.addStretch(1)
        grid.addWidget(features, 0, 0)

        environment, environment_layout = _card("Entorno")
        self.environment_label = QLabel(system.summary())
        self.environment_label.setWordWrap(True)
        environment_layout.addWidget(self.environment_label)
        environment_layout.addWidget(_divider())
        data_title = QLabel("DATOS GUARDADOS EN")
        data_title.setObjectName("Section")
        environment_layout.addWidget(data_title)
        self.data_label = QLabel(str(config_directory()))
        self.data_label.setObjectName("Subtle")
        self.data_label.setWordWrap(True)
        environment_layout.addWidget(self.data_label)
        open_button = QPushButton("Abrir carpeta de datos")
        open_button.setObjectName("Ghost")
        open_button.clicked.connect(lambda: system.open_in_explorer(config_directory()))
        environment_layout.addWidget(open_button, 0, Qt.AlignmentFlag.AlignLeft)
        privacy = QLabel(
            "No requiere conexión a Internet y no envía datos a ningún sitio."
        )
        privacy.setObjectName("Subtle")
        privacy.setWordWrap(True)
        environment_layout.addWidget(privacy)
        environment_layout.addStretch(1)
        grid.addWidget(environment, 0, 1)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        layout.addStretch(1)
