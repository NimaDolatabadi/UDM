"""Tests for platform-specific tray menu attachment and popup."""

import os
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtWidgets import QSystemTrayIcon

from udm.ui.tray_menu import (
    attach_tray_menu,
    menu_position,
    popup_tray_menu,
    uses_native_menu,
)

Reason = QSystemTrayIcon.ActivationReason


class TrayMenuTests(unittest.TestCase):
    def test_macos_never_attaches_the_native_menu(self):
        tray, menu = MagicMock(), MagicMock()
        attach_tray_menu(tray, menu, platform="darwin")
        tray.setContextMenu.assert_not_called()
        self.assertFalse(uses_native_menu("darwin"))

    def test_other_platforms_attach_the_native_menu(self):
        for platform in ("linux", "win32"):
            tray, menu = MagicMock(), MagicMock()
            attach_tray_menu(tray, menu, platform=platform)
            tray.setContextMenu.assert_called_once_with(menu)

    def test_macos_clicks_pop_up_the_menu(self):
        for reason in (Reason.Trigger, Reason.Context):
            tray, menu = MagicMock(), MagicMock()
            tray.geometry.return_value = QRect(100, 0, 24, 24)
            with (
                patch("udm.ui.tray_menu.QTimer.singleShot", lambda _ms, run: run()),
                patch("udm.ui.tray_menu.NativeMenu") as native,
                patch("udm.ui.tray_menu.QCursor.pos", return_value=QPoint(110, 10)),
            ):
                self.assertTrue(popup_tray_menu(tray, menu, reason, platform="darwin"))
            native.assert_called_once_with(menu)
            native.return_value.show.assert_called_once_with(100, 29)

    def test_menu_opens_on_the_display_that_was_clicked(self):
        icon = QRect(-600, 150, 38, 33)
        screen = MagicMock()
        screen.geometry.return_value = QRect(0, 0, 1920, 1080)
        screen.availableGeometry.return_value = QRect(0, 30, 1920, 1050)
        # Another display's copy of the icon.
        self.assertEqual(menu_position(icon, QPoint(700, 12), screen), (681, 35))
        # The reported copy, and activation without a click on any copy.
        self.assertEqual(menu_position(icon, QPoint(-590, 160), screen), (-600, 188))
        self.assertEqual(menu_position(icon, QPoint(700, 600), screen), (-600, 188))
        # An automatically hidden menu bar.
        screen.availableGeometry.return_value = QRect(0, 0, 1920, 1080)
        self.assertEqual(menu_position(icon, QPoint(700, 12), screen), (681, 38))

    def test_macos_double_click_does_not_pop_up_the_menu(self):
        with patch("udm.ui.tray_menu.NativeMenu") as native:
            self.assertFalse(
                popup_tray_menu(
                    MagicMock(), MagicMock(), Reason.DoubleClick, platform="darwin"
                )
            )
        native.assert_not_called()

    def test_native_platforms_leave_clicks_to_the_caller(self):
        self.assertFalse(
            popup_tray_menu(MagicMock(), MagicMock(), Reason.Trigger, platform="linux")
        )


if __name__ == "__main__":
    unittest.main()
