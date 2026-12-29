"""Tests for the tray activity decision, its animation, and its artwork."""

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock
from xml.etree import ElementTree

from tests.qt_support import FakeWorker, MainWindowTestCase, QtTestCase
from udm import paths
from udm.ui import tray_artwork
from udm.ui.tray_activity import TrayAnimator, resolve_activity
from udm.ui.tray_artwork import TrayActivity


def torrent(status, down=0, up=0):
    return SimpleNamespace(status=status, download_rate=down, upload_rate=up)


class ResolveActivityTests(unittest.TestCase):
    def test_activity_reflects_downloads_and_torrents(self):
        cases = (
            ([], [], TrayActivity.IDLE),
            ([(False, "Completed"), (False, "Queued")], [], TrayActivity.IDLE),
            ([(False, "Paused")], [], TrayActivity.PAUSED),
            ([(True, "Downloading"), (False, "Paused")], [], TrayActivity.DOWNLOADING),
            ([], [torrent("Downloading", 900, 100)], TrayActivity.DOWNLOADING),
            ([], [torrent("Downloading", 0, 0)], TrayActivity.DOWNLOADING),
            ([], [torrent("Completed", 0, 100)], TrayActivity.UPLOADING),
            ([(True, "Downloading")], [torrent("Completed", 0, 9)], TrayActivity.DOWNLOADING),
            ([], [torrent("Paused")], TrayActivity.PAUSED),
            ([], [torrent("Completed"), torrent("Failed: disk")], TrayActivity.IDLE),
        )
        for statuses, torrents, expected in cases:
            with self.subTest(statuses=statuses, torrents=torrents):
                self.assertEqual(resolve_activity(statuses, torrents), expected)


class TrayAnimatorTests(QtTestCase):
    def setUp(self):
        self.icon = MagicMock()
        self.icon.isVisible.return_value = True
        self.animator = TrayAnimator(self.icon)
        self.addCleanup(self.animator.timer.stop)

    def test_only_moving_states_run_the_timer(self):
        for activity in TrayActivity:
            self.animator.show_activity(activity)
            moving = activity in (TrayActivity.DOWNLOADING, TrayActivity.UPLOADING)
            self.assertEqual(self.animator.timer.isActive(), moving)

    def test_repeated_updates_do_not_restart_the_cycle(self):
        self.animator.show_activity(TrayActivity.DOWNLOADING)
        self.animator._advance()
        self.animator.show_activity(TrayActivity.DOWNLOADING)
        self.assertEqual(self.animator.frame, 1)

    def test_disabled_animation_and_hidden_icons_stay_still(self):
        self.animator.show_activity(TrayActivity.DOWNLOADING, animated=False)
        self.assertFalse(self.animator.timer.isActive())
        self.assertEqual(
            self.animator.frame, tray_artwork.rest_frame(TrayActivity.DOWNLOADING)
        )
        self.icon.isVisible.return_value = False
        self.animator.show_activity(TrayActivity.DOWNLOADING)
        self.assertFalse(self.animator.timer.isActive())


class TrayActivityWindowTests(MainWindowTestCase):
    def test_window_reports_running_then_paused_downloads(self):
        table = self.window.downloads_tab.table
        self.window.queue_download("https://example.com/a.zip", start_paused=True)
        self.window.refresh_tray_activity()
        self.assertEqual(self.window.tray_animator.activity, TrayActivity.PAUSED)
        download_id = self.window.downloads_tab.table.item(0, 0).data(0x0100)
        self.window.active_workers[download_id] = FakeWorker()
        table.setItem(0, 2, self._item("Downloading"))
        self.window.refresh_tray_activity()
        self.assertEqual(self.window.tray_animator.activity, TrayActivity.DOWNLOADING)


class ArtworkTests(unittest.TestCase):
    def test_every_frame_is_written_as_valid_recolorable_svg(self):
        with tempfile.TemporaryDirectory() as temp:
            tray_artwork.write_symbolic_icons(temp, "#2f81f7")
            files = sorted(Path(temp).iterdir())
            self.assertEqual(
                len(files), sum(map(tray_artwork.frame_count, TrayActivity))
            )
            for path in files:
                ElementTree.parse(path)
                self.assertNotIn("stroke", path.read_text())

    def test_tray_and_logo_share_one_canopy(self):
        logo = paths.resource_path("assets", "logo.svg").read_text()
        self.assertIn(tray_artwork.CANOPY, logo)
