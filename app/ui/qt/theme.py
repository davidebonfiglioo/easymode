"""easymode desktop palette, typography, and widget styles."""
from __future__ import annotations
import os
from pathlib import Path
import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QPalette

TOKENS = {
    'bg': '#101622',
    'sidebar': '#141D2C',
    'surface': '#1C2637',
    'surface_hi': '#28364C',
    'surface_raised': '#192436',
    'border': '#344359',
    'border_subtle': '#2C3B50',
    'border_hi': '#59708D',
    'text': '#EFF5FF',
    'text_muted': '#BECDE2',
    'text_faint': '#9BAFCB',
    'primary': '#93B6FF',
    'primary_fill': '#2D57CC',
    'primary_hov': '#345ED2',
    'primary_dim': '#25334A',
    'primary_subtle': '#263A63',
    'on_primary': '#FAFCFF',
    'danger': '#FF9BAF',
    'danger_fill': '#9F3550',
    'danger_hov': '#AC3E5B',
    'danger_subtle': '#472739',
    'success': '#7DE7BD',
    'success_subtle': '#203C37',
    'warning': '#FFD18D',
    'warning_subtle': '#453424',
    'gold': '#F3C77F',
    'elixir': '#F4A8D1',
    'dark_elixir': '#CBB7FA',
    'info': '#92DCEB',
    'neutral': '#4A607E',
    'neutral_hov': '#344967',
    'neutral_dark': '#2A3A51',
    'neutral_dark_hov': '#374D6C',
    'rail': '#121D30',
    'rail_border': '#354761',
    'rail_text': '#DDE8F9',
    'rail_selected': '#253E66',
    'rail_accent': '#93B6FF',
}
SPACING = {
    'xs': 4,
    'sm': 8,
    'md': 12,
    'lg': 16,
    'xl': 24,
}
RADIUS = 10
WINDOW_DEFAULT = (1160, 760)
WINDOW_MIN = (860, 600)

_SANS_CANDIDATES = ('Segoe UI Variable', 'Segoe UI')
_MONO_CANDIDATES = ('Cascadia Mono', 'Consolas')
SANS_FONT = 'Segoe UI'
MONO_FONT = 'Consolas'


def _resolve_fonts():
    global SANS_FONT, MONO_FONT
    try:
        families = set(QFontDatabase.families())
    except Exception:
        return
    if not families and sys.platform == 'win32':
        # Qt's offscreen platform may not enumerate fonts installed by Windows.
        directory = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
        for filename in ('segoeui.ttf', 'segoeuib.ttf', 'consola.ttf'):
            path = directory / filename
            if path.is_file():
                QFontDatabase.addApplicationFont(str(path))
        families = set(QFontDatabase.families())
    for name in _SANS_CANDIDATES:
        if name in families:
            SANS_FONT = name
            break
    for name in _MONO_CANDIDATES:
        if name in families:
            MONO_FONT = name
            break


