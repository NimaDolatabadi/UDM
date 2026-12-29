"""Summarize the current queues for the tray icon and menu."""

from dataclasses import dataclass

from udm.ui.download_roles import PROGRESS_ROLE
from udm.ui.tray_activity import resolve_activity
from udm.ui.tray_artwork import TrayActivity
from udm.ui.window_queue_actions import torrent_paused, torrent_running
from udm.workers.formatting import format_rate


def menu_name(name):
    """Keep both ends of a long name and escape Qt mnemonic markers."""
    name = " ".join(name.split())
    if len(name) > 40:
        name = f"{name[:21]}...{name[-16:]}"
    return name.replace("&", "&&")


@dataclass(frozen=True)
class Transfer:
    """A menu shortcut identified independently of the current row number."""

    tab: object
    key: str
    name: str
    percent: int | None

    def label(self):
        """Return the menu text: the name, and its percentage once known."""
        name = menu_name(self.name)
        return name if self.percent is None else f"{name} - {self.percent}%"


def _rate(item):
    # Worker signals carry the display string produced by format_rate.
    parts = item.text().split() if item else []
    if len(parts) != 2:
        return 0
    try:
        power = ("B/s", "KB/s", "MB/s", "GB/s").index(parts[1])
        return float(parts[0]) * 1024**power
    except ValueError:
        return 0


class TrayTransfers:
    """Read both queues once for a consistent activity and shortcut list."""

    def __init__(self, window):
        table = window.downloads_tab.table
        self.running = []
        self.paused = 0
        self.can_pause = False
        down = 0
        statuses = []
        for state in window.download_states():
            statuses.append((state.running, state.status))
            if state.status == "Paused":
                self.paused += 1
            if state.can_pause:
                self.can_pause = True
            if state.running:
                row = state.row
                size = table.item(row, 1)
                percent = size.data(PROGRESS_ROLE) if size else None
                name = table.item(row, 0).text()
                self.running.append(Transfer(window.downloads_tab, state.key, name, percent))
                down += _rate(table.item(row, 4))

        torrents = []
        for torrent in window.torrent_snapshots:
            if torrent_paused(torrent):
                self.paused += 1
            if torrent_running(torrent):
                torrents.append(torrent)
                self.running.append(Transfer(
                    window.torrents_tab, torrent.torrent_id, torrent.name,
                    int(torrent.progress * 100),
                ))
        self.can_pause = self.can_pause or bool(torrents)
        self.activity = resolve_activity(statuses, torrents)
        if not self.running:
            self.label = "No active transfers"
            if self.paused:
                self.activity = TrayActivity.PAUSED
                self.label = f"{self.paused} paused"
            return

        if self.activity == TrayActivity.UPLOADING:
            speed = sum(t.upload_rate for t in torrents)
            count = sum(t.upload_rate > 0 for t in torrents)
            self.label = f"Uploading {count}"
        else:
            speed = down + sum(t.download_rate for t in torrents)
            count = len(self.running) - sum(t.finished for t in torrents)
            self.label = f"Downloading {count}"
        if speed > 0:
            self.label += " - " + format_rate(speed).replace(".0 ", " ")
