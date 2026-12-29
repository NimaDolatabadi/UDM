"""Linux notifications through the freedesktop D-Bus service.

GNOME, KDE Plasma, and the other desktops all provide this interface:
https://specifications.freedesktop.org/notification-spec/latest/
"""

from html import escape

from PyQt6.QtCore import QMetaType, QObject, pyqtSlot
from PyQt6.QtDBus import (
    QDBusArgument,
    QDBusConnection,
    QDBusMessage,
    QDBusPendingCallWatcher,
    QDBusPendingReply,
)

_SERVICE = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"
# Desktop entry and icon name installed by the Linux packages.
_APP_ID = "udm"
_SERVER_TIMEOUT = -1


def _typed(value, kind):
    """Wrap ``value`` so D-Bus receives the exact type the interface declares."""
    argument = QDBusArgument()
    argument.add(value, kind.value)
    return argument


class LinuxNotifications(QObject):
    """Send notifications and report clicks on them.

    ``on_failure`` receives the title, body, and target of a notification that
    no service accepted.
    """

    def __init__(self, on_click, on_failure, parent=None, bus=None):
        super().__init__(parent)
        self.on_click = on_click
        self.on_failure = on_failure
        self.bus = bus or QDBusConnection.sessionBus()
        self.targets = {}
        for name, slot in (
            ("ActionInvoked", self._invoked),
            ("NotificationClosed", self._closed),
        ):
            self.bus.connect(_SERVICE, _PATH, _SERVICE, name, slot)

    def prepare(self):
        """Do nothing: Linux desktops need no permission."""

    def show(self, title, body, target):
        """Send one notification without waiting for the desktop."""
        message = QDBusMessage.createMethodCall(_SERVICE, _PATH, _SERVICE, "Notify")
        # The "default" action is a click on the notification itself.
        actions = ["default", "Show in Folder" if target else "Open UDM"]
        if target:
            actions += ["show", "Show in Folder"]
        message.setArguments(
            [
                "UDM",
                _typed(0, QMetaType.Type.UInt),
                _APP_ID,
                title,
                # The body is markup, so file names must be escaped.
                escape(body, quote=False),
                _typed(actions, QMetaType.Type.QStringList),
                {"desktop-entry": _APP_ID, "category": "transfer.complete"},
                _SERVER_TIMEOUT,
            ]
        )
        watcher = QDBusPendingCallWatcher(self.bus.asyncCall(message), self)
        watcher.finished.connect(
            lambda call: self._sent(call, title, body, target)
        )

    def _sent(self, call, title, body, target):
        reply = QDBusPendingReply(call)
        if reply.isError():
            self.on_failure(title, body, target)
        else:
            self.targets[reply.reply().arguments()[0]] = target
        call.deleteLater()

    @pyqtSlot(QDBusMessage)
    def _invoked(self, message):
        # The service announces every application's clicks; ours have known IDs.
        identifier = message.arguments()[0]
        if identifier in self.targets:
            self.on_click(self.targets[identifier])

    @pyqtSlot(QDBusMessage)
    def _closed(self, message):
        self.targets.pop(message.arguments()[0], None)
