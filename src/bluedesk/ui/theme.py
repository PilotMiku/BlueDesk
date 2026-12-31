"""Adaptive Qt palette and shared styles for the desktop app."""
from __future__ import annotations

from string import Template

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

_LIGHT = dict(
    bg="#e2edfb", text="#112541", muted="#435c77", faint="#516681", accent="#095cd6",
    green="#067859", amber="#94530a", red="#c43654", cyan="#007c92", pink="#ae3c8d",
    panel="rgba(247,251,255,210)", card="rgba(255,255,255,204)", field="rgba(251,253,255,190)",
    edge="rgba(255,255,255,224)", inset="rgba(30,67,120,27)", raised="#ffffff",
    track="rgba(55,93,154,29)", selected="rgba(188,222,255,212)", disabled="#738298",
    ghost="rgba(241,248,255,164)", hint="rgba(53,133,253,24)", tile="rgba(255,255,255,130)", hero="rgba(240,249,255,144)",
    stripe="#f4f8ff", blue="#1472ef", thumb="rgba(55,84,119,90)", ring="#dbe9f6",
    choice_track="#e1ecfa", choice_edge="#cdddf1", choice_active="#ffffff", choice_ink="#104ea8",
    choice_hover="#e6f1ff",
)
_DARK = dict(
    bg="#0e1a31", text="#f1f6ff", muted="#bdcce1", faint="#a8bbd6", accent="#8bc9ff",
    green="#63e4bc", amber="#ffcd80", red="#ff95ab", cyan="#6be9ff", pink="#ffa0dc",
    panel="rgba(16,29,50,219)", card="rgba(27,44,70,214)", field="rgba(7,19,37,148)",
    edge="rgba(201,232,255,44)", inset="rgba(182,220,255,46)", raised="#203956",
    track="rgba(10,19,36,82)", selected="rgba(56,126,215,96)", disabled="#8395ae",
    ghost="rgba(177,218,255,24)", hint="rgba(79,160,255,42)", tile="rgba(178,216,255,20)", hero="rgba(21,43,77,154)",
    stripe="#1a2a44", blue="#2478f8", thumb="rgba(155,191,237,90)", ring="#355070",
    choice_track="#10223d", choice_edge="#344966", choice_active="#b9e7ff", choice_ink="#0b334e",
    choice_hover="#294869",
)
_colors = _LIGHT
_dark = False
_reduced = False


def color(role: str) -> str:
    return _colors[role]


def dark() -> bool:
    return _dark


def reduced_motion() -> bool:
    return _reduced


