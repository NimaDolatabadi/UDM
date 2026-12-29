"""Desktop notifications through each system's own service."""

from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QSystemTrayIcon

from udm import paths
from udm.ui.mac_notifications import MacNotifications
from udm.ui.tray_recent import show_file

_TRAY_MESSAGE_MS = 5000


class Notifier(QObject):
    """Show notifications whose click reveals a file or opens UDM.

    The tray icon is only the fallback, so notifications keep working while it
    is turned off. It serves Windows, macOS source runs, which have no app
    identity to notify as, and Linux desktops without a notification service.
    """

    # Delivered on the Qt thread even when a system thread emits it.
    clicked = pyqtSignal(str)

    def __init__(self, window, service=None):
        super().__init__(window)
        self.window = window
        self.service = service or self._system_service()
        self._tray_target = ""
        self.clicked.connect(self._open)

    def _system_service(self):
        platform = paths.platform_key()
        if platform == paths.DARWIN and paths.app_bundle() is not None:
            return MacNotifications(self.clicked.emit)
        if platform == paths.LINUX:
            # Imported here because Qt has no D-Bus module on every platform.
            from udm.ui.linux_notifications import LinuxNotifications

            return LinuxNotifications(self.clicked.emit, self._show_in_tray, self)
        return None

    def prepare(self):
        """Ask for permission where needed, while the user is at the computer."""
        if self.service is not None:
            self.service.prepare()

    def show(self, title, body, target=""):
        """Notify the user; ``target`` is the file a click should reveal."""
        send = self.service.show if self.service is not None else self._show_in_tray
        send(title, body, str(target))

    def _show_in_tray(self, title, body, target):
        tray = self.window.tray_icon
        if tray is None or not tray.isVisible():
            return
        # Tray messages carry no data, so a click means the latest one.
        self._tray_target = target
        tray.showMessage(
            title, body, QSystemTrayIcon.MessageIcon.Information, _TRAY_MESSAGE_MS
        )

    def tray_message_clicked(self):
        """Handle a click on the fallback message."""
        self._open(self._tray_target)

    def _open(self, target):
        if target and Path(target).exists():
            show_file(Path(target))
        else:
            self.window.show_from_tray()