def build_stylesheet():
    t = TOKENS
    return f"""
QWidget {{
    background-color: {t['bg']};
    color: {t['text']};
    font-family: '{SANS_FONT}';
    font-size: 13px;
}}
QLabel {{
    background-color: transparent;
    padding: 0;
    margin: 0;
}}
QFrame#Card {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {RADIUS}px;
}}
QFrame#Card[variant="status"] {{
    border: 1px solid {t['border']};
}}
QFrame#Card[variant="command"] {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {RADIUS}px;
}}
QFrame#SubCard {{
    background-color: {t['sidebar']};
    border: 1px solid {t['border']};
    border-radius: 8px;
}}
QFrame#MetricTile {{
    background-color: {t['surface_raised']};
    border: 1px solid {t['border_subtle']};
    border-radius: 7px;
}}
QFrame#MetricTile[accent="gold"] {{
    border-left: 3px solid {t['gold']};
}}
QFrame#MetricTile[accent="elixir"] {{
    border-left: 3px solid {t['elixir']};
}}
QFrame#MetricTile[accent="dark"] {{
    border-left: 3px solid {t['dark_elixir']};
}}
QFrame#MetricTile[accent="primary"] {{
    border-left: 3px solid {t['primary']};
}}
QFrame#PlayerCard {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 8px;
}}
QFrame#PlayerCard[active="true"] {{
    border-left: 3px solid {t['primary']};
}}
QLabel#SectionTitle {{
    color: {t['text_muted']};
    font-weight: 700;
    font-size: 11px;
    background-color: transparent;
}}
QLabel#SectionTitle:disabled {{
    color: {t['text_faint']};
}}
QLabel#DurationUnit:disabled {{
    color: {t['text_faint']};
}}
QLabel#PageTitle {{
    font-size: 26px;
    font-weight: bold;
    color: {t['text']};
    background-color: transparent;
}}
QLabel#PageSubtitle {{
    font-size: 12px;
    color: {t['text_muted']};
    background-color: transparent;
}}
QLabel#StatValue {{
    font-family: '{MONO_FONT}';
    font-size: 15px;
    font-weight: 600;
    color: {t['text']};
    background-color: transparent;
}}
QLabel#StatTitle {{
    color: {t['text_faint']};
    font-size: 10px;
    font-weight: 600;
    background-color: transparent;
}}
QLabel#StatusBadge {{
    font-family: '{MONO_FONT}';
    font-size: 11px;
    font-weight: bold;
    padding: 4px 10px;
    border-radius: 6px;
    background-color: {t['surface_hi']};
    color: {t['text_muted']};
    border: 1px solid {t['border_hi']};
}}
QLabel#SessionTimer {{
    font-family: '{MONO_FONT}';
    font-size: 13px;
    font-weight: 600;
    color: {t['text_muted']};
    background-color: transparent;
}}
QLabel#Brand {{
    font-size: 19px;
    font-weight: bold;
    color: {t['on_primary']};
    background-color: transparent;
}}
QLabel#RailProfile {{
    color: {t['rail_text']};
    font-size: 12px;
    padding: 1px 7px;
    background-color: transparent;
}}
QPushButton {{
    border: none;
    border-radius: 7px;
    padding: 4px 11px;
    min-height: 24px;
}}
QPushButton[role="primary"] {{
    background-color: {t['primary_fill']};
    color: {t['on_primary']};
    font-weight: bold;
}}
QPushButton[role="primary"]:hover {{
    background-color: {t['primary_hov']};
}}
QPushButton[role="primary"]:disabled {{
    background-color: {t['primary_dim']};
    color: {t['text_faint']};
}}
QPushButton[role="danger"] {{
    background-color: {t['danger_fill']};
    color: {t['on_primary']};
    font-weight: bold;
}}
QPushButton[role="danger"]:hover {{
    background-color: {t['danger_hov']};
}}
QPushButton[role="danger"]:disabled {{
    background-color: {t['neutral_dark']};
    color: {t['text_faint']};
}}
QPushButton[role="neutral"] {{
    background-color: {t['neutral_dark']};
    color: {t['text']};
}}
QPushButton[role="neutral"]:hover {{
    background-color: {t['neutral_hov']};
}}
QPushButton[role="neutral"]:disabled {{
    background-color: {t['surface_hi']};
    color: {t['text_faint']};
}}
QDialogButtonBox QPushButton, QMessageBox QPushButton {{
    background-color: {t['neutral_dark']};
    border: 1px solid {t['border_hi']};
}}
QDialogButtonBox QPushButton:hover, QMessageBox QPushButton:hover {{
    background-color: {t['neutral_dark_hov']};
}}
QDialogButtonBox QPushButton:default, QMessageBox QPushButton:default {{
    background-color: {t['primary_fill']};
    color: {t['on_primary']};
    border-color: {t['primary']};
}}
QPushButton[role="chip"] {{
    background-color: {t['neutral_dark']};
    color: {t['text_muted']};
    border: 1px solid {t['border']};
    padding: 3px 9px;
    min-height: 22px;
    border-radius: 6px;
    font-size: 12px;
}}
QPushButton[role="chip"]:hover {{
    background-color: {t['neutral_dark_hov']};
    color: {t['text']};
    border-color: {t['border_hi']};
}}
QPushButton[role="chip"]:checked, QPushButton[role="chip"][active="true"] {{
    background-color: {t['primary_subtle']};
    color: {t['primary']};
    border: 1px solid {t['primary']};
    font-weight: bold;
}}
QPushButton[role="chip"]:disabled {{
    background-color: {t['surface_hi']};
    color: {t['text_faint']};
}}
QPushButton[role="segment"] {{
    background-color: {t['sidebar']};
    border: 1px solid {t['border']};
    color: {t['text_muted']};
    padding: 4px 10px;
}}
QPushButton[role="segment"]:hover:!checked {{
    border-color: {t['text_muted']};
    color: {t['text']};
}}
QPushButton[role="segment"]:checked {{
    background-color: {t['primary_subtle']};
    color: {t['primary']};
    border-color: {t['primary']};
    font-weight: bold;
}}
QPushButton[role="segment"][underDevelopment="true"] {{
    color: {t['text_faint']};
    border-color: {t['border']};
}}
QLineEdit, QComboBox, QTextEdit, QPlainTextEdit {{
    background-color: {t['sidebar']};
    color: {t['text']};
    border: 1px solid {t['border_hi']};
    border-radius: 6px;
    padding: 4px 8px;
    selection-background-color: {t['primary_hov']};
    selection-color: {t['on_primary']};
}}
QLineEdit:focus, QSpinBox#DurationSpin:focus, QComboBox:focus {{
    border-color: {t['primary']};
}}
QComboBox QAbstractItemView {{
    background-color: {t['surface_hi']};
    color: {t['text']};
    border: 1px solid {t['border_hi']};
    selection-background-color: {t['neutral']};
}}
QSpinBox {{
    font-family: '{MONO_FONT}';
    font-weight: 600;
}}
QSpinBox QLineEdit {{
    background-color: transparent;
    border: none;
    padding: 0;
}}
QSpinBox#DurationSpin {{
    font-family: '{MONO_FONT}';
    font-size: 13px;
    font-weight: 600;
    color: {t['text']};
    background-color: {t['sidebar']};
    border: 1px solid {t['border_hi']};
    border-radius: 6px;
    min-height: 28px;
    max-height: 28px;
    padding: 2px 6px;
}}
QSpinBox#DurationSpin QLineEdit {{
    background-color: transparent;
    color: {t['text']};
    border: none;
    padding: 0px;
    margin: 0px;
}}
QSpinBox#DurationSpin::up-button, QSpinBox#DurationSpin::down-button {{
    width: 0px;
    height: 0px;
    border: none;
}}
QSpinBox:disabled, QSpinBox#DurationSpin:disabled {{
    color: {t['text_faint']};
    background-color: {t['surface']};
    border-color: {t['border']};
}}
QPushButton[role="stepper"] {{
    background-color: {t['neutral_dark']};
    padding: 0;
    min-height: 13px;
    max-height: 13px;
    min-width: 22px;
    max-width: 22px;
    border-radius: 4px;
}}
QPushButton[role="stepper"]:hover {{
    background-color: {t['neutral_dark_hov']};
}}
QPushButton[role="stepper"]:pressed {{
    background-color: {t['neutral']};
}}
QPushButton[role="stepper"]:disabled {{
    background-color: {t['surface_hi']};
}}
QPushButton[role="help"] {{
    background-color: transparent;
    color: {t['text_muted']};
    padding: 0;
    min-height: 18px;
    min-width: 18px;
    max-height: 18px;
    max-width: 18px;
    border-radius: 9px;
    border: 1px solid {t['border_hi']};
    font-size: 11px;
    font-weight: bold;
}}
QPushButton[role="help"]:hover {{
    color: {t['text']};
    border-color: {t['text']};
}}
QPushButton[role="icon"] {{
    background-color: {t['neutral_dark']};
    color: {t['text']};
    padding: 0;
    min-height: 30px;
    min-width: 30px;
    max-height: 30px;
    max-width: 30px;
    border-radius: 6px;
}}
QPushButton[role="icon"]:hover {{
    background-color: {t['neutral_dark_hov']};
}}
QPushButton[role="icon"]:checked {{
    background-color: {t['neutral']};
}}
QFrame#NavigationRail {{
    background-color: {t['rail']};
    border-right: 1px solid {t['rail_border']};
}}
QFrame#RailDivider {{
    background-color: {t['rail_border']};
    border: 0;
}}
QPushButton[role="navigation"] {{
    color: {t['rail_text']};
    background-color: transparent;
    border: 1px solid transparent;
    padding: 5px 11px;
    text-align: left;
    font-weight: 600;
}}
QPushButton[role="navigation"]:hover {{
    background-color: {t['rail_selected']};
    color: {t['on_primary']};
}}
QPushButton[role="navigation"]:checked {{
    color: {t['on_primary']};
    background-color: {t['rail_selected']};
    border-left: 3px solid {t['rail_accent']};
    padding-left: 9px;
}}
QPushButton[role="navigation"]:focus {{
    border-color: {t['rail_accent']};
}}
QStatusBar {{
    background-color: {t['sidebar']};
    border-top: 1px solid {t['border']};
    font-family: '{MONO_FONT}';
    font-size: 11px;
}}
QStatusBar::item {{
    border: none;
}}
QScrollArea {{
    border: none;
    background-color: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
}}
QScrollBar::handle:vertical {{
    background: {t['border_hi']};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0;
}}
QCheckBox#ToggleSwitch {{
    spacing: 8px;
    background-color: transparent;
}}
QCheckBox#ToggleSwitch::indicator {{
    width: 0;
    height: 0;
    border: none;
}}
QTabWidget::pane {{
    border: none;
    background: transparent;
}}
QTabBar::tab {{
    background: {t['sidebar']};
    color: {t['text_muted']};
    border: 1px solid {t['border']};
    border-radius: 6px;
    padding: 6px 14px;
    margin-right: 6px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background: {t['primary_subtle']};
    color: {t['primary']};
    border-color: {t['primary']};
}}
QTabBar::tab:hover:!selected {{
    color: {t['text']};
    border-color: {t['border_hi']};
}}
"""