_STYLES = Template("""
* { font-size: 13px; }
QWidget { color: $text; }
QMainWindow, QDialog { background: $bg; }
QLabel, QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget,
QStackedWidget, QTabWidget, QTabBar, QStatusBar, QSplitter::handle {
    background: transparent; border: none;
}
QFrame#Sidebar { background: $panel; border: 1px solid $edge; border-radius: 22px; }
QFrame#Card { background: $card; border: 1px solid $edge; border-radius: 20px; }
QFrame#Hero { background: $hero; border: 1px solid $edge; border-radius: 22px; }
QFrame#SubCard { background: $tile; border: 1px solid $edge; border-radius: 15px; }
QFrame#DeviceCard { border: 1px solid transparent; border-radius: 15px; }
QFrame#DeviceCard:hover { border-color: $edge; background: $ghost; }
QFrame#DeviceCard[selected="true"] { background: $selected; border-color: $blue; }
QFrame#Notice { background: rgba(238,163,41,25); border: 1px solid rgba(223,143,42,62); border-radius: 14px; }
QFrame#InfoBanner { background: $hint; border: 1px solid $inset; border-radius: 14px; }
QLabel#AppTitle { font-size: 22px; font-weight: 750; }
QLabel#AppSubtitle, QLabel#Muted { color: $muted; }
QLabel#Faint { color: $faint; font-size: 12px; }
QLabel#HeroTitle { font-size: 26px; font-weight: 700; }
QLabel#SectionTitle { font-size: 16px; font-weight: 650; }
QFrame#SubCard[overview="true"] { background: $tile; border-radius: 18px; border-color: $edge; }
QFrame#SubCard[overview="true"]:focus { border-color: $blue; }
QLabel#OverviewCount { font-size: 31px; font-weight: 700; }
QListView#SummaryList { background: transparent; border: none; outline: none; }
QLabel#MetricValue { font-size: 26px; font-weight: 700; }
QLabel#MetricValueSmall { font-size: 22px; font-weight: 680; }
QLabel#MetricLabel { color: $muted; font-size: 12px; font-weight: 600; }
QLabel#PercentBig { font-size: 34px; font-weight: 700; }
QLabel#Pill {
    color: $muted; background: $track; border-radius: 10px;
    padding: 3px 8px; font-size: 11px; font-weight: 600;
}
QLabel#Pill[tone="green"] { background: rgba(16,190,129,35); color: $green; }
QLabel#Pill[tone="blue"] { background: $hint; color: $accent; }
QLabel#Pill[tone="amber"] { background: rgba(249,166,54,44); color: $amber; }
QLabel#Pill[tone="red"] { background: rgba(249,78,114,35); color: $red; }
QLabel#Pill[tone="pink"] { background: rgba(222,87,194,33); color: $pink; }
QLabel#BannerTitle { font-weight: 700; color: $amber; }
QLabel#BannerText { color: $muted; }
QPushButton, QToolButton {
    padding: 6px 13px; min-height: 18px; background: $ghost; color: $text;
    border: 1px solid $inset; border-top-color: $edge; border-radius: 15px; font-weight: 550;
}
QFrame#TopBar QPushButton { min-height: 26px; padding: 6px 15px; border-radius: 20px; border-color: $edge; }
QPushButton:hover, QToolButton:hover { background: $card; border-color: $thumb; }
QPushButton:focus, QToolButton:focus { border-color: $blue; }
QPushButton[variant="primary"] {
    color: white; font-weight: 600; border: 1px solid rgba(255,255,255,117);
    background: qlineargradient(x1:0, y1:0, x2:0.85, y2:1, stop:0 #148dfc, stop:1 #2459e6);
}
QPushButton[variant="primary"]:hover { background: #2479ff; }
QPushButton[variant="danger"] { background: rgba(247,70,99,36); color: $red; border-color: rgba(246,64,97,60); }
QPushButton[variant="danger"]:hover { background: rgba(247,70,99,53); }
QPushButton[variant="media"] { font-size: 17px; border-radius: 17px; padding: 5px 9px; }
QPushButton:pressed, QToolButton:pressed { background: $selected; border-color: $blue; color: $text; }
QPushButton:disabled, QPushButton[variant="primary"]:disabled { color: $disabled; background: $track; border-color: transparent; }
QPushButton::menu-indicator { image: none; width: 0px; }
#FilterChip { padding: 2px 3px; color: $muted; font-size: 12px; background: transparent;
    border-radius: 15px; border: 1px solid transparent; }
#FilterChip:hover { color: $accent; }
#FilterChip:checked { color: $choice_ink; font-weight: 650; }
#FilterChip:focus { border-color: $blue; }
QToolButton#IconButton { min-height: 26px; min-width: 26px; padding: 1px; border-radius: 14px; font-size: 18px; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    color: $text; background: $field; border: 1px solid $inset; border-radius: 15px;
    padding: 7px 12px; min-height: 18px; selection-background-color: $blue; selection-color: white;
}
QLineEdit:focus, QComboBox:focus { border-color: $blue; }
QComboBox { combobox-popup: 0; min-height: 22px; padding: 6px 32px 6px 12px; border-radius: 17px;
    background: $ghost; border-color: $choice_edge; font-weight: 550; }
QComboBox:hover, QComboBox:on { background: $choice_hover; border-color: $blue; }
QComboBox:disabled { color: $disabled; background: $track; }
QComboBox::drop-down { width: 30px; border: none; }
QComboBox::down-arrow { image: none; }
QComboBox QAbstractItemView, QMenu { background: $raised; border: 1px solid $choice_edge;
    border-radius: 16px; padding: 5px; outline: none; }
QMenu::item { padding: 10px 30px 10px 24px; border-radius: 11px; }
QMenu::item:selected { background: $choice_hover; color: $text; }
QMenu::separator { height: 1px; background: $inset; margin: 4px; }
QTextEdit, QPlainTextEdit, QTextBrowser, QTreeView, QTableWidget {
    background: $field; alternate-background-color: $stripe; border: 1px solid $inset;
    border-radius: 12px; padding: 6px; selection-background-color: $selected; selection-color: $text;
}
QTextBrowser { font-family: "Menlo", "Consolas", monospace; font-size: 12px; }
QTreeWidget::item, QTableWidget::item { padding: 4px; }
QHeaderView::section { color: $muted; background: $stripe; font-weight: 600; padding: 6px; border: none; }
QTabWidget::pane { border: none; background: transparent; top: 0px; }
QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: $track; }
QSlider::sub-page:horizontal { background: $blue; border-radius: 3px; }
QSlider::handle:horizontal { background: white; border: 1px solid #a5b8d4; width: 20px; margin: -8px 0px; border-radius: 11px; }
QSlider::groove:vertical { width: 5px; background: $track; border-radius: 2px; }
QSlider::add-page:vertical { background: $blue; border-radius: 2px; }
QSlider::handle:vertical { background: white; border: 1px solid #a5b8d4; height: 15px; margin: 0px -6px; border-radius: 8px; }
QScrollBar:vertical { background: transparent; width: 7px; }
QScrollBar:horizontal { background: transparent; height: 7px; }
QScrollBar::handle { background: $thumb; min-height: 30px; min-width: 30px; border-radius: 3px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QStatusBar { background: $panel; padding: 3px 12px; }
QStatusBar::item { border: none; }
QCheckBox { spacing: 7px; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid $thumb; background: $field; }
QCheckBox::indicator:checked { background: $blue; border: 3px solid $raised; width: 12px; height: 12px; }
QProgressBar { border: 0px; background: $track; border-radius: 5px; text-align: center; }
QProgressBar::chunk { background: $blue; border-radius: 5px; }
QToolTip { color: $text; background: $raised; padding: 5px; border: 1px solid $inset; }
""")


