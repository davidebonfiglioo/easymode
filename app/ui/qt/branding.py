"""easymode mark and window icon."""
from __future__ import annotations

from PySide6.QtGui import QIcon, QPixmap

from app.utils.common import get_resource_path

_ICON: QIcon | None = None
LOGO_PNG = 'assets/easymode_logo.png'
LOGO_ICO = 'assets/easymode_logo.ico'


def app_icon() -> QIcon:
    """Return the cached application icon (ICO preferred on Windows)."""
    global _ICON
    if _ICON is None:
        for rel in (LOGO_ICO, LOGO_PNG):
            path = get_resource_path(rel)
            if path.is_file():
                _ICON = QIcon(str(path))
                return _ICON
        _ICON = QIcon()
    return _ICON


def logo_pixmap(size: int = 48) -> QPixmap:
    """Square logo pixmap for the navigation rail."""
    icon = app_icon()
    if icon.isNull():
        return QPixmap()
    return icon.pixmap(size, size)


def apply_app_icon(widget) -> None:
    """Set the app logo on any QWidget with a title bar (QApplication, QMainWindow, QDialog)."""
    icon = app_icon()
    if not icon.isNull():
        widget.setWindowIcon(icon)
