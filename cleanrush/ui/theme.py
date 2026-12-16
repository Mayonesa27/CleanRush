"""Temas visuales de CleanRush 2.1.

Un único acento cálido (ámbar/naranja) sobre superficies de carbón templado en
modo oscuro y de papel cálido en modo claro. La jerarquía se construye con
superficies y bordes suaves; el acento se reserva para lo accionable.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    background: str
    sidebar: str
    surface: str
    surface_alt: str
    surface_hover: str
    border: str
    border_soft: str
    text: str
    text_secondary: str
    muted: str
    accent: str
    accent_hover: str
    accent_soft: str
    accent_text: str
    danger: str
    danger_bg: str
    success: str
    success_bg: str
    warning: str
    warning_bg: str
    ring_track: str


DARK = Palette(
    background="#100e0c",
    sidebar="#16120f",
    surface="#1b1714",
    surface_alt="#241e19",
    surface_hover="#2c241d",
    border="#332a23",
    border_soft="#282119",
    text="#f6efe8",
    text_secondary="#a99c90",
    muted="#7d7267",
    accent="#ff8a3d",
    accent_hover="#ffa25f",
    accent_soft="#3a2416",
    accent_text="#1a1005",
    danger="#ff6b6b",
    danger_bg="#2e1513",
    success="#5dd39e",
    success_bg="#12291f",
    warning="#f7c860",
    warning_bg="#2e2410",
    ring_track="#2f2721",
)

LIGHT = Palette(
    background="#f7f3ee",
    sidebar="#fffdfa",
    surface="#ffffff",
    surface_alt="#f3ece4",
    surface_hover="#ece3d8",
    border="#e3d8cb",
    border_soft="#f0e7dc",
    text="#201a15",
    text_secondary="#6b5f54",
    muted="#9c8f82",
    accent="#e2661d",
    accent_hover="#c95716",
    accent_soft="#fdece0",
    accent_text="#ffffff",
    danger="#c0392b",
    danger_bg="#fdecea",
    success="#12855f",
    success_bg="#e7f7f0",
    warning="#a86a12",
    warning_bg="#fdf3dd",
    ring_track="#e9dfd3",
)


def stylesheet(palette: Palette, check_icon: str = "") -> str:
    """Hoja de estilos completa; *check_icon* es la marca de las casillas."""
    check_rule = f'image: url("{check_icon}");' if check_icon else ""
    return """
    QMainWindow, QDialog {{
        background-color: {background};
    }}
    QWidget {{
        color: {text};
        font-family: 'Segoe UI Variable Display', 'Segoe UI Variable', 'Segoe UI', sans-serif;
        font-size: 13px;
    }}
    QLabel {{
        background: transparent;
    }}
    QLabel#PageTitle {{
        font-size: 22px;
        font-weight: 700;
        letter-spacing: -0.3px;
    }}
    QLabel#PageSubtitle {{
        color: {text_secondary};
        font-size: 12px;
    }}
    QLabel#Section {{
        color: {muted};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.4px;
    }}
    QLabel#CardTitle {{
        font-size: 13px;
        font-weight: 600;
    }}
    QLabel#MetricValue {{
        font-size: 21px;
        font-weight: 700;
        letter-spacing: -0.5px;
    }}
    QLabel#MetricTitle {{
        color: {muted};
        font-size: 9px;
        font-weight: 700;
        letter-spacing: 1.3px;
    }}
    QLabel#MetricSub {{
        color: {text_secondary};
        font-size: 11px;
    }}
    QLabel#Subtle {{
        color: {text_secondary};
        font-size: 11px;
    }}
    QFrame#Card {{
        background-color: {surface};
        border: 1px solid {border_soft};
        border-radius: 12px;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QWidget#ScrollBody {{
        background: transparent;
    }}
    QLabel#DiskName {{
        font-size: 15px;
        font-weight: 700;
        letter-spacing: -0.2px;
    }}
    QLabel#DiskLetter {{
        background-color: {accent_soft};
        color: {accent};
        border: 1px solid {border};
        border-radius: 7px;
        padding: 3px 0;
        font-size: 11px;
        font-weight: 700;
    }}
    QFrame#Hero {{
        border: 1px solid {border};
        border-radius: 14px;
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {accent_soft}, stop:1 {surface});
    }}
    QFrame#Sidebar {{
        background-color: {sidebar};
        border: none;
        border-right: 1px solid {border_soft};
    }}
    QFrame#SidebarCard {{
        background-color: {surface};
        border: 1px solid {border_soft};
        border-radius: 10px;
    }}
    QFrame#Divider {{
        background-color: {border_soft};
        border: none;
        max-height: 1px;
        min-height: 1px;
    }}
    QFrame#Dot {{
        border-radius: 4px;
        border: none;
    }}
    QPushButton {{
        background-color: {surface_alt};
        color: {text};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 8px 16px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {surface_hover};
        border-color: {muted};
    }}
    QPushButton:pressed {{
        background-color: {surface};
    }}
    QPushButton:disabled {{
        color: {muted};
        border-color: {border_soft};
        background-color: {surface};
    }}
    QPushButton#Primary {{
        background-color: {accent};
        border: 1px solid {accent};
        color: {accent_text};
        padding: 9px 20px;
        font-weight: 700;
    }}
    QPushButton#Primary:hover {{
        background-color: {accent_hover};
        border-color: {accent_hover};
    }}
    QPushButton#Primary:disabled {{
        background-color: {surface_alt};
        border-color: {border_soft};
        color: {muted};
    }}
    QPushButton#Danger {{
        background-color: transparent;
        color: {danger};
        border: 1px solid {danger};
        font-weight: 600;
    }}
    QPushButton#Danger:hover {{
        background-color: {danger};
        color: #ffffff;
    }}
    QPushButton#Ghost {{
        background-color: transparent;
        border: 1px solid transparent;
        color: {text_secondary};
        padding: 7px 12px;
        font-weight: 500;
    }}
    QPushButton#Ghost:hover {{
        color: {text};
        background-color: {surface_alt};
        border-color: {border_soft};
    }}
    QPushButton#IconButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 2px;
    }}
    QPushButton#IconButton:hover {{
        background-color: {surface_alt};
        border-color: {border_soft};
    }}
    QPushButton#NavButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 9px;
        color: {text_secondary};
        text-align: left;
        padding: 9px 12px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton#NavButton:hover {{
        background-color: {surface_alt};
        color: {text};
    }}
    QPushButton#NavButton:checked {{
        background-color: {accent_soft};
        border: 1px solid {accent};
        color: {text};
    }}
    QPushButton#Segment {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        color: {text_secondary};
        padding: 6px 12px;
        font-size: 11px;
        font-weight: 600;
    }}
    QPushButton#Segment:hover {{
        color: {text};
    }}
    QPushButton#Segment:checked {{
        background-color: {surface_alt};
        border-color: {border};
        color: {text};
    }}
    QLabel#Badge {{
        background-color: {surface_alt};
        border: 1px solid {border_soft};
        border-radius: 6px;
        padding: 4px 10px;
        color: {text_secondary};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#BadgeWarn {{
        background-color: {warning_bg};
        border: 1px solid {warning};
        border-radius: 6px;
        padding: 4px 10px;
        color: {warning};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#BadgeOk {{
        background-color: {success_bg};
        border: 1px solid {success};
        border-radius: 6px;
        padding: 4px 10px;
        color: {success};
        font-size: 11px;
        font-weight: 600;
    }}
    QTreeWidget, QTableWidget, QListWidget {{
        background-color: transparent;
        border: none;
        gridline-color: transparent;
        selection-background-color: {surface_alt};
        selection-color: {text};
        alternate-background-color: transparent;
        outline: none;
    }}
    QTreeWidget::item, QTableWidget::item {{
        padding: 5px 6px;
        border: none;
    }}
    QTreeWidget::item:hover, QTableWidget::item:hover {{
        background-color: {surface_alt};
    }}
    QTreeWidget::branch {{
        background: transparent;
    }}
    QHeaderView {{
        background-color: transparent;
    }}
    QHeaderView::section {{
        background-color: transparent;
        color: {muted};
        border: none;
        border-bottom: 1px solid {border_soft};
        padding: 8px 6px;
        font-weight: 700;
        font-size: 9px;
        letter-spacing: 1.1px;
    }}
    QTableCornerButton::section {{
        background-color: transparent;
        border: none;
    }}
    QPlainTextEdit {{
        background-color: {surface};
        border: 1px solid {border_soft};
        border-radius: 8px;
        color: {text_secondary};
        padding: 6px 8px;
    }}
    QPlainTextEdit#Log {{
        background-color: transparent;
        border: none;
        color: {muted};
        font-family: 'Cascadia Mono', 'Consolas', monospace;
        font-size: 10px;
        padding: 2px 0;
    }}
    QProgressBar {{
        background-color: {ring_track};
        border: none;
        border-radius: 2px;
        max-height: 4px;
        min-height: 4px;
        text-align: center;
        color: transparent;
    }}
    QProgressBar::chunk {{
        background-color: {accent};
        border-radius: 2px;
    }}
    QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
        background-color: {surface_alt};
        border: 1px solid {border_soft};
        border-radius: 8px;
        padding: 7px 10px;
        color: {text};
        font-size: 12px;
        selection-background-color: {accent};
        selection-color: {accent_text};
    }}
    QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1px solid {accent};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {surface};
        border: 1px solid {border};
        border-radius: 8px;
        selection-background-color: {accent_soft};
        color: {text};
        padding: 4px;
        outline: none;
    }}
    QCheckBox {{
        spacing: 9px;
        color: {text};
        font-size: 12px;
    }}
    QCheckBox::indicator, QTreeWidget::indicator, QTableWidget::indicator {{
        width: 16px;
        height: 16px;
        border: 1px solid {border};
        border-radius: 4px;
        background-color: {surface};
    }}
    QCheckBox::indicator:hover, QTreeWidget::indicator:hover, QTableWidget::indicator:hover {{
        border-color: {accent};
    }}
    QCheckBox::indicator:checked, QTreeWidget::indicator:checked, QTableWidget::indicator:checked {{
        background-color: {accent};
        border-color: {accent};
        {check_rule}
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {border};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {muted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 8px;
    }}
    QScrollBar::handle:horizontal {{
        background: {border};
        border-radius: 4px;
        min-width: 30px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {muted};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: transparent;
    }}
    QToolTip {{
        background-color: {surface};
        color: {text};
        border: 1px solid {border};
        padding: 5px 8px;
        border-radius: 6px;
        font-size: 11px;
    }}
    QStackedWidget {{
        background-color: {background};
    }}
    QMessageBox {{
        background-color: {surface};
    }}
    QSplitter::handle:horizontal {{
        background: transparent;
        width: 10px;
    }}
    """.format(check_rule=check_rule, **palette.__dict__)


def resolve_theme(name: str) -> Palette:
    """Resuelve 'system' según la preferencia del sistema operativo."""
    if name == "light":
        return LIGHT
    if name == "dark":
        return DARK
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication

        instance = QApplication.instance()
        hints = instance.styleHints() if instance is not None else None
        if hints is not None and hints.colorScheme() == Qt.ColorScheme.Light:
            return LIGHT
    except Exception:  # noqa: BLE001 - ante cualquier duda, oscuro
        pass
    return DARK
