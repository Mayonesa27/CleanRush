"""Página de discos: todos los internos y externos con su detalle."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..core import disks
from ..core.formatting import human_count, human_size
from .icons import icon
from .pages import page_header
from .widgets import EmptyState, MetricCard, UsageBar, _divider


class DisksWorker(QThread):
    """Lee los discos fuera del hilo de la interfaz."""

    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def run(self) -> None:
        try:
            report = disks.collect()
        except Exception as exc:  # noqa: BLE001 - se informa en la página
            self.failed.emit(str(exc))
            return
        self.loaded.emit(report)


def _detail(caption: str, value: str) -> QWidget:
    """Bloque pequeño de etiqueta y valor para la ficha de un disco."""
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(2)
    label = QLabel(caption.upper())
    label.setObjectName("Section")
    text = QLabel(value or "—")
    text.setObjectName("Subtle")
    text.setWordWrap(True)
    layout.addWidget(label)
    layout.addWidget(text)
    return box


def _badge(text: str, object_name: str = "Badge") -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    return label


class VolumeRow(QWidget):
    """Una letra de unidad con su uso y su barra."""

    def __init__(self, volume: disks.Volume, palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(10)
        letter = QLabel(f"{volume.letter}:")
        letter.setObjectName("DiskLetter")
        letter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        letter.setFixedWidth(38)
        top.addWidget(letter, 0, Qt.AlignmentFlag.AlignTop)

        texts = QVBoxLayout()
        texts.setSpacing(1)
        name = QLabel(volume.label or "Sin etiqueta")
        name.setStyleSheet("font-weight: 600;")
        detail = QLabel(
            " · ".join(
                part
                for part in (volume.filesystem, volume.type_label, volume.root)
                if part
            )
        )
        detail.setObjectName("Subtle")
        texts.addWidget(name)
        texts.addWidget(detail)
        top.addLayout(texts, 1)

        usage = QLabel(
            f"{human_size(volume.used)} de {human_size(volume.total)}"
            if volume.total
            else "Sin datos de capacidad"
        )
        usage.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        usage.setStyleSheet("font-weight: 600;")
        top.addWidget(usage)

        free = QLabel(f"{human_size(volume.free)} libres")
        free.setObjectName("Subtle")
        free.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        free.setMinimumWidth(120)
        top.addWidget(free)
        layout.addLayout(top)

        bar = UsageBar()
        bar.apply_colors(palette.ring_track, palette.accent)
        bar.set_ratio(volume.ratio)
        bar_row = QHBoxLayout()
        bar_row.setContentsMargins(0, 0, 0, 0)
        bar_row.addSpacing(48)
        bar_row.addWidget(bar)
        layout.addLayout(bar_row)

        health = (volume.health or "").strip()
        if health and health.lower() not in {"healthy", "ok"}:
            warning = QLabel(f"Estado del volumen: {health}")
            warning.setObjectName("BadgeWarn")
            layout.addWidget(warning, 0, Qt.AlignmentFlag.AlignLeft)


class DiskCard(QFrame):
    """Ficha completa de un disco físico."""

    def __init__(self, disk: disks.PhysicalDisk, palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(10)
        symbol = QLabel()
        symbol.setPixmap(
            icon("usb" if disk.external else "disk", palette.accent, 22).pixmap(22, 22)
        )
        symbol.setFixedSize(24, 24)
        header.addWidget(symbol, 0, Qt.AlignmentFlag.AlignTop)

        titles = QVBoxLayout()
        titles.setSpacing(2)
        name = QLabel(disk.name)
        name.setObjectName("DiskName")
        name.setWordWrap(True)
        subtitle_parts = [
            f"Disco {disk.number}",
            disk.bus_label,
            disk.media_label,
        ]
        if disk.speed_label:
            subtitle_parts.append(disk.speed_label)
        subtitle = QLabel(" · ".join(part for part in subtitle_parts if part))
        subtitle.setObjectName("Subtle")
        titles.addWidget(name)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)

        badges = QHBoxLayout()
        badges.setSpacing(6)
        badges.addWidget(_badge(disk.position_label, "Badge"))
        if disk.media_label not in {"—", ""}:
            badges.addWidget(_badge(disk.media_label))
        if disk.system:
            badges.addWidget(_badge("Sistema"))
        if disk.boot:
            badges.addWidget(_badge("Arranque"))
        if disk.health:
            healthy = disk.health.lower() in {"healthy", "ok"}
            badges.addWidget(_badge(disk.health, "BadgeOk" if healthy else "BadgeWarn"))
        badges_widget = QWidget()
        badges_widget.setLayout(badges)
        header.addWidget(badges_widget, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        total = sum(volume.total for volume in disk.volumes) or disk.size
        used = sum(volume.used for volume in disk.volumes)
        free = sum(volume.free for volume in disk.volumes)
        summary = QHBoxLayout()
        summary.setSpacing(8)
        capacity = QLabel(
            f"{human_size(used)} usados de {human_size(total)}"
            if disk.volumes
            else human_size(disk.size)
        )
        capacity.setStyleSheet("font-weight: 600;")
        summary.addWidget(capacity)
        summary.addStretch(1)
        if disk.volumes:
            summary.addWidget(QLabel(f"{human_size(free)} libres"))
        layout.addLayout(summary)

        bar = UsageBar()
        bar.apply_colors(palette.ring_track, palette.accent)
        bar.set_ratio((used / total) if total else 0.0)
        layout.addWidget(bar)

        layout.addWidget(_divider())

        details = QGridLayout()
        details.setHorizontalSpacing(16)
        details.setVerticalSpacing(8)
        serial = disk.serial or "No disponible"
        cells = [
            ("Número de serie", serial),
            ("Firmware", disk.firmware or "No disponible"),
            ("Particiones", human_count(len(disk.partitions))),
            ("Estilo", disk.style or "—"),
            ("Estado", disk.status or "—"),
            ("Interfaz", disk.interface or disk.bus_label),
        ]
        for index, (caption, value) in enumerate(cells):
            details.addWidget(_detail(caption, value), index // 3, index % 3)
        for column in range(3):
            details.setColumnStretch(column, 1)
        layout.addLayout(details)

        layout.addWidget(_divider())
        volumes_title = QLabel("VOLÚMENES")
        volumes_title.setObjectName("Section")
        layout.addWidget(volumes_title)

        if disk.volumes:
            for index, volume in enumerate(disk.volumes):
                if index:
                    layout.addWidget(_divider())
                layout.addWidget(VolumeRow(volume, palette))
        else:
            empty = QLabel(
                "Este disco no tiene volúmenes montados con letra "
                "(reservado por el sistema, sin formatear o desmontado)."
            )
            empty.setObjectName("Subtle")
            empty.setWordWrap(True)
            layout.addWidget(empty)


class UnassignedCard(QFrame):
    """Volúmenes que Windows no supo asociar a un disco físico."""

    def __init__(self, volumes: tuple[disks.Volume, ...], palette, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        title = QLabel("VOLÚMENES SIN DISCO ASOCIADO")
        title.setObjectName("Section")
        layout.addWidget(title)
        for index, volume in enumerate(volumes):
            if index:
                layout.addWidget(_divider())
            layout.addWidget(VolumeRow(volume, palette))


class DisksPage(QWidget):
    """Todos los discos del equipo, internos y externos."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._report: disks.DiskReport | None = None
        self._worker: DisksWorker | None = None
        self._palette = None
        self._loading = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(10)
        header.addWidget(
            page_header(
                "Discos",
                "Todos los discos del equipo, internos y externos, con su capacidad, "
                "uso y datos técnicos.",
            )[0],
            1,
        )
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("Ghost")
        self.refresh_button.setIcon(icon("refresh", "#a99c90", 15))
        header.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignBottom)
        layout.addLayout(header)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.disk_count_card = MetricCard("Discos", "disk")
        self.capacity_card = MetricCard("Capacidad total", "bolt")
        self.free_card = MetricCard("Espacio libre", "spark")
        self.external_card = MetricCard("Externos", "usb")
        for card in (
            self.disk_count_card,
            self.capacity_card,
            self.free_card,
            self.external_card,
        ):
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            metrics.addWidget(card, 1)
        layout.addLayout(metrics)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.body = QWidget()
        self.body.setObjectName("ScrollBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 4, 0)
        self.body_layout.setSpacing(10)
        self.body_layout.addStretch(1)
        self.scroll.setWidget(self.body)
        layout.addWidget(self.scroll, 1)

        self.status_label = QLabel(
            "Abriendo esta sección se leen los discos del equipo."
        )
        self.status_label.setObjectName("Subtle")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.refresh_button.clicked.connect(lambda: self.refresh(force=True))

    # ------------------------------------------------------------------ #

    def apply_colors(self, palette) -> None:
        self._palette = palette
        self.refresh_button.setIcon(icon("refresh", palette.text_secondary, 15))
        self.disk_count_card.set_accent(palette.accent)
        self.capacity_card.set_accent(palette.accent)
        self.free_card.set_accent(palette.success)
        self.external_card.set_accent(palette.warning)
        if self._report is not None:
            self._render()

    def refresh_if_stale(self, max_age_seconds: float = 60.0) -> None:
        """Recarga si nunca se leyó o si los datos ya tienen un minuto."""
        if self._worker is not None and self._worker.isRunning():
            return
        if self._report is None:
            self.refresh()
            return
        try:
            gathered = datetime.fromisoformat(self._report.gathered_at)
        except (TypeError, ValueError):
            self.refresh()
            return
        age = (datetime.now() - gathered).total_seconds()
        if age >= max_age_seconds:
            self.refresh()

    def refresh(self, force: bool = False) -> None:
        if self._loading:
            return
        self._loading = True
        self.refresh_button.setEnabled(False)
        self.status_label.setText("Leyendo los discos del equipo…")
        self._show_message(
            "Leyendo discos…",
            "Se consulta Windows para reunir los volúmenes y los datos físicos.",
            "disk",
        )
        worker = DisksWorker()
        worker.loaded.connect(self._on_loaded)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._on_finished)
        self._worker = worker
        worker.start()

    def _on_loaded(self, report: object) -> None:
        if isinstance(report, disks.DiskReport):
            self.apply_report(report)

    def _on_failed(self, message: str) -> None:
        self._show_message(
            "No se pudieron leer los discos",
            message or "Windows no devolvió información.",
            "info",
        )
        self.status_label.setText(f"No se pudieron leer los discos: {message}")

    def _on_finished(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        self._loading = False
        self.refresh_button.setEnabled(True)

    def stop(self) -> None:
        """Espera al hilo al cerrar la ventana."""
        if self._worker is not None:
            self._worker.wait(3000)

    def apply_report(self, report: disks.DiskReport) -> None:
        self._report = report
        if self._palette is not None:
            self._render()

    # ------------------------------------------------------------------ #

    def _clear_body(self) -> None:
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

    def _show_message(self, title: str, text: str, icon_name: str) -> None:
        self._clear_body()
        state = EmptyState(title, text, icon_name)
        self.body_layout.addWidget(state, 1)
        self.body_layout.addStretch(1)

    def _render(self) -> None:
        report = self._report
        palette = self._palette
        if report is None or palette is None:
            return
        self._clear_body()

        disk_total = len(report.disks)
        self.disk_count_card.set_value(
            human_count(disk_total),
            "Internos y externos",
        )
        self.capacity_card.set_value(
            human_size(report.total_size), "Suma de todos los discos"
        )
        self.free_card.set_value(
            human_size(report.total_free),
            (
                f"{report.total_free / report.total_size * 100:.0f} % disponible"
                if report.total_size
                else "Sin datos"
            ),
        )
        self.external_card.set_value(
            human_count(report.external_count), "Conectados por USB o extraíbles"
        )

        if report.note:
            note = QLabel(report.note)
            note.setObjectName("BadgeWarn")
            note.setWordWrap(True)
            self.body_layout.addWidget(note)

        if not report.disks and not report.volumes:
            state = EmptyState(
                "No se encontraron discos",
                "Windows no devolvió ningún volumen montado. Pulsa «Actualizar».",
                "disk",
            )
            self.body_layout.addWidget(state, 1)
            self.body_layout.addStretch(1)
            self.status_label.setText("Sin discos que mostrar.")
            return

        for disk in report.disks:
            self.body_layout.addWidget(DiskCard(disk, palette))

        if report.unassigned:
            self.body_layout.addWidget(UnassignedCard(report.unassigned, palette))

        self.body_layout.addStretch(1)
        stamp = ""
        try:
            stamp = datetime.fromisoformat(report.gathered_at).strftime("%H:%M")
        except (TypeError, ValueError):
            pass
        detail = (
            f"{human_count(disk_total)} discos · "
            f"{human_count(report.volume_count)} volúmenes · "
            f"{human_size(report.total_size)} en total"
        )
        if stamp:
            detail += f" · actualizado a las {stamp}"
        self.status_label.setText(detail)
