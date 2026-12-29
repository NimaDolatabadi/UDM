"""Offscreen checks for queue-wide pause and scheduled resume."""

from dataclasses import replace
from unittest.mock import Mock

from tests.qt_support import MainWindowTestCase
from tests.test_ui_torrents import FakeEngine


class SeedingEngine(FakeEngine):
    """Report the torrent named ``done`` as finished, as libtorrent does."""

    def snapshots(self):
        return [
            replace(item, status="Completed", finished=True)
            if item.torrent_id == "done" else item
            for item in super().snapshots()
        ]


class QueueAllTests(MainWindowTestCase):
    def setUp(self):
        super().setUp()
        self.started = []
        self.window.start_worker = self._recording_starter(self.started)
        self.manager.config["max_concurrent"] = 1

    def test_pause_includes_queued_replacements_and_resume_obeys_limits(self):
        window = self.window
        first = window.add_to_downloads("https://example.org/a")
        second = window.add_to_downloads("https://example.org/b")
        engine = window.torrent_engine = SeedingEngine(None)
        engine.torrents = {"active": "Downloading", "done": "Completed", "bad": "Failed"}
        window.refresh_torrents()
        window.refresh_tray_activity()
        window.tray_actions.pause.trigger()
        window.reconcile_download_queue()
        self.assertEqual(window.manually_paused, {first, second})
        self.assertTrue(window.active_workers[first].paused)
        self.assertEqual(engine.torrents["active"], "Paused")
        self.assertEqual(engine.torrents["done"], "Paused")
        self.assertEqual(engine.torrents["bad"], "Failed")
        window.refresh_torrents()
        window.refresh_tray_activity()
        self.assertEqual(window.tray_actions.status.text(), "3 paused")
        engine.resume = Mock()
        window.tray_actions.resume.trigger()
        engine.resume.assert_called_once_with("active")
        self.assertEqual(self.started, [first])
        self.assertFalse(window.active_workers[first].paused)

    def test_running_worker_keeps_slot_and_closed_schedule_never_resumes(self):
        window = self.window
        first = window.add_to_downloads("https://example.org/a")
        window.stop_all()
        second = window.add_to_downloads("https://example.org/b")
        self.manager.config["schedules"].append({"active": False})
        window.add_to_downloads("https://example.org/night", True, 1)
        window.resume_all()
        table = window.downloads_tab.table
        self.assertTrue(window.active_workers[first].paused)
        self.assertFalse(window.active_workers[second].paused)
        self.assertEqual(table.item(0, 2).text(), "Queued")
        self.assertEqual(table.item(2, 2).text(), "Scheduled")
        window.on_worker_completed(second, True, "")
        self.assertFalse(window.active_workers[first].paused)
        self.assertEqual(self.started, [first, second])

    def test_resuming_a_running_row_keeps_its_slot(self):
        window = self.window
        waiting = window.add_to_downloads("https://example.org/a")
        window.stop_all()
        running = window.add_to_downloads("https://example.org/b")
        window.resume_all()
        rows = [(running, 1, window.downloads_tab.table)]
        window.get_selected_rows_and_ids = lambda: rows
        window.resume_selected()
        self.assertFalse(window.active_workers[running].paused)
        self.assertTrue(window.active_workers[waiting].paused)

    def test_resume_skips_terminal_rows(self):
        window = self.window
        for status in ("Completed", "Failed: timeout"):
            key = window.add_to_downloads("https://example.org/a", start_paused=True)
            row = window.find_download_row(key)
            window.downloads_tab.table.setItem(row, 2, self._item(status))
        paused = window.add_to_downloads("https://example.org/b", start_paused=True)
        window.resume_all()
        self.assertEqual(self.started, [paused])
