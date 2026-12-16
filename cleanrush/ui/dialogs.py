"""Diálogos de la aplicación."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import system
from ..core.formatting import human_count, human_size
from ..core.locations import Location
from ..core.models import LocationScan
from .icons import icon
from .widgets import _divider

_MONO = "font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 11px;"


def _title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("PageTitle")
    return label


def _card() -> tuple[QFrame, QVBoxLayout]:
    """Devuelve una tarjeta con su layout vertical ya preparado."""
    card = QFrame()
    card.setObjectName("Card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(8)
    return card, layout


class ConfirmCleanDialog(QDialog):
    """Confirmación con opción de simulación y aviso de borrado permanente."""

    def __init__(self, files: int, size: int, mode: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Confirmar limpieza")
        self.setMinimumWidth(500)
        self._mode = mode
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        layout.addWidget(_title("Confirmar limpieza"))

        summary = QLabel(
            f"{human_count(files)} archivos · {human_size(size)} en las ubicaciones seleccionadas."
        )
        summary.setObjectName("PageSubtitle")
        layout.addWidget(summary)

        card, card_layout = _card()
        icon_label = QLabel()
        icon_label.setPixmap(icon("trash" if mode == "permanent" else "refresh", "#ff8a3d", 20).pixmap(20, 20))
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        column = QVBoxLayout()
        column.setSpacing(2)
        headline = QLabel(
            "Borrado permanente" if mode == "permanent" else "A la papelera de reciclaje"
        )
        headline.setStyleSheet("font-size: 13px; font-weight: 700;")
        detail = QLabel(
            "No se podrán recuperar desde la papelera de Windows."
            if mode == "permanent"
            else "Podrás recuperarlos desde la papelera de Windows."
        )
        detail.setObjectName("Subtle")
        detail.setWordWrap(True)
        column.addWidget(headline)
        column.addWidget(detail)
        row.addLayout(column, 1)
        card_layout.addLayout(row)
        layout.addWidget(card)

        self.dry_run = QCheckBox("Simulación: comprobar permisos sin borrar nada")
        layout.addWidget(self.dry_run)

        self.acknowledge = QCheckBox("Entiendo que esta acción no se puede deshacer")
        self.acknowledge.setVisible(mode == "permanent")
        layout.addWidget(self.acknowledge)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.ok_button = box.button(QDialogButtonBox.StandardButton.Ok)
        self.ok_button.setText("Limpiar")
        self.ok_button.setObjectName("Primary")
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

        self.dry_run.toggled.connect(self._update_state)
        self.acknowledge.toggled.connect(self._update_state)
        self._update_state()

    def _update_state(self) -> None:
        if self._mode == "permanent" and not self.dry_run.isChecked():
            self.ok_button.setEnabled(self.acknowledge.isChecked())
        else:
            self.ok_button.setEnabled(True)

    def values(self) -> tuple[bool, bool]:
        """(simulación, confirmado)"""
        return self.dry_run.isChecked(), self.acknowledge.isChecked()


class FilesDialog(QDialog):
    """Detalle de los archivos encontrados en una ubicación."""

    def __init__(self, scan: LocationScan, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Archivos · {scan.name}")
        self.resize(940, 560)
        self._scan = scan
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        layout.addWidget(_title(scan.name))
        header = QLabel(
            f"{human_count(scan.count)} archivos · {human_size(scan.total_size)} · {scan.category}"
        )
        header.setObjectName("PageSubtitle")
        layout.addWidget(header)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Tamaño", "Modificado", "Ruta"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        ordered = sorted(scan.files, key=lambda entry: entry.size, reverse=True)[:400]
        self.table.setRowCount(len(ordered))
        for row, entry in enumerate(ordered):
            size_item = QTableWidgetItem(human_size(entry.size))
            size_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            self.table.setItem(row, 0, size_item)
            self.table.setItem(
                row,
                1,
                QTableWidgetItem(
                    datetime.fromtimestamp(entry.modified).strftime("%d/%m/%Y %H:%M")
                ),
            )
            path_item = QTableWidgetItem(str(entry.path))
            path_item.setToolTip(str(entry.path))
            self.table.setItem(row, 2, path_item)

        row_layout = QHBoxLayout()
        count_label = QLabel(
            "" if scan.count <= len(ordered) else f"Mostrando los {len(ordered)} archivos más grandes."
        )
        count_label.setObjectName("Subtle")
        row_layout.addWidget(count_label)
        row_layout.addStretch(1)
        open_button = QPushButton("Abrir carpeta")
        open_button.setObjectName("Ghost")
        open_button.clicked.connect(self._open_folder)
        row_layout.addWidget(open_button)
        close_button = QPushButton("Cerrar")
        close_button.clicked.connect(self.accept)
        row_layout.addWidget(close_button)
        layout.addLayout(row_layout)

    def _open_folder(self) -> None:
        row = self.table.currentRow()
        if row < 0 or not self._scan.files:
            return
        path_item = self.table.item(row, 2)
        if path_item is None:
            return
        system.open_in_explorer(Path(path_item.text()).parent)


class LocationInfoDialog(QDialog):
    """Ficha de una ubicación: carpetas reales y qué se elimina en ellas."""

    def __init__(
        self,
        location: Location,
        scan: LocationScan | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Información · {location.name}")
        self.setMinimumWidth(640)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)

        layout.addWidget(_title(location.name))
        subtitle = QLabel(location.description or location.category)
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        tags = [f"Categoría: {location.category}"]
        if location.risky:
            tags.append("Marcada como arriesgada")
        if location.risky:
            badge = QLabel(" · ".join(tags))
            badge.setObjectName("BadgeWarn")
            badge.setAlignment(Qt.AlignmentFlag.AlignLeft)
            badge.setWordWrap(True)
            layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            meta = QLabel(" · ".join(tags))
            meta.setObjectName("Subtle")
            layout.addWidget(meta)

        roots = location.resolved_roots()
        section = QLabel("CARPETAS QUE SE REVISAN")
        section.setObjectName("Section")
        layout.addWidget(section)

        self.paths_label = QPlainTextEdit()
        self.paths_label.setReadOnly(True)
        self.paths_label.setMaximumHeight(148)
        self.paths_label.setStyleSheet(_MONO)
        if roots:
            self.paths_label.setPlainText("\n".join(str(root) for root in roots))
        else:
            self.paths_label.setPlainText(
                "\n".join(location.roots)
                + "\n\n(Ninguna de estas rutas existe en este equipo.)"
            )
        layout.addWidget(self.paths_label)

        if roots:
            open_button = QPushButton("Abrir la primera carpeta")
            open_button.setObjectName("Ghost")
            open_button.clicked.connect(
                lambda _checked=False, path=roots[0]: system.open_in_explorer(path)
            )
            layout.addWidget(open_button, 0, Qt.AlignmentFlag.AlignLeft)

        details_card, details_layout = _card()
        caption = QLabel("QUÉ SE ELIMINA")
        caption.setObjectName("Section")
        details_layout.addWidget(caption)
        self.details_label = QLabel(self._details(location, scan))
        self.details_label.setWordWrap(True)
        details_layout.addWidget(self.details_label)
        details_layout.addWidget(_divider())
        safety_note = QLabel(
            "Nunca se borra la carpeta en sí, solo los archivos que hay dentro. No se "
            "siguen enlaces simbólicos ni uniones, y las rutas protegidas del sistema "
            "quedan bloqueadas."
        )
        safety_note.setObjectName("Subtle")
        safety_note.setWordWrap(True)
        details_layout.addWidget(safety_note)
        layout.addWidget(details_card)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Cerrar")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _details(location: Location, scan: LocationScan | None) -> str:
        if location.patterns == ("*",):
            files = "Todos los archivos, de cualquier tipo."
        else:
            files = "Solo archivos con estos patrones: " + ", ".join(location.patterns) + "."
        depth = (
            "Incluye subcarpetas."
            if location.recursive
            else "Solo el primer nivel de la carpeta."
        )
        lines = [files, depth]
        if location.min_age_hours:
            lines.append(
                "Solo archivos con más de "
                f"{location.min_age_hours:g} horas desde la última modificación."
            )
        if location.note:
            lines.append(f"Aviso: {location.note}")
        if scan is None:
            lines.append("Sin analizar en esta sesión.")
        elif scan.files:
            files_word = "archivo" if scan.count == 1 else "archivos"
            lines.append(
                "Último análisis: "
                f"{human_count(scan.count)} {files_word} ({human_size(scan.total_size)})."
            )
        else:
            lines.append("El último análisis no encontró archivos aquí.")
        return "\n".join(lines)


class AddFolderDialog(QDialog):
    """Aviso obligatorio antes de añadir una carpeta propia."""

    def __init__(self, folder: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Añadir carpeta propia")
        self.setMinimumWidth(580)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        layout.addWidget(_title("Se borrará todo el contenido"))

        path_card, path_layout = _card()
        path_label = QLabel(str(folder))
        path_label.setWordWrap(True)
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setStyleSheet(_MONO)
        path_layout.addWidget(path_label)
        layout.addWidget(path_card)

        warning = QLabel(
            "CleanRush no distinguirá archivos temporales de archivos importantes: al "
            "limpiar esta ubicación se eliminarán todos los archivos que contenga, "
            "incluidas sus subcarpetas.\n\n"
            "No añadas carpetas del sistema, de programas instalados, de documentos ni "
            "ninguna que tenga algo que quieras conservar.\n\n"
            "Si el modo de limpieza es «Borrar permanentemente», lo eliminado no se podrá "
            "recuperar."
        )
        warning.setWordWrap(True)
        layout.addWidget(warning)

        self.acknowledge = QCheckBox(
            "Entiendo que se borrará todo el contenido de esta carpeta"
        )
        layout.addWidget(self.acknowledge)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        self.ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.ok_button.setText("Añadir carpeta")
        self.ok_button.setObjectName("Primary")
        self.ok_button.setEnabled(False)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        self.acknowledge.toggled.connect(self.ok_button.setEnabled)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
