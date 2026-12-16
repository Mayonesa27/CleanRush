"""Widgets propios del rediseño de CleanRush 2.1."""

from __future__ import annotations

from typing import Iterable, Sequence

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core.formatting import human_count, human_size
from ..core.locations import Location
from ..core.models import LocationScan, ScanReport
from .assets import app_pixmap
from .icons import icon

KEY_ROLE = Qt.ItemDataRole.UserRole
SIZE_ROLE = Qt.ItemDataRole.UserRole + 1


# --------------------------------------------------------------------------- #
# Identidad y navegación
# --------------------------------------------------------------------------- #


class LogoMark(QWidget):
    """Logotipo pintado (degradado cálido + estrella)."""

    def __init__(self, size: int = 38, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._pixmap = app_pixmap(size)

    def paintEvent(self, _event) -> None:  # noqa: N802 - API de Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.drawPixmap(0, 0, self._pixmap)
        painter.end()


class NavButton(QPushButton):
    """Elemento de la barra lateral; conmuta color de icono al activarse."""

    def __init__(
        self, key: str, label: str, icon_name: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(label, parent)
        self.key = key
        self._icon_name = icon_name
        self._active_color = "#ff8a3d"
        self._idle_color = "#a99c90"
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(17, 17))
        self.setMinimumHeight(38)
        self.toggled.connect(self._sync_icon)
        self._sync_icon()

    def apply_colors(self, active: str, idle: str) -> None:
        self._active_color = active
        self._idle_color = idle
        self._sync_icon()

    def _sync_icon(self, _checked: bool = False) -> None:
        color = self._active_color if self.isChecked() else self._idle_color
        self.setIcon(icon(self._icon_name, color, 18))


class UsageBar(QWidget):
    """Barra fina de ocupación de disco, pintada a mano."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(6)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._ratio = 0.0
        self._track = QColor("#332a23")
        self._fill = QColor("#ff8a3d")

    def apply_colors(self, track: str, fill: str) -> None:
        self._track = QColor(track)
        self._fill = QColor(fill)
        self.update()

    def set_ratio(self, ratio: float) -> None:
        self._ratio = min(max(float(ratio), 0.0), 1.0)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - API de Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._track)
        painter.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 3, 3)
        width = self.width() * self._ratio
        if width > 0:
            painter.setBrush(self._fill)
            painter.drawRoundedRect(QRectF(0, 0, max(width, 3.0), self.height()), 3, 3)
        painter.end()


class Sidebar(QFrame):
    """Barra lateral con navegación, almacenamiento y estado de permisos."""

    navigated = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(242)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        brand.addWidget(LogoMark(38))
        names = QVBoxLayout()
        names.setSpacing(0)
        name = QLabel("CleanRush")
        name.setStyleSheet("font-size: 15px; font-weight: 700; letter-spacing: -0.2px;")
        version = QLabel(f"versión {__version__}")
        version.setObjectName("Subtle")
        names.addWidget(name)
        names.addWidget(version)
        brand.addLayout(names, 1)
        layout.addLayout(brand)

        layout.addSpacing(18)

        self.buttons: dict[str, NavButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        layout.addWidget(self._section("ESPACIO DE TRABAJO"))
        self._add_nav(layout, "clean", "Limpiar", "spark")
        self._add_nav(layout, "disks", "Discos", "disk")
        self._add_nav(layout, "folders", "Mapa", "grid")
        self._add_nav(layout, "history", "Historial", "clock")

        layout.addSpacing(14)
        layout.addWidget(self._section("APLICACIÓN"))
        self._add_nav(layout, "settings", "Ajustes", "sliders")
        self._add_nav(layout, "about", "Acerca de", "info")

        layout.addStretch(1)

        storage = QFrame()
        storage.setObjectName("SidebarCard")
        inner = QVBoxLayout(storage)
        inner.setContentsMargins(12, 10, 12, 11)
        inner.setSpacing(6)
        title = QLabel("ALMACENAMIENTO")
        title.setObjectName("Section")
        inner.addWidget(title)
        self.storage_bar = UsageBar()
        inner.addWidget(self.storage_bar)
        self.storage_label = QLabel("—")
        self.storage_label.setObjectName("Subtle")
        self.storage_label.setWordWrap(True)
        inner.addWidget(self.storage_label)
        self.storage_root = QLabel("")
        self.storage_root.setObjectName("Subtle")
        inner.addWidget(self.storage_root)
        layout.addWidget(storage)

        self.admin_label = QLabel()
        self.admin_label.setObjectName("Badge")
        self.admin_label.setWordWrap(True)
        self.admin_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.admin_label)

    def _section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Section")
        label.setContentsMargins(12, 6, 0, 4)
        return label

    def _add_nav(self, layout: QVBoxLayout, key: str, label: str, icon_name: str) -> None:
        button = NavButton(key, label, icon_name)
        button.clicked.connect(lambda _checked=False, value=key: self.navigated.emit(value))
        self._group.addButton(button)
        self.buttons[key] = button
        layout.addWidget(button)

    def set_active(self, key: str) -> None:
        button = self.buttons.get(key)
        if button is not None and not button.isChecked():
            button.setChecked(True)

    def apply_colors(self, palette, check_icon: str = "") -> None:
        for button in self.buttons.values():
            button.apply_colors(palette.accent, palette.text_secondary)
        self.storage_bar.apply_colors(palette.border, palette.accent)

    def set_storage(self, free_text: str, total_text: str, used_ratio: float, root: str) -> None:
        self.storage_bar.set_ratio(used_ratio)
        self.storage_label.setText(f"{free_text} libres de {total_text}")
        self.storage_root.setText(f"Unidad {root}" if root else "")

    def set_admin(self, admin: bool) -> None:
        self.admin_label.setText(
            "Administrador" if admin else "Sin permisos de administrador"
        )
        self.admin_label.setObjectName("BadgeOk" if admin else "BadgeWarn")
        self.admin_label.style().unpolish(self.admin_label)
        self.admin_label.style().polish(self.admin_label)


# --------------------------------------------------------------------------- #
# Tarjetas, anillo y estados
# --------------------------------------------------------------------------- #


class Ring(QWidget):
    """Anillo de progreso con texto central; admite modo indeterminado."""

    def __init__(self, diameter: int = 118, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(diameter, diameter)
        self._value = 0.0
        self._text = "—"
        self._caption = ""
        self._indeterminate = False
        self._angle = 0
        self._accent = QColor("#ff8a3d")
        self._track = QColor("#2f2721")
        self._text_color = QColor("#f6efe8")
        self._caption_color = QColor("#a99c90")
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)

    def apply_colors(self, palette) -> None:
        self._accent = QColor(palette.accent)
        self._track = QColor(palette.ring_track)
        self._text_color = QColor(palette.text)
        self._caption_color = QColor(palette.text_secondary)
        self.update()

    def set_value(self, value: float, text: str, caption: str = "") -> None:
        self._timer.stop()
        self._indeterminate = False
        self._value = min(max(float(value), 0.0), 100.0)
        self._text = text
        self._caption = caption
        self.update()

    def set_indeterminate(self, active: bool = True) -> None:
        self._indeterminate = active
        if active:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._angle = (self._angle + 14) % 360
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - API de Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        side = min(self.width(), self.height())
        inset = 7.0
        rect = QRectF(
            (self.width() - side) / 2 + inset,
            (self.height() - side) / 2 + inset,
            side - inset * 2,
            side - inset * 2,
        )
        thickness = max(7.0, side * 0.075)

        pen = QPen(self._track, thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawEllipse(rect)

        pen = QPen(self._accent, thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        if self._indeterminate:
            painter.drawArc(rect, -self._angle * 16, 100 * 16)
        elif self._value > 0:
            painter.drawArc(rect, 90 * 16, -int(360 * self._value / 100) * 16)

        text_font = QFont(self.font())
        text_font.setPointSizeF(max(11.0, side * 0.16))
        text_font.setBold(True)
        painter.setFont(text_font)
        painter.setPen(self._text_color)
        painter.drawText(
            QRectF(0, self.height() * 0.33, self.width(), self.height() * 0.34),
            int(Qt.AlignmentFlag.AlignCenter),
            self._text,
        )
        painter.end()


class MetricCard(QFrame):
    """Tarjeta compacta con etiqueta, valor grande y detalle."""

    def __init__(
        self, title: str, icon_name: str = "spark", parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._icon_name = icon_name
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(3)

        header = QHBoxLayout()
        header.setSpacing(6)
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(14, 14)
        title_label = QLabel(title.upper())
        title_label.setObjectName("MetricTitle")
        header.addWidget(self._icon_label)
        header.addWidget(title_label)
        header.addStretch(1)
        layout.addLayout(header)

        self.value = QLabel("—")
        self.value.setObjectName("MetricValue")
        layout.addWidget(self.value)

        self.sub_label = QLabel("")
        self.sub_label.setObjectName("MetricSub")
        layout.addWidget(self.sub_label)

        self.set_accent("#ff8a3d")

    def set_value(self, text: str, tooltip: str = "") -> None:
        self.value.setText(text)
        self.sub_label.setText(tooltip)
        self.setToolTip(tooltip)
        self.value.setToolTip(tooltip)

    def set_accent(self, color: str) -> None:
        self._icon_label.setPixmap(icon(self._icon_name, color, 14).pixmap(14, 14))


class HeroCard(QFrame):
    """Panel principal: espacio seleccionado y proporción del análisis."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Hero")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 16, 18, 16)
        layout.setSpacing(18)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.section = QLabel("SELECCIONADO PARA LIMPIAR")
        self.section.setObjectName("Section")
        self.value = QLabel("—")
        self.value.setStyleSheet(
            "font-size: 32px; font-weight: 700; letter-spacing: -1px;"
        )
        self.sub_label = QLabel("Marca las ubicaciones y pulsa «Analizar».")
        self.sub_label.setObjectName("Subtle")
        self.sub_label.setWordWrap(True)
        texts.addStretch(1)
        texts.addWidget(self.section)
        texts.addWidget(self.value)
        texts.addWidget(self.sub_label)
        texts.addStretch(1)
        layout.addLayout(texts, 1)

        right = QVBoxLayout()
        right.setSpacing(2)
        self.ring = Ring(108)
        right.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignHCenter)
        self.ring_caption = QLabel("")
        self.ring_caption.setObjectName("Subtle")
        self.ring_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(self.ring_caption)
        layout.addLayout(right)

        self.set_value("—", "Marca las ubicaciones y pulsa «Analizar».")

    def set_value(self, text: str, sub: str = "") -> None:
        self.value.setText(text)
        self.sub_label.setText(sub)

    def set_progress(self, percent: float, caption: str = "") -> None:
        self.ring.set_value(percent, f"{int(round(percent))}%")
        self.ring_caption.setText(caption)
        self.ring.setToolTip(caption)

    def set_busy(self, busy: bool, text: str = "Analizando…") -> None:
        if busy:
            self.ring.set_indeterminate(True)
            self.value.setText(text)
            self.sub_label.setText("Contando archivos y midiendo su tamaño.")
        else:
            self.ring.set_indeterminate(False)

    def apply_colors(self, palette) -> None:
        self.ring.apply_colors(palette)


