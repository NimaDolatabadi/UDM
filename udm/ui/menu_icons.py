"""Icons for the tray menu: system symbols and drawn progress rings."""

from functools import lru_cache
import sys

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

# Read by ``mac_menu``, which shows the symbol instead of a Qt icon.
SYMBOL_PROPERTY = "macSymbol"

# Role: (SF Symbol, freedesktop icon name). The desktop draws both in its own
# menu color, so the menu matches the theme on macOS, GNOME, and KDE.
_SYMBOLS = {
    "window": ("macwindow", "view-restore"),
    "folder": ("folder", "folder"),
    "recent": ("clock.arrow.circlepath", "document-open-recent"),
    "file": ("doc", "text-x-generic"),
    "clear": ("xmark", "edit-clear"),
    "add": ("plus", "list-add"),
    "pause": ("pause.fill", "media-playback-pause"),
    "resume": ("play.fill", "media-playback-start"),
    "options": ("gearshape", "preferences-system"),
    "quit": ("power", "application-exit"),
}
# Mid-tones that stay readable on both light and dark menus.
_RING, _TRACK = QColor("#2f81f7"), QColor(128, 128, 128, 110)
_SIZES = (16, 32, 64)
SPIN_STEPS = 8


def set_symbol(action, role, platform=None):
    """Give ``action`` the system's own icon for ``role``."""
    platform = platform or sys.platform
    symbol, name = _SYMBOLS[role]
    if platform == "darwin":
        action.setProperty(SYMBOL_PROPERTY, symbol)
        return
    if platform.startswith("linux"):
        # Symbolic icons are recolored to match the menu text.
        name = f"{name}-symbolic"
    action.setIcon(QIcon.fromTheme(name))


@lru_cache(maxsize=128)
def progress_ring(percent, step=0):
    """Return a ring filled to ``percent``.

    An unknown percentage draws a quarter arc instead, turned by ``step`` of
    ``SPIN_STEPS`` so that successive steps read as a spinner.
    """
    icon = QIcon()
    for size in _SIZES:
        icon.addPixmap(_ring_pixmap(size, percent, step))
    return icon


def _ring_pixmap(size, percent, step):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    width = size * 0.16
    margin = width / 2 + size * 0.06
    box = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    if percent is None:
        start, span = 90 - 360 * step / SPIN_STEPS, 90
    else:
        start, span = 90, 360 * max(0, min(100, percent)) / 100
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(_TRACK, width))
    painter.drawEllipse(box)
    if span:
        painter.setPen(QPen(_RING, width, cap=Qt.PenCapStyle.RoundCap))
        # Qt counts sixteenths of a degree, and clockwise is negative.
        painter.drawArc(box, round(start * 16), round(-span * 16))
    painter.end()
    return pixmap
