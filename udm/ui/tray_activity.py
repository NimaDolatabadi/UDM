"""Decide what the tray icon shows, and animate it while data moves."""

from PyQt6.QtCore import QObject, QTimer

from udm.torrent.status import COMPLETED, PAUSED
from udm.ui.app_icons import tray_icon
from udm.ui.tray_artwork import TrayActivity, frame_count, rest_frame

_FRAME_INTERVAL_MS = 180
_LABELS = {
    TrayActivity.IDLE: "UDM",
    TrayActivity.DOWNLOADING: "UDM: Downloading",
    TrayActivity.UPLOADING: "UDM: Uploading",
    TrayActivity.PAUSED: "UDM: Paused",
}


def resolve_activity(download_statuses, torrents):
    """Return the activity for download row statuses and torrent snapshots.

    ``download_statuses`` holds pairs of (transfer is running, status text).
    Running downloads win. Among torrents the larger rate decides, since a
    torrent usually uploads a little while it downloads.
    """
    if any(running for running, _status in download_statuses):
        return TrayActivity.DOWNLOADING
    down = sum(torrent.download_rate for torrent in torrents)
    up = sum(torrent.upload_rate for torrent in torrents)
    if up > down:
        return TrayActivity.UPLOADING
    unfinished = [
        torrent.status
        for torrent in torrents
        if torrent.status != COMPLETED and not torrent.status.startswith("Failed")
    ]
    if any(status != PAUSED for status in unfinished):
        return TrayActivity.DOWNLOADING
    if unfinished or any(status == PAUSED for _running, status in download_statuses):
        return TrayActivity.PAUSED
    return TrayActivity.IDLE


class TrayAnimator(QObject):
    """Show an activity on a tray icon, stepping frames only when needed."""

    def __init__(self, icon, parent=None):
        super().__init__(parent)
        self.icon = icon
        self.activity = None
        self.frame = 0
        self.animated = True
        self.timer = QTimer(self)
        self.timer.setInterval(_FRAME_INTERVAL_MS)
        self.timer.timeout.connect(self._advance)
        self.show_activity(TrayActivity.IDLE)

    def show_activity(self, activity, animated=True):
        """Switch to ``activity``; repeated calls do not restart its motion."""
        if (activity, animated) != (self.activity, self.animated):
            self.activity, self.animated = activity, animated
            moves = animated and frame_count(activity) > 1
            self._draw(0 if moves else rest_frame(activity))
            self.icon.setToolTip(_LABELS[activity])
        # A hidden icon needs no wakeups.
        if self.animated and frame_count(activity) > 1 and self.icon.isVisible():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()

    def _advance(self):
        following = (self.frame + 1) % frame_count(self.activity)
        self._draw(following)

    def _draw(self, frame):
        self.frame = frame
        self.icon.setIcon(tray_icon(self.activity, frame))
