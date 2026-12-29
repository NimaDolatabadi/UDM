"""Tray icon behavior of the main window.

The rule behind every method: the window may only be hidden while a visible
tray icon can bring it back.
"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from udm import paths
from udm.recent_downloads import RecentDownloads
from udm.ui.app_icons import system_owns_app_icon, window_icon
from udm.ui.mac_titlebar import add_titlebar_logo
from udm.ui.notifier import Notifier
from udm.ui.tray_actions import TrayActions
from udm.ui.tray_activity import TrayAnimator
from udm.ui.tray_menu import attach_tray_menu, popup_tray_menu
from udm.ui.tray_transfers import TrayTransfers
from udm.ui.window_presence import bring_to_front, is_in_front


class TrayController:
    """Own the application icon, the tray icon, and hiding to the tray."""

    def setup_icons(self):
        """Apply the application icon and create the tray icon and its menu."""
        icon = window_icon()
        if not system_owns_app_icon():
            self.setWindowIcon(icon)
            QApplication.setWindowIcon(icon)
        # Other platforms draw the window icon in the title bar themselves.
        add_titlebar_logo(self, paths.resource_path("logo.png"))
        # Created even when no tray exists yet: at login the panel can start
        # after UDM, and Qt then adds a visible icon on its own.
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_animator = TrayAnimator(self.tray_icon, self)
        # Retained on the window because the macOS path never hands the menu
        # to the tray icon.
        self.recent_downloads = RecentDownloads(
            self.config_manager.config_path.with_name("recent_downloads.json")
        )
        self.tray_actions = TrayActions(self)
        self.tray_menu = self.tray_actions.menu
        self.tray_show_action = self.tray_actions.toggle
        attach_tray_menu(self.tray_icon, self.tray_menu)
        self.tray_icon.activated.connect(self.on_tray_icon_activated)
        self.notifier = Notifier(self)
        self.tray_icon.messageClicked.connect(self.notifier.tray_message_clicked)
        self.apply_tray_preference()
        self.tray_activity_timer = QTimer(self)
        self.tray_activity_timer.timeout.connect(self.refresh_tray_activity)
        self.tray_activity_timer.start(1000)

    def apply_tray_preference(self):
        """Show or remove the tray icon to match the saved setting."""
        show = self.config_manager.config.get("show_tray_icon", True)
        self.tray_icon.setVisible(show)
        if not show and self.isHidden() and getattr(self, "_hidden_to_tray", False):
            self.show_from_tray()

    def refresh_tray_activity(self):
        """Match the tray icon to the transfers running right now."""
        if (
            self.isHidden()
            and getattr(self, "_hidden_to_tray", False)
            and not self.tray_usable()
        ):
            # The desktop's tray went away and took the way back with it.
            self.show_from_tray()
        transfers = TrayTransfers(self)
        self.tray_actions.refresh(transfers)
        self.tray_animator.show_activity(
            transfers.activity,
            self.config_manager.config.get("animate_tray_icon", True),
        )

    def note_finished_download(self, name, path):
        """Remember a finished download and tell the user about it."""
        self.recent_downloads.add(name, path)
        self.tray_actions.recent.refresh()
        if self.notifies_finished_downloads():
            self.notifier.show("Download complete", name, path)

    def notifies_finished_downloads(self):
        """Return whether the user wants to hear about finished downloads."""
        return self.config_manager.config.get("sound_on_complete", True)

    def tray_usable(self):
        """Return whether the user can reach UDM through the tray right now."""
        return (
            self.tray_icon is not None
            and self.tray_icon.isVisible()
            and QSystemTrayIcon.isSystemTrayAvailable()
        )

    def hide_to_tray(self):
        """Hide the window if the tray can restore it; return whether it hid."""
        if not self.tray_usable():
            return False
        self._hidden_to_tray = True
        self.hide()
        return True

    def show_from_tray(self):
        """Bring the window back in front of other applications."""
        self._hidden_to_tray = False
        bring_to_front(self)

    def closes_to_tray(self):
        """Return whether closing the window should keep UDM running."""
        return (
            self.config_manager.config.get("close_to_tray", True)
            and self.tray_usable()
        )

    def apply_start_minimized(self):
        """Schedule the initial hide after Qt finishes showing the window."""
        if self.config_manager.config.get("start_minimized", False):
            # Delaying the hide lets Qt finish native window initialization.
            QTimer.singleShot(100, self._start_minimized)

    def _start_minimized(self):
        if not self.hide_to_tray():
            self.showMinimized()

    def toggle_window_visibility(self):
        """Hide the window when it is in front; otherwise bring it forward."""
        self._apply_window_toggle(is_in_front(self))

    def _capture_tray_window_state(self):
        # Captured as the menu opens: choosing a menu item can activate the
        # app, which would make a background window look frontmost.
        self._tray_window_in_front = is_in_front(self)
        label = "Hide UDM" if self._tray_window_in_front else "Open UDM"
        if self.tray_show_action.text() != label:
            self.tray_show_action.setText(label)

    def _on_tray_show_triggered(self):
        self._apply_window_toggle(getattr(self, "_tray_window_in_front", False))

    def _apply_window_toggle(self, in_front):
        if in_front:
            self.hide_to_tray()
        else:
            self.show_from_tray()

    def on_tray_icon_activated(self, reason):
        """Show the detached menu on macOS; elsewhere toggle on a primary click."""
        if popup_tray_menu(self.tray_icon, self.tray_menu, reason):
            return
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_window_visibility()
