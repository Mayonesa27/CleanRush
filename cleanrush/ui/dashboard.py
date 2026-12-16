"""Página principal: resumen, acciones, ubicaciones y resultados."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .icons import icon
from .pages import page_header
from .widgets import EmptyState, HeroCard, LocationTree, MetricCard, ResultTable, _divider


class DashboardPage(QWidget):
    """Vista de limpieza. Expone sus widgets para que la ventana los conecte."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 20, 26, 18)
        root.setSpacing(12)

        # ---------------------------------------------------------- cabecera
        header = QHBoxLayout()
        header.setSpacing(10)
        header.addWidget(
            page_header(
                "Limpiar",
                "Analiza, revisa cada archivo y decide qué se borra.",
            )[0],
            1,
        )

        self.admin_badge = QLabel()
        self.admin_badge.setObjectName("Badge")
        header.addWidget(self.admin_badge, 0, Qt.AlignmentFlag.AlignVCenter)

        self.admin_button = QPushButton("Elevar permisos")
        self.admin_button.setObjectName("Ghost")
        self.admin_button.setIcon(icon("shield", "#a99c90", 15))
        header.addWidget(self.admin_button)
        root.addLayout(header)

        # ------------------------------------------------------------ tarjetas
        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.files_card = MetricCard("Archivos encontrados", "folder")
        self.recycle_card = MetricCard("Papelera", "trash")
        self.disk_card = MetricCard("Espacio libre", "bolt")
        for card in (self.files_card, self.recycle_card, self.disk_card):
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            metrics.addWidget(card, 1)
        root.addLayout(metrics)

        self.hero = HeroCard()
        root.addWidget(self.hero)

        # ------------------------------------------------------------ acciones
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.scan_button = QPushButton("Analizar")
        self.scan_button.setObjectName("Primary")
        self.scan_button.setIcon(icon("play", "#1a1005", 15))
        self.cancel_button = QPushButton("Detener")
        self.cancel_button.setObjectName("Ghost")
        self.cancel_button.setVisible(False)
        self.clean_button = QPushButton("Limpiar seleccionado")
        self.clean_button.setIcon(icon("spark", "#f6efe8", 15))
        self.details_button = QPushButton("Ver archivos")
        self.details_button.setObjectName("Ghost")
        self.empty_bin_button = QPushButton("Vaciar papelera")
        self.empty_bin_button.setObjectName("Danger")
        actions.addWidget(self.scan_button)
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.clean_button)
        actions.addWidget(self.details_button)
        actions.addStretch(1)
        actions.addWidget(self.empty_bin_button)
        root.addLayout(actions)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.status_label = QLabel(
            "Marca las ubicaciones y pulsa «Analizar» para empezar."
        )
        self.status_label.setObjectName("Subtle")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        self.privilege_note = QLabel(
            "Sin permisos de administrador no se pueden limpiar las carpetas del sistema."
        )
        self.privilege_note.setObjectName("Subtle")
        self.privilege_note.setWordWrap(True)
        root.addWidget(self.privilege_note)

        # ------------------------------------------------------------ paneles
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(10)

        locations_card = QFrame()
        locations_card.setObjectName("Card")
        locations_layout = QVBoxLayout(locations_card)
        locations_layout.setContentsMargins(14, 12, 14, 12)
        locations_layout.setSpacing(8)

        locations_header = QHBoxLayout()
        title = QLabel("UBICACIONES")
        title.setObjectName("Section")
        locations_header.addWidget(title)
        locations_header.addStretch(1)
        self.all_button = QPushButton("Todo")
        self.all_button.setObjectName("Segment")
        self.all_button.setFixedHeight(24)
        self.none_button = QPushButton("Nada")
        self.none_button.setObjectName("Segment")
        self.none_button.setFixedHeight(24)
        locations_header.addWidget(self.all_button)
        locations_header.addWidget(self.none_button)
        locations_layout.addLayout(locations_header)

        self.location_tree = LocationTree()
        locations_layout.addWidget(self.location_tree, 1)

        locations_layout.addWidget(_divider())
        self.add_button = QPushButton("Añadir carpeta…")
        self.add_button.setObjectName("Ghost")
        self.add_button.setIcon(icon("folder", "#a99c90", 15))
        locations_layout.addWidget(self.add_button, 0, Qt.AlignmentFlag.AlignLeft)

        results_card = QFrame()
        results_card.setObjectName("Card")
        results_layout = QVBoxLayout(results_card)
        results_layout.setContentsMargins(14, 12, 14, 10)
        results_layout.setSpacing(8)

        results_header = QHBoxLayout()
        results_title = QLabel("RESULTADOS")
        results_title.setObjectName("Section")
        results_header.addWidget(results_title)
        results_header.addStretch(1)
        self.selection_label = QLabel("")
        self.selection_label.setObjectName("Subtle")
        results_header.addWidget(self.selection_label)
        results_layout.addLayout(results_header)

        self.table_stack = QStackedWidget()
        self.empty_state = EmptyState(
            "Nada que mostrar todavía",
            "Pulsa «Analizar» para contar los archivos temporales de las ubicaciones marcadas.",
            "grid",
        )
        self.result_table = ResultTable()
        self.table_stack.addWidget(self.empty_state)
        self.table_stack.addWidget(self.result_table)
        self.table_stack.setCurrentIndex(0)
        results_layout.addWidget(self.table_stack, 1)

        results_layout.addWidget(_divider())
        log_header = QHBoxLayout()
        log_title = QLabel("ACTIVIDAD")
        log_title.setObjectName("Section")
        log_header.addWidget(log_title)
        log_header.addStretch(1)
        self.log_toggle = QPushButton("Ocultar")
        self.log_toggle.setObjectName("Segment")
        self.log_toggle.setFixedHeight(22)
        log_header.addWidget(self.log_toggle)
        results_layout.addLayout(log_header)

        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("Log")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(96)
        self.log_view.setPlaceholderText("Registro de actividad")
        results_layout.addWidget(self.log_view)
        self.log_toggle.clicked.connect(self._toggle_log)

        splitter.addWidget(locations_card)
        splitter.addWidget(results_card)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([330, 640])
        root.addWidget(splitter, 1)

    # ------------------------------------------------------------------ #
    # Utilidades de la vista
    # ------------------------------------------------------------------ #

    def _toggle_log(self) -> None:
        visible = not self.log_view.isVisible()
        self.log_view.setVisible(visible)
        self.log_toggle.setText("Ocultar" if visible else "Mostrar")

    def set_results_visible(self, visible: bool) -> None:
        self.table_stack.setCurrentIndex(1 if visible else 0)

    def apply_colors(self, palette) -> None:
        self.hero.apply_colors(palette)
        self.result_table.set_colors(
            palette.success, palette.warning, palette.danger, palette.muted
        )
        self.empty_state.set_icon_color(palette.muted)
        self.scan_button.setIcon(icon("play", palette.accent_text, 15))
        self.clean_button.setIcon(icon("spark", palette.text, 15))
        self.add_button.setIcon(icon("folder", palette.text_secondary, 15))
        self.admin_button.setIcon(icon("shield", palette.text_secondary, 15))