class EmptyState(QWidget):
    """Mensaje centrado para listas vacías."""

    def __init__(
        self,
        title: str,
        text: str,
        icon_name: str = "spark",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(8)
        layout.addStretch(1)

        self._icon = QLabel()
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_name = icon_name
        self._icon_color = "#7d7267"
        self._refresh_icon()
        layout.addWidget(self._icon)

        heading = QLabel(title)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size: 13px; font-weight: 600;")
        layout.addWidget(heading)

        description = QLabel(text)
        description.setObjectName("Subtle")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addStretch(1)

    def _refresh_icon(self) -> None:
        self._icon.setPixmap(
            icon(self._icon_name, self._icon_color, 34).pixmap(34, 34)
        )

    def set_icon_color(self, color: str) -> None:
        self._icon_color = color
        self._refresh_icon()


def _divider() -> QFrame:
    line = QFrame()
    line.setObjectName("Divider")
    line.setFixedHeight(1)
    return line


# --------------------------------------------------------------------------- #
# Ubicaciones
# --------------------------------------------------------------------------- #


class LocationTree(QTreeWidget):
    """Ubicaciones agrupadas por categoría, con casilla de selección."""

    selection_changed = pyqtSignal()
    info_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setHeaderLabels(["Ubicación", "Tamaño", ""])
        self.setRootIsDecorated(True)
        self.setAlternatingRowColors(False)
        self.setUniformRowHeights(True)
        self.setIndentation(16)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(1, 82)
        self.setColumnWidth(2, 30)
        self.setColumnHidden(1, True)
        self.setIconSize(QSize(15, 15))
        self.itemChanged.connect(self._on_item_changed)

    def populate(
        self,
        locations: Sequence[Location],
        *,
        disabled: Iterable[str] = (),
        include_risky: bool = False,
    ) -> None:
        disabled_set = set(disabled)
        self.blockSignals(True)
        self.clear()
        groups: dict[str, QTreeWidgetItem] = {}
        for location in locations:
            if location.risky and not include_risky:
                continue
            parent = groups.get(location.category)
            if parent is None:
                parent = QTreeWidgetItem(self, [location.category, "", ""])
                parent.setFirstColumnSpanned(True)
                font = parent.font(0)
                font.setBold(True)
                font.setPointSizeF(9.0)
                font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
                parent.setFont(0, font)
                parent.setFlags(Qt.ItemFlag.ItemIsEnabled)
                groups[location.category] = parent
            item = QTreeWidgetItem(parent, [location.name, "", ""])
            item.setData(0, KEY_ROLE, location.key)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            enabled = location.default_enabled and location.key not in disabled_set
            item.setCheckState(0, Qt.CheckState.Checked if enabled else Qt.CheckState.Unchecked)
            tooltip = location.description
            if location.note:
                tooltip += f"\n\nAviso: {location.note}"
            if location.risky:
                tooltip += "\n\nUbicación marcada como arriesgada."
            item.setToolTip(0, tooltip)
            item.setToolTip(1, tooltip)
            item.setSizeHint(0, QSize(0, 30))
            self.setItemWidget(item, 2, self._info_button(location.key))
        self.expandAll()
        self.blockSignals(False)

    def _info_button(self, key: str) -> QPushButton:
        button = QPushButton()
        button.setObjectName("IconButton")
        button.setFixedSize(24, 24)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIcon(icon("info", "#7d7267", 14))
        button.setIconSize(QSize(14, 14))
        button.setToolTip("Muestra las carpetas que se revisan y qué archivos se borran.")
        button.clicked.connect(lambda _checked=False, value=key: self.info_requested.emit(value))
        return button

    def add_location(self, location: Location) -> None:
        """Añade una ubicación nueva al árbol ya poblado, marcada para analizar."""
        self.blockSignals(True)
        parent: QTreeWidgetItem | None = None
        for index in range(self.topLevelItemCount()):
            candidate = self.topLevelItem(index)
            if candidate.text(0) == location.category:
                parent = candidate
                break
        if parent is None:
            parent = QTreeWidgetItem(self, [location.category, "", ""])
            parent.setFirstColumnSpanned(True)
            font = parent.font(0)
            font.setBold(True)
            font.setPointSizeF(9.0)
            parent.setFont(0, font)
            parent.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item = QTreeWidgetItem(parent, [location.name, "", ""])
        item.setData(0, KEY_ROLE, location.key)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(0, Qt.CheckState.Checked)
        tooltip = location.description
        if location.note:
            tooltip += f"\n\nAviso: {location.note}"
        item.setToolTip(0, tooltip)
        item.setToolTip(1, tooltip)
        item.setSizeHint(0, QSize(0, 30))
        self.setItemWidget(item, 2, self._info_button(location.key))
        parent.setExpanded(True)
        self.blockSignals(False)
        self.selection_changed.emit()

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if column == 0 and item.data(0, KEY_ROLE):
            self.selection_changed.emit()

    def checked_keys(self) -> list[str]:
        keys: list[str] = []
        root = self.invisibleRootItem()
        for index in range(root.childCount()):
            category = root.child(index)
            for child_index in range(category.childCount()):
                item = category.child(child_index)
                if item.checkState(0) == Qt.CheckState.Checked:
                    key = item.data(0, KEY_ROLE)
                    if key:
                        keys.append(str(key))
        return keys

    def set_all(self, checked: bool) -> None:
        self.blockSignals(True)
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        root = self.invisibleRootItem()
        for index in range(root.childCount()):
            category = root.child(index)
            for child_index in range(category.childCount()):
                category.child(child_index).setCheckState(0, state)
        self.blockSignals(False)
        self.selection_changed.emit()

    def set_sizes(self, report: ScanReport) -> None:
        self.blockSignals(True)
        root = self.invisibleRootItem()
        for index in range(root.childCount()):
            category = root.child(index)
            category_total = 0
            for child_index in range(category.childCount()):
                item = category.child(child_index)
                key = item.data(0, KEY_ROLE)
                scan = report.scan_for(str(key)) if key else None
                if scan is None or not scan.files:
                    item.setText(1, "")
                    item.setForeground(1, QColor("#7d7267"))
                    continue
                category_total += scan.total_size
                item.setText(1, human_size(scan.total_size))
                item.setTextAlignment(
                    1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                item.setToolTip(
                    1,
                    f"{human_count(scan.count)} archivos · {human_size(scan.total_size)}",
                )
            category.setText(1, human_size(category_total) if category_total else "")
            category.setTextAlignment(
                1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        self.setColumnHidden(1, not any(scan.files for scan in report.scans))
        self.blockSignals(False)


# --------------------------------------------------------------------------- #
# Resultados
# --------------------------------------------------------------------------- #


class ResultTable(QTableWidget):
    """Una fila por ubicación analizada, con selección para limpiar."""

    HEADERS = ("", "Ubicación", "Categoría", "Archivos", "Tamaño", "Estado")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(0, len(self.HEADERS), parent)
        self.setHorizontalHeaderLabels(list(self.HEADERS))
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(38)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setShowGrid(False)
        self.setAlternatingRowColors(False)
        self.setSortingEnabled(False)
        self.setWordWrap(False)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for column in (2, 3, 4, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self.setColumnWidth(0, 36)
        self._scans: dict[str, LocationScan] = {}
        self._success = "#5dd39e"
        self._warning = "#f7c860"
        self._danger = "#ff6b6b"
        self._muted = "#7d7267"

    def set_colors(
        self, success: str, warning: str, danger: str, muted: str
    ) -> None:
        self._success = success
        self._warning = warning
        self._danger = danger
        self._muted = muted

    def populate(self, report: ScanReport, *, keep_selection: set[str] | None = None) -> None:
        keep: set[str] = set(keep_selection or set())
        self._scans = {}
        rows = [scan for scan in report.scans if scan.files]
        rows.sort(key=lambda scan: scan.total_size, reverse=True)
        self.blockSignals(True)
        try:
            self.setRowCount(len(rows))
            for row, scan in enumerate(rows):
                self._scans[scan.key] = scan
                check = QTableWidgetItem()
                check.setFlags(
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsUserCheckable
                    | Qt.ItemFlag.ItemIsSelectable
                )
                checked = scan.key in keep if keep else True
                check.setCheckState(
                    Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
                )
                self.setItem(row, 0, check)

                name = QTableWidgetItem(scan.name)
                name.setData(KEY_ROLE, scan.key)
                self.setItem(row, 1, name)

                category = QTableWidgetItem(scan.category)
                category.setForeground(QColor(self._muted))
                self.setItem(row, 2, category)

                files = QTableWidgetItem(human_count(scan.count))
                files.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                self.setItem(row, 3, files)

                size = QTableWidgetItem(human_size(scan.total_size))
                size.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                self.setItem(row, 4, size)

                status_text = "Listo"
                status_color = self._success
                if scan.truncated:
                    status_text = "Limitado por tamaño"
                    status_color = self._warning
                elif scan.errors:
                    status_text = f"{scan.errors} avisos"
                    status_color = self._danger
                status_item = QTableWidgetItem(status_text)
                status_item.setForeground(QColor(status_color))
                self.setItem(row, 5, status_item)
        finally:
            self.blockSignals(False)

    def checked_keys(self) -> list[str]:
        keys: list[str] = []
        for row in range(self.rowCount()):
            check = self.item(row, 0)
            name = self.item(row, 1)
            if check is None or name is None:
                continue
            if check.checkState() == Qt.CheckState.Checked:
                key = name.data(KEY_ROLE)
                if key:
                    keys.append(str(key))
        return keys

    def set_all(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        self.blockSignals(True)
        try:
            for row in range(self.rowCount()):
                item = self.item(row, 0)
                if item is not None:
                    item.setCheckState(state)
        finally:
            self.blockSignals(False)

    def selected_key(self) -> str | None:
        row = self.currentRow()
        if row < 0:
            return None
        item = self.item(row, 1)
        return str(item.data(KEY_ROLE)) if item is not None else None

    def scan_for(self, key: str) -> LocationScan | None:
        return self._scans.get(key)

    def mark_cleaned(self, keys: Iterable[str], message: str = "Limpiado") -> None:
        cleaned = set(keys)
        for row in range(self.rowCount()):
            name_item = self.item(row, 1)
            if name_item is None:
                continue
            key = name_item.data(KEY_ROLE)
            if key in cleaned:
                status = QTableWidgetItem(message)
                status.setForeground(QColor(self._success))
                self.setItem(row, 5, status)
                check = self.item(row, 0)
                if check is not None:
                    check.setCheckState(Qt.CheckState.Unchecked)

    def checked_entries(self) -> list:
        entries: list = []
        for key in self.checked_keys():
            scan = self._scans.get(key)
            if scan is not None:
                entries.extend(scan.files)
        return entries

    def checked_size(self) -> int:
        return sum(entry.size for entry in self.checked_entries())
