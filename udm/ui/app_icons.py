"""Application and tray icons that follow each platform's appearance.

The system, not UDM, picks the colors where it can: macOS styles the bundle's
own icon and tints template images, and Linux desktops recolor symbolic theme
icons. The solid blue logo is the fallback because it reads on light and dark.
"""

from functools import lru_cache

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

from udm import paths
from udm.ui.tray_artwork import frame_svg, icon_name

APP_ICON_NAME = "udm"
LOGO_COLOR = "#2f81f7"
_MASK_COLOR = "#000000"
# Logical tray sizes. macOS menu bar icons are 18 points high; Linux and
# Windows panels pick the closest size.
_MENU_BAR_SIZES = (18,)
_PANEL_SIZES = (16, 22, 24, 32, 48)
_SCALES = (1, 2, 3)


def system_owns_app_icon(platform=None, frozen=None):
    """Return whether UDM must not set an application-wide icon.

    Doing so on macOS replaces the Dock icon with a fixed image, which would
    defeat the bundle's dark, clear, and tinted styles.
    """
    platform = platform or paths.platform_key()
    frozen = paths.is_frozen() if frozen is None else frozen
    return platform == paths.DARWIN and frozen


def window_icon(platform=None):
    """Return the icon for the window's title bar and the task switcher."""
    platform = platform or paths.platform_key()
    logo = QIcon(str(paths.resource_path("logo.png")))
    if platform == paths.LINUX:
        return QIcon.fromTheme(APP_ICON_NAME, logo)
    return logo


@lru_cache(maxsize=None)
def tray_icon(activity, frame, platform=None):
    """Return one tray frame in the form the platform can recolor."""
    platform = platform or paths.platform_key()
    if platform == paths.DARWIN:
        icon = _render(frame_svg(activity, frame, _MASK_COLOR), _MENU_BAR_SIZES, _SCALES)
        icon.setIsMask(True)
        return icon
    drawn = _render(frame_svg(activity, frame, LOGO_COLOR), _PANEL_SIZES, (1,))
    if platform == paths.LINUX:
        # The desktop's color scheme does not reveal the panel's color (Ubuntu
        # keeps a dark panel in light mode), so nothing is guessed here.
        return QIcon.fromTheme(icon_name(activity, frame), drawn)
    return drawn


def _render(svg, sizes, scales):
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    icon = QIcon()
    for size in sizes:
        for scale in scales:
            pixels = size * scale
            pixmap = QPixmap(pixels, pixels)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(painter, QRectF(0, 0, pixels, pixels))
            painter.end()
            pixmap.setDevicePixelRatio(scale)
            icon.addPixmap(pixmap)
    return icon
