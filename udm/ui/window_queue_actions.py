"""Pause, resume, stop, and delete actions for download queue rows."""

from typing import NamedTuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QTableWidgetItem

from udm.ui.download_roles import PATH_ROLE, URL_ROLE


class DownloadState(NamedTuple):
    """Queue row identity and admission state at the time of a scan."""

    row: int
    key: str
    status: str
    running: bool

    @property
    def can_pause(self):
        return self.running or self.status == "Queued"


def torrent_running(snapshot):
    """Include completed seeds only while they are uploading."""
    if snapshot.status == "Paused" or snapshot.status.startswith("Failed"):
        return False
    return snapshot.upload_rate > 0 or (
        not snapshot.finished and snapshot.status != "Completed"
    )


def torrent_pausable(snapshot):
    """Include idle seeds, which could start uploading after Pause All."""
    return snapshot.status != "Paused" and not snapshot.status.startswith("Failed")


def torrent_paused(snapshot):
    """A finished seed must never be restarted by Resume All."""
    return snapshot.status == "Paused" and not snapshot.finished


class QueueActionsController:
    """Control selected rows and both transfer queues."""

    def get_active_table(self):
        """Return the queue table controlled by shared toolbar actions."""
        if self.tabs.currentWidget() is self.downloads_tab:
            return self.downloads_tab.table
        if self.tabs.currentWidget() is self.torrents_tab:
            return self.torrents_tab.table
        return None

    def get_selected_rows_and_ids(self):
        """Return identifiers and row locations for selected queue entries."""
        table = self.get_active_table()
        if table is None:
            return []
        return [
            (
                table.item(index.row(), 0).data(Qt.ItemDataRole.UserRole),
                index.row(),
                table,
            )
            for index in table.selectionModel().selectedRows()
            if table.item(index.row(), 0)
        ]

    def pause_selected(self):
        """Pause selected workers and update their visible queue state."""
        for download_id, row, table in self.get_selected_rows_and_ids():
            if table is self.torrents_tab.table:
                self.pause_torrent(download_id)
                continue
            status = table.item(row, 2)
            if status and status.text().startswith(("Completed", "Failed")):
                continue
            worker = self.active_workers.get(download_id)
            if worker:
                worker.pause()
            self.manually_paused.add(download_id)
            table.setItem(row, 2, QTableWidgetItem("Paused"))

    def resume_selected(self):
        """Resume workers or start queue entries that were initially paused."""
        # Requeueing a running row would let another one take its slot.
        running = {state.key for state in self.download_states() if state.running}
        for download_id, row, table in self.get_selected_rows_and_ids():
            if table is self.torrents_tab.table:
                self.resume_torrent(download_id)
                continue
            status_item = table.item(row, 2)
            status = status_item.text() if status_item else ""
            if download_id in running or status.startswith(("Completed", "Failed")):
                continue
            self._queue_resume(download_id, row)
        self.reconcile_download_queue()

    def _queue_resume(self, download_id, row):
        self.manually_paused.discard(download_id)
        table = self.downloads_tab.table
        if download_id not in self.active_workers and download_id not in self.pending_downloads:
            item = table.item(row, 0)
            self.pending_downloads[download_id] = (item.data(URL_ROLE), item.data(PATH_ROLE))
        table.setItem(row, 2, QTableWidgetItem("Queued"))

    def download_states(self):
        """Yield row, identifier, status and running flag in display order."""
        table = self.downloads_tab.table
        for row in range(table.rowCount()):
            name, state = table.item(row, 0), table.item(row, 2)
            if name is None or state is None:
                continue
            key = name.data(Qt.ItemDataRole.UserRole)
            status = state.text()
            running = key in self.active_workers and not status.startswith(
                ("Queued", "Scheduled", "Paused", "Completed", "Failed")
            )
            yield DownloadState(row, key, status, running)

    def _apply_to_torrents(self, eligible, action):
        # Recheck the engine in case a transfer finished while the menu was open.
        self.refresh_torrents()
        targets = [t.torrent_id for t in self.torrent_snapshots if eligible(t)]
        for key in targets:
            action(key)
        if targets:
            self.refresh_torrents()

    def stop_all(self):
        """Pause running transfers and queued replacements across both tabs."""
        self._apply_to_torrents(torrent_pausable, self.pause_torrent)
        for state in self.download_states():
            if state.can_pause:
                self.manually_paused.add(state.key)
                if state.key in self.active_workers:
                    self.active_workers[state.key].pause()
                self.downloads_tab.table.setItem(state.row, 2, QTableWidgetItem("Paused"))

    def resume_all(self):
        """Release only paused rows, leaving download admission to the scheduler."""
        self._apply_to_torrents(torrent_paused, self.resume_torrent)
        for state in self.download_states():
            if state.status == "Paused":
                self._queue_resume(state.key, state.row)
        self.reconcile_download_queue()

    def delete_selected(self):
        """Cancel and remove all selected queue entries."""
        selections = sorted(
            self.get_selected_rows_and_ids(),
            key=lambda selection: selection[1],
            reverse=True,
        )
        # Removing bottom-up keeps remaining row indexes valid during the loop.
        for download_id, row, table in selections:
            if table is self.torrents_tab.table:
                # Torrent data stays on disk; only the transfer is removed.
                self.remove_torrent(download_id)
                table.removeRow(row)
                continue
            worker = self.active_workers.pop(download_id, None)
            if worker:
                worker.cancel()
                self.cancelling_workers[download_id] = worker
            self.pending_downloads.pop(download_id, None)
            self.download_requests.pop(download_id, None)
            self.download_routers.pop(download_id, None)
            self.manually_paused.discard(download_id)
            table.removeRow(row)
        self.reconcile_download_queue()

    def delete_completed(self):
        """Remove completed rows from download and torrent tables."""
        for table in (self.downloads_tab.table, self.torrents_tab.table):
            completed = [
                row
                for row in range(table.rowCount())
                if table.item(row, 2)
                and table.item(row, 2).text() == "Completed"
            ]
            for row in reversed(completed):
                if table is self.torrents_tab.table:
                    self.remove_torrent(table.item(row, 0).data(Qt.ItemDataRole.UserRole))
                table.removeRow(row)
