"""Página «Mapa»: qué carpetas ocupan el espacio de un disco."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import disks, folders, system
from ..core.formatting import human_count, human_size
from .icons import icon
from .pages import page_header
from .widgets import EmptyState, MetricCard, UsageBar

PATH_ROLE = Qt.ItemDataRole.UserRole


class FolderScanWorker(QThread):
    """Mide una carpeta en un hilo aparte."""

    progressed = pyqtSignal(str, int, int)
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, root: str) -> None:
        super().__init__()
        self._root = root
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        try:
            scan = folders.scan_folders(
                self._root,
                should_cancel=lambda: self._cancel,
                on_progress=lambda name, files, size: self.progressed.emit(
                    name, files, size
                ),
            )
        except Exception as exc:  # noqa: BLE001 - se informa en la página
            self.failed.emit(str(exc))
            return
        self.done.emit(scan)


class FoldersPage(QWidget):
    """Mapa de uso: solo lectura, con navegación por carpetas."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._worker: FolderScanWorker | None = None
        self._palette = None
        self._scan: folders.FolderScan | None = None
        self._root = ""
        self._history: list[str] = []
        self._loading = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 18)
        layout.setSpacing(12)

        layout.addWidget(
            page_header(
                "Mapa de carpetas",
                "Mira qué ocupa el espacio de un disco. Solo se leen tamaños: "
                "esta página no borra nada.",
            )[0]
        )

        controls = QFrame()
        controls.setObjectName("Card")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(14, 12, 14, 12)
        controls_layout.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(8)
        caption = QLabel("UNIDAD")
        caption.setObjectName("Section")
        row.addWidget(caption)

        self.volume_combo = QComboBox()
        self.volume_combo.setMinimumWidth(280)
        self.volume_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        row.addWidget(self.volume_combo, 1)

        self.analyze_button = QPushButton("Analizar")
        self.analyze_button.setObjectName("Primary")
        self.analyze_button.setIcon(icon("play", "#1a1005", 15))
        self.stop_button = QPushButton("Detener")
        self.stop_button.setObjectName("Ghost")
        self.stop_button.setVisible(False)
        self.up_button = QPushButton("Subir")
        self.up_button.setObjectName("Ghost")
        self.up_button.setEnabled(False)
        self.open_button = QPushButton("Abrir en el Explorador")
        self.open_button.setObjectName("Ghost")
        self.open_button.setIcon(icon("folder", "#a99c90", 15))
        for button in (
            self.analyze_button,
            self.stop_button,
            self.up_button,
            self.open_button,
        ):
            row.addWidget(button)
        controls_layout.addLayout(row)

        self.path_label = QLabel("Elige una unidad y pulsa «Analizar».")
        self.path_label.setObjectName("Subtle")
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        controls_layout.addWidget(self.path_label)
        layout.addWidget(controls)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.total_card = MetricCard("Contenido", "folder")
        self.folders_card = MetricCard("Carpetas", "grid")
        self.loose_card = MetricCard("Archivos sueltos", "export")
        for card in (self.total_card, self.folders_card, self.loose_card):
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            metrics.addWidget(card, 1)
        layout.addLayout(metrics)

        self.view_stack = QStackedWidget()
        self.empty = EmptyState(
            "Sin análisis todavía",
            "Elige una unidad arriba y pulsa «Analizar» para ver qué carpetas "
            "ocupan más espacio. Después puedes entrar en una con doble clic.",
            "grid",
        )
        self.view_stack.addWidget(self.empty)

        self.table_card = QFrame()
        self.table_card.setObjectName("Card")
        table_layout = QVBoxLayout(self.table_card)
        table_layout.setContentsMargins(10, 8, 10, 10)
        table_layout.setSpacing(6)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["Carpeta", "Tamaño", "Proporción", "Archivos"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setAlternatingRowColors(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 110)
        self.table.setColumnWidth(3, 90)
        for column in (1, 3):
            item = self.table.horizontalHeaderItem(column)
            if item is not None:
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
        table_layout.addWidget(self.table, 1)

        hint = QLabel("Doble clic en una carpeta para entrar y seguir mirando dentro.")
        hint.setObjectName("Subtle")
        table_layout.addWidget(hint)
        self.view_stack.addWidget(self.table_card)
        layout.addWidget(self.view_stack, 1)

        self.status_label = QLabel("Listo para analizar.")
        self.status_label.setObjectName("Subtle")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.volume_combo.currentIndexChanged.connect(self._on_volume_changed)
        self.analyze_button.clicked.connect(self._analyze_volume)
        self.stop_button.clicked.connect(self._cancel)
        self.up_button.clicked.connect(self._go_up)
        self.open_button.clicked.connect(self._open_current)
        self.table.cellDoubleClicked.connect(self._enter_row)

    # ------------------------------------------------------------------ #

    def apply_colors(self, palette) -> None:
        self._palette = palette
        self.analyze_button.setIcon(icon("play", palette.accent_text, 15))
        self.open_button.setIcon(icon("folder", palette.text_secondary, 15))
        self.total_card.set_accent(palette.accent)
        self.folders_card.set_accent(palette.accent)
        self.loose_card.set_accent(palette.warning)
        if self._scan is not None:
            self._render_scan()

    def on_show(self) -> None:
        """Rellena las unidades la primera vez que se abre la página."""
        if self.volume_combo.count():
            return
        volumes = disks.windows_volumes()
        if not volumes:
            volumes = [
                disks.Volume(
                    letter=drive.root[:1].upper(),
                    total=drive.total,
                    free=drive.free,
                )
                for drive in system.drives()
                if drive.root
            ]
        for volume in volumes:
            label = f"{volume.letter}:"
            if volume.label:
                label += f" · {volume.label}"
            label += f" ({human_size(volume.free)} libres)"
            self.volume_combo.addItem(label, volume.root)
            index = self.volume_combo.count() - 1
            self.volume_combo.setItemData(
                index,
                f"{volume.type_label} · {human_size(volume.total)} · "
                f"{human_size(volume.free)} libres",
                Qt.ItemDataRole.ToolTipRole,
            )
        if self.volume_combo.count():
            system_letter = Path(system.drives()[0].root).anchor[:1] if system.drives() else ""
            for index in range(self.volume_combo.count()):
                root = str(self.volume_combo.itemData(index) or "")
                if system_letter and root.upper().startswith(system_letter.upper()):
                    self.volume_combo.setCurrentIndex(index)
                    break
            self._on_volume_changed()

    def stop(self) -> None:
        """Espera al hilo al cerrar la ventana."""
        if self._worker is not None:
            self._worker.cancel()
            self._worker.wait(3000)

    # ------------------------------------------------------------------ #

    def _current_root(self) -> str:
        data = self.volume_combo.currentData()
        return str(data) if data else ""

    def _on_volume_changed(self) -> None:
        root = self._current_root()
        if root and not self._loading:
            self._root = ""
            self._history.clear()
            self.path_label.setText(f"Unidad seleccionada: {root}")
            self.up_button.setEnabled(False)
            self._scan = None
            self.table.setRowCount(0)
            for card in (self.total_card, self.folders_card, self.loose_card):
                card.set_value("—")
            self._set_state(
                "Sin análisis todavía",
                "Pulsa «Analizar» para medir las carpetas de esta unidad.",
                "grid",
            )

    def _analyze_volume(self) -> None:
        root = self._current_root()
        if not root:
            return
        self._history.clear()
        self._start(root)

    def _analyze_path(self, path: str) -> None:
        self._start(path)

    def _start(self, root: str) -> None:
        if self._loading:
            return
        self._loading = True
        self._root = root
        self.path_label.setText(root)
        self.status_label.setText("Analizando tamaños… puede tardar en discos grandes.")
        self.analyze_button.setEnabled(False)
        self.up_button.setEnabled(False)
        self.stop_button.setVisible(True)
        self.stop_button.setEnabled(True)
        self._set_state(
            "Analizando…",
            "Se están midiendo las carpetas. Puedes detener el análisis cuando quieras.",
            "folder",
        )

        worker = FolderScanWorker(root)
        worker.progressed.connect(self._on_progress)
        worker.done.connect(self._on_done)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._on_finished)
        self._worker = worker
        worker.start()

    def _cancel(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self.stop_button.setEnabled(False)
            self.status_label.setText("Deteniendo el análisis…")

    def _on_progress(self, name: str, files: int, size: int) -> None:
        self.status_label.setText(
            f"Midiendo «{name}»… {human_count(files)} archivos "
            f"({human_size(size)})"
        )

    def _on_done(self, scan: object) -> None:
        if not isinstance(scan, folders.FolderScan):
            return
        self._scan = scan
        self._root = scan.root
        self.path_label.setText(scan.root)
        self._render_scan()
        self.view_stack.setCurrentWidget(self.table_card)
        self.status_label.setText(f"{scan.summary()}.")
        self._update_navigation()

    def _on_failed(self, message: str) -> None:
        self.status_label.setText(f"No se pudo analizar: {message}")
        self._set_state(
            "No se pudo analizar la carpeta",
            message or "Windows no permitió leer esa ruta.",
            "info",
        )

    def _on_finished(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        self._loading = False
        self.analyze_button.setEnabled(True)
        self.stop_button.setVisible(False)
        self._update_navigation()

    # ------------------------------------------------------------------ #

    def _set_state(self, title: str, text: str, icon_name: str) -> None:
        """Sustituye el mensaje central sin acumular widgets."""
        state = EmptyState(title, text, icon_name)
        previous = self.view_stack.widget(0)
        self.view_stack.insertWidget(0, state)
        if previous is not None:
            self.view_stack.removeWidget(previous)
            previous.deleteLater()
        self.view_stack.setCurrentWidget(state)

    def _render_scan(self) -> None:
        scan = self._scan
        if scan is None or self._palette is None:
            return

        self.total_card.set_value(
            human_size(scan.total_size),
            f"{human_count(scan.total_files)} archivos en total",
        )
        self.folders_card.set_value(
            human_count(scan.folder_count), "Carpetas de primer nivel"
        )
        self.loose_card.set_value(
            human_count(scan.loose_files),
            f"{human_size(scan.loose_size)} en la raíz",
        )

        self.table.setRowCount(0)
        for entry in scan.folders:
            row = self.table.rowCount()
            self.table.insertRow(row)

            name = QTableWidgetItem(entry.name)
            name.setData(PATH_ROLE, entry.path)
            name.setToolTip(entry.path)
            name.setIcon(icon("folder", self._palette.text_secondary, 15))
            self.table.setItem(row, 0, name)

            size = QTableWidgetItem(human_size(entry.size))
            size.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            self.table.setItem(row, 1, size)

            share = scan.share(entry)
            self.table.setCellWidget(row, 2, self._share_cell(share))

            files = QTableWidgetItem(human_count(entry.files))
            files.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            self.table.setItem(row, 3, files)

    def _share_cell(self, percent: float) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(4, 0, 6, 0)
        row.setSpacing(8)
        bar = UsageBar()
        bar.apply_colors(self._palette.ring_track, self._palette.accent)
        bar.set_ratio(percent / 100.0)
        row.addWidget(bar, 1)
        text = QLabel(f"{percent:.0f} %")
        text.setObjectName("Subtle")
        text.setMinimumWidth(38)
        text.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(text)
        return holder

    def _update_navigation(self) -> None:
        root = Path(self._root) if self._root else None
        can_up = bool(root and root.parent != root and root.exists())
        self.up_button.setEnabled(can_up and not self._loading)
        self.open_button.setEnabled(bool(root and root.exists()))

    def _go_up(self) -> None:
        if self._loading or not self._root:
            return
        current = Path(self._root)
        parent = current.parent
        if parent == current:
            return
        self._start(str(parent))

    def _open_current(self) -> None:
        if self._root:
            system.open_in_explorer(self._root)

    def _enter_row(self, row: int, _column: int) -> None:
        if self._loading:
            return
        item = self.table.item(row, 0)
        if item is None:
            return
        path = str(item.data(PATH_ROLE) or "")
        if path and Path(path).is_dir():
            self._start(path)
