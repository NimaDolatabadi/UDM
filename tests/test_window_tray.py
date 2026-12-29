"""Tests for tray visibility, icons, and never stranding a hidden window."""

from unittest.mock import patch

from PyQt6.QtGui import QCloseEvent

from tests.qt_support import MainWindowTestCase, QtTestCase
from udm.config import ConfigManager
from udm.ui import app_icons
from udm.ui.options_dialog import OptionsDialog
from udm.ui.tray_artwork import TrayActivity

AVAILABLE = "udm.ui.window_tray.QSystemTrayIcon.isSystemTrayAvailable"


class AppIconTests(QtTestCase):
    def test_bundled_mac_app_leaves_the_dock_icon_to_the_system(self):
        self.assertTrue(app_icons.system_owns_app_icon("darwin", frozen=True))
        self.assertFalse(app_icons.system_owns_app_icon("darwin", frozen=False))
        self.assertFalse(app_icons.system_owns_app_icon("linux", frozen=True))
        for platform in ("darwin", "linux", "windows"):
            self.assertFalse(app_icons.window_icon(platform).isNull())

    def test_mac_tray_icon_is_a_template_and_others_are_not(self):
        icon = app_icons.tray_icon(TrayActivity.IDLE, 0, "darwin")
        self.assertTrue(icon.isMask())
        self.assertFalse(icon.pixmap(18, 18).isNull())
        for platform in ("linux", "windows"):
            icon = app_icons.tray_icon(TrayActivity.IDLE, 0, platform)
            self.assertFalse(icon.isMask())
            self.assertFalse(icon.isNull())


class TrayControllerTests(MainWindowTestCase):
    def configure(self, **settings):
        self.manager.config.update(settings)
        self.window.apply_tray_preference()

    def close_event(self):
        event = QCloseEvent()
        with patch.object(self.window, "shutdown_workers") as shutdown:
            self.window.closeEvent(event)
        return event, shutdown

    def test_close_hides_only_while_the_tray_can_restore_the_window(self):
        self.window.show()
        self.configure(show_tray_icon=True, close_to_tray=True)
        with patch(AVAILABLE, return_value=True):
            event, shutdown = self.close_event()
            self.assertFalse(event.isAccepted())
            shutdown.assert_not_called()
            self.assertTrue(self.window.isHidden())

    def test_close_quits_without_a_reachable_tray(self):
        for shown, available in ((False, True), (True, False)):
            with self.subTest(shown=shown, available=available):
                self.configure(show_tray_icon=shown, close_to_tray=True)
                with patch(AVAILABLE, return_value=available):
                    event, shutdown = self.close_event()
                self.assertTrue(event.isAccepted())
                shutdown.assert_called_once()

    def test_turning_the_icon_off_restores_a_hidden_window(self):
        self.window.show()
        self.configure(show_tray_icon=True)
        with patch(AVAILABLE, return_value=True):
            self.assertTrue(self.window.hide_to_tray())
        self.configure(show_tray_icon=False)
        self.assertTrue(self.window.isVisible())
        self.assertFalse(self.window.tray_icon.isVisible())

    def test_losing_the_tray_restores_a_hidden_window(self):
        self.window.show()
        with patch(AVAILABLE, return_value=True):
            self.assertTrue(self.window.hide_to_tray())
            self.window.refresh_tray_activity()
            self.assertTrue(self.window.isHidden())
        with patch(AVAILABLE, return_value=False):
            self.window.refresh_tray_activity()
        self.assertFalse(self.window.isHidden())

    def test_start_minimized_falls_back_to_a_minimized_window(self):
        self.window.show()
        self.configure(show_tray_icon=False)
        self.window._start_minimized()
        self.assertTrue(self.window.isMinimized())
        self.assertFalse(self.window.isHidden())


class TraySettingTests(QtTestCase):
    def test_older_settings_keep_their_tray_choice(self):
        merge = ConfigManager._merge_defaults
        self.assertFalse(merge(None, {"close_to_tray": False})["show_tray_icon"])
        self.assertTrue(merge(None, {})["show_tray_icon"])
        both = {"close_to_tray": False, "show_tray_icon": True}
        self.assertTrue(merge(None, both)["show_tray_icon"])

    def test_options_save_the_choice_and_gate_closing_to_the_tray(self):
        dialog = OptionsDialog({"show_tray_icon": True, "close_to_tray": True})
        self.assertTrue(dialog.close_to_tray.isEnabled())
        dialog.show_tray_icon.setChecked(False)
        self.assertFalse(dialog.close_to_tray.isEnabled())
        self.assertFalse(dialog.get_updated_config()["show_tray_icon"])
