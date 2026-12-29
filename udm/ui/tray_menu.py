"""Tray icon menu wiring that avoids the native macOS status item menu.

On macOS 27, Qt's Cocoa plugin crashes when a menu attached through
``QSystemTrayIcon.setContextMenu`` opens: its menu-tracking observer reads
``clickCount`` from a current event that is no longer a mouse event, and
AppKit aborts the process. On macOS the menu is therefore never attached
natively; the ``activated`` signal opens a native copy of it below the icon.
"""

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QCursor, QGuiApplication
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from udm.ui.mac_menu import NativeMenu

_POPUP_REASONS = (
    QSystemTrayIcon.ActivationReason.Trigger,
    QSystemTrayIcon.ActivationReason.Context,
)

# Points between the menu bar icon and the menu, as system menus leave.
_MENU_GAP = 5


def uses_native_menu(platform=None):
    """Return whether the tray menu can be attached natively on ``platform``."""
    return (platform or sys.platform) != "darwin"


def attach_tray_menu(tray_icon: QSystemTrayIcon, menu: QMenu, platform=None):
    """Attach ``menu`` natively where that is safe; otherwise leave it detached."""
    if uses_native_menu(platform):
        tray_icon.setContextMenu(menu)


def popup_tray_menu(tray_icon, menu: QMenu, reason, platform=None) -> bool:
    """Show the detached ``menu`` of ``tray_icon`` for a click ``reason``.

    Returns True when the menu was shown, meaning the activation is handled
    and must not also toggle the window.
    """
    if uses_native_menu(platform) or reason not in _POPUP_REASONS:
        return False
    # Read now: the pointer can move before the menu opens.
    left, top = menu_position(tray_icon.geometry(), QCursor.pos())
    # Opening blocks until the menu closes, so let the click finish first.
    QTimer.singleShot(0, lambda: NativeMenu(menu).show(left, top))
    return True


def menu_position(icon, pointer, screen=None):
    """Return the menu's left and top edge for a click at ``pointer``.

    Every display has its own copy of the icon, but Qt reports only one of them
    in ``icon``. A click on another copy is recognized by the pointer being in
    that display's menu bar, and the menu then opens as if the icon were
    centered on the click.
    """
    screen = screen or QGuiApplication.screenAt(pointer)
    if screen is not None and not icon.contains(pointer):
        full, usable = screen.geometry(), screen.availableGeometry()
        # An automatically hidden menu bar reserves no space.
        hidden_bar = usable.top() == full.top()
        bar_bottom = full.top() + icon.height() if hidden_bar else usable.top()
        if pointer.y() < bar_bottom:
            return pointer.x() - icon.width() // 2, bar_bottom + _MENU_GAP
    if icon.isValid():
        return icon.left(), icon.bottom() + 1 + _MENU_GAP
    return pointer.x(), pointer.y()
