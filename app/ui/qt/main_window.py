"""easymode desktop shell and page navigation."""
from __future__ import annotations

import platform
import sys

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.ui.qt.bot_controller import BotController
from app.ui.qt.branding import logo_pixmap
from app.ui.qt.dialogs import show_error
from app.ui.qt.pages.logs import LogsPage
from app.ui.qt.pages.players import PlayersPage
from app.ui.qt.pages.run import RunPage
from app.ui.qt.pages.settings import SettingsPage
from app.ui.qt.taskbar_thumb_qt import QtTaskbarThumb
from app.ui.qt.theme import TOKENS, WINDOW_DEFAULT, WINDOW_MIN
from app.utils.common import APP_NAME

PAGE_KEYS = ['run', 'settings', 'players', 'logs']
PAGE_LABELS = ['Session', 'Settings', 'Accounts', 'Activity']


def format_window_title(profile: str = '', version: str = __version__) -> str:
    base = f'{APP_NAME} v{version}' if version else APP_NAME
    return f'{base} — {profile}' if profile else base


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        from app.utils.common import get_profile_name

        profile = get_profile_name()
        self.setWindowTitle(format_window_title(profile, __version__))
        self.resize(*WINDOW_DEFAULT)
        self.setMinimumSize(*WINDOW_MIN)

        self._settings = QSettings(APP_NAME, f'UI-{profile}' if profile else 'UI')
        self._migrate_legacy_ui_settings()
        self._controller = BotController(bot_version=__version__)
        self._taskbar = None
        self._taskbar_setup_attempts = 0
        self._taskbar_setup_done = False

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_navigation_rail(profile))

        self._stack = QStackedWidget()
        self._run_page = RunPage(self._controller, self.navigate_to)
        self._settings_page = SettingsPage()
        self._players_page = PlayersPage()
        self._logs_page = LogsPage()

        for page in (self._run_page, self._settings_page, self._players_page, self._logs_page):
            self._stack.addWidget(page)
        root.addWidget(self._stack, stretch=1)

        self._build_status_bar()
        self._wire_signals()
        self._navigation.idClicked.connect(self._stack.setCurrentIndex)
        self._restore_geometry()

    def _build_navigation_rail(self, profile: str):
        rail = QFrame()
        rail.setObjectName('NavigationRail')
        rail.setFixedWidth(154)
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(11, 18, 11, 14)
        layout.setSpacing(5)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(2, 0, 0, 0)
        brand_row.setSpacing(6)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(logo_pixmap(29))
        brand_row.addWidget(logo)

        brand = QLabel(APP_NAME)
        brand.setObjectName('Brand')
        brand_row.addWidget(brand, stretch=1)
        layout.addLayout(brand_row)
        layout.addSpacing(13)
        divider = QFrame()
        divider.setObjectName('RailDivider')
        divider.setFixedHeight(1)
        layout.addWidget(divider)
        layout.addSpacing(8)

        self._navigation = QButtonGroup(self)
        for index, label in enumerate(PAGE_LABELS):
            button = QPushButton(label)
            button.setProperty('role', 'navigation')
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._navigation.addButton(button, index)
            layout.addWidget(button)
        self._navigation.button(0).setChecked(True)
        layout.addStretch()

        if profile:
            prof_lbl = QLabel(profile)
            prof_lbl.setObjectName('RailProfile')
            prof_lbl.setTextFormat(Qt.TextFormat.PlainText)
            prof_lbl.setToolTip(f'Current profile: {profile}')
            prof_lbl.setWordWrap(True)
            prof_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            layout.addWidget(prof_lbl)
        return rail

    def _migrate_legacy_ui_settings(self):
        """Keep saved geometry and choices from previous desktop releases."""
        run_settings = QSettings(APP_NAME, 'UI')
        for target, keys in (
            (self._settings, ('geometry', 'windowState')),
            (run_settings, (
                'run/attackStrategy', 'run/endAtHalf', 'run/autoUpgrade', 'run/upgradeWalls',
                'run/autoDonate', 'run/autoRequest', 'run/untilMaxed', 'run/minutes',
            )),
        ):
            for org_name in ('Raidstead', 'BasePilot', 'ClashAutoLoot'):
                legacy = QSettings(org_name, target.applicationName())
                for key in keys:
                    if not target.contains(key) and legacy.contains(key):
                        target.setValue(key, legacy.value(key))

    def _build_status_bar(self):
        bar = QStatusBar()
        self.setStatusBar(bar)
        self._status_label = QLabel('Ready')
        self._status_label.setTextFormat(Qt.TextFormat.PlainText)
        self._status_label.setStyleSheet(f"color: {TOKENS['text_muted']}; padding-left: 6px;")
        bar.addWidget(self._status_label, stretch=1)
        version_lbl = QLabel(f'v{__version__}')
        version_lbl.setStyleSheet(f"color: {TOKENS['text_faint']}; padding-right: 6px;")
        bar.addPermanentWidget(version_lbl)

    def _wire_signals(self):
        self._controller.statusChanged.connect(self._on_status)
        self._controller.botStarted.connect(self._on_bot_started_status)
        self._controller.botFinished.connect(self._on_bot_finished)
        self._controller.runningChanged.connect(self._on_running_changed)

    def navigate_to(self, page_key: str):
        if page_key in PAGE_KEYS:
            index = PAGE_KEYS.index(page_key)
            self._navigation.button(index).setChecked(True)
            self._stack.setCurrentIndex(index)

    def autostart_run(
        self,
        minutes,
        upgrade_walls,
        auto_upgrade='off',
        auto_donate=False,
        auto_request=False,
    ):
        """CLI ``--autostart``: configure the Run page and press Start."""
        self._run_page.apply_autostart(
            minutes, upgrade_walls, auto_upgrade, auto_donate, auto_request
        )

    def _restore_geometry(self):
        geo = self._settings.value('geometry')
        if geo is not None:
            self.restoreGeometry(geo)
        state = self._settings.value('windowState')
        if state is not None:
            self.restoreState(state)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._taskbar_setup_done:
            QTimer.singleShot(500, self._setup_taskbar_thumb)

    def closeEvent(self, event):
        if self._controller.is_running():
            self._controller.stop()
        if self._taskbar is not None:
            self._taskbar.teardown()
        self._settings.setValue('geometry', self.saveGeometry())
        self._settings.setValue('windowState', self.saveState())
        event.accept()

    def _setup_taskbar_thumb(self):
        if self._taskbar_setup_done or platform.system() != 'Windows':
            return
        try:
            self._taskbar = QtTaskbarThumb(self._controller, self._run_page, parent=self)
            if self._taskbar.setup(self):
                self._taskbar.set_running(self._controller.is_running())
                self._taskbar_setup_done = True
            else:
                self._taskbar = None
        except Exception:
            self._taskbar = None

    def _on_status(self, msg: str, warning: bool):
        color = TOKENS['danger'] if warning else TOKENS['text_muted']
        self._status_label.setText(msg)
        self._status_label.setStyleSheet(f"color: {color}; padding-left: 6px;")

    def _on_bot_started_status(self):
        if self._run_page.is_star_bonus_enabled():
            self._status_label.setText('Star Bonus...')
        else:
            self._status_label.setText('Running...')
        self._status_label.setStyleSheet(f"color: {TOKENS['primary']}; padding-left: 6px;")

    def _on_bot_finished(self, error_msg: str):
        self._controller.on_bot_finished()
        if self._taskbar is not None:
            self._taskbar.set_running(False)
        if error_msg:
            preview = error_msg[:50] + '...' if len(error_msg) > 50 else error_msg
            self._status_label.setText(f'Error: {preview}')
            self._status_label.setStyleSheet(f"color: {TOKENS['danger']}; padding-left: 6px;")
            show_error(self, 'Error', str(error_msg))
        else:
            self._status_label.setText('Stopped')
            self._status_label.setStyleSheet(f"color: {TOKENS['text_muted']}; padding-left: 6px;")
            if sys.platform == 'win32':
                try:
                    import winsound

                    winsound.MessageBeep(winsound.MB_OK)
                except Exception:
                    return

    def _on_running_changed(self, running: bool):
        if self._taskbar is not None:
            self._taskbar.set_running(running)