def apply_theme(app):
    app.setStyle('Fusion')
    style_hints = app.styleHints()
    if hasattr(style_hints, 'setColorScheme'):
        style_hints.setColorScheme(Qt.ColorScheme.Dark)
    _resolve_fonts()
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(TOKENS['bg']))
    pal.setColor(QPalette.Base, QColor(TOKENS['sidebar']))
    pal.setColor(QPalette.AlternateBase, QColor(TOKENS['surface']))
    pal.setColor(QPalette.Text, QColor(TOKENS['text']))
    pal.setColor(QPalette.WindowText, QColor(TOKENS['text']))
    pal.setColor(QPalette.Button, QColor(TOKENS['surface']))
    pal.setColor(QPalette.ButtonText, QColor(TOKENS['text']))
    pal.setColor(QPalette.PlaceholderText, QColor(TOKENS['text_faint']))
    pal.setColor(QPalette.Light, QColor(TOKENS['border_hi']))
    pal.setColor(QPalette.Midlight, QColor(TOKENS['surface_hi']))
    pal.setColor(QPalette.Mid, QColor(TOKENS['border']))
    pal.setColor(QPalette.Dark, QColor(TOKENS['bg']))
    pal.setColor(QPalette.Shadow, QColor(TOKENS['bg']))
    pal.setColor(QPalette.ToolTipBase, QColor(TOKENS['surface_hi']))
    pal.setColor(QPalette.ToolTipText, QColor(TOKENS['text']))
    pal.setColor(QPalette.Highlight, QColor(TOKENS['primary_fill']))
    pal.setColor(QPalette.HighlightedText, QColor(TOKENS['on_primary']))
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        pal.setColor(QPalette.Disabled, role, QColor(TOKENS['text_faint']))
    app.setPalette(pal)
    app.setStyleSheet(build_stylesheet())


STYLESHEET = build_stylesheet()