def apply_theme(app: QApplication, appearance: str = "system", reduce_motion: bool = False,
                *, opaque: bool = False, contrast: bool = False) -> None:
    global _colors, _reduced, _dark
    system_dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    _dark = appearance == "dark" or (appearance == "system" and system_dark)
    _colors = (_DARK if _dark else _LIGHT).copy()
    if opaque or contrast:
        for key in ("card", "panel", "field", "ghost", "tile", "hero"):
            _colors[key] = _colors["raised"]
    if contrast:
        ink = "#ffffff" if _dark else "#000000"
        for key in ("text", "muted", "faint", "edge", "inset", "choice_edge"):
            _colors[key] = ink
        _colors.update(choice_active=ink, choice_ink=_colors["raised"])
    _reduced = reduce_motion
    if app.style().objectName().lower() != "fusion" and not app.styleSheet():
        app.setStyle("Fusion")
    palette = QPalette()
    for role, key in ((QPalette.Window, "bg"), (QPalette.Base, "raised"), (QPalette.Button, "raised"),
                      (QPalette.WindowText, "text"), (QPalette.Text, "text"), (QPalette.ButtonText, "text"),
                      (QPalette.PlaceholderText, "faint"), (QPalette.Highlight, "blue"),
                      (QPalette.ToolTipBase, "raised"), (QPalette.ToolTipText, "text")):
        palette.setColor(role, QColor(color(key)))
    palette.setColor(QPalette.HighlightedText, QColor("white"))
    app.setPalette(palette)
    app.setFont(QFontDatabase.systemFont(QFontDatabase.GeneralFont))
    app.setStyleSheet(_STYLES.substitute(_colors))
