"""Offscreen coverage of persistent tray actions and transfer navigation."""

from pathlib import Path
from unittest.mock import Mock, patch

from tests.qt_support import MainWindowTestCase
from udm.torrent.status import TorrentSnapshot


def torrent(key, status="Downloading", down=1024, up=0):
    return TorrentSnapshot(
        key, key, 1024, 512, 0.5, status, down, up, 1, 0, status == "Completed"
    )


class TrayActionTests(MainWindowTestCase):
    def setUp(self):
        super().setUp()
        self.window.start_worker = self._recording_starter([])
        self.actions = self.window.tray_actions
        self.menu = self.window.tray_menu
        self.read = Mock(return_value="")
        clipboard = patch("udm.ui.window_add_downloads.QApplication.clipboard")
        self.clipboard = clipboard.start().return_value
        self.clipboard.text = self.read
        self.addCleanup(clipboard.stop)

    def trigger(self, label):
        next(action for action in self.menu.actions() if action.text() == label).trigger()

    def test_idle_timer_preserves_actions_and_never_reads_clipboard(self):
        original = self.menu.actions()
        self.window.refresh_tray_activity()
        changed = Mock()
        for action in original:
            action.changed.connect(changed)
        self.window.refresh_tray_activity()
        changed.assert_not_called()
        self.read.assert_not_called()
        self.assertEqual(original, self.menu.actions())
        self.assertFalse(self.actions.status.isEnabled())
        self.assertFalse(self.actions.pause.isVisible())
        self.assertFalse(self.actions.resume.isVisible())
        self.assertEqual(self.actions.status.text(), "No active transfers")

    def test_shortcuts_are_bounded_and_resolve_current_rows_by_id(self):
        window = self.window
        window.add_to_downloads("https://example.org/first")
        key = window.add_to_downloads("https://example.org/" + "a" * 60 + ".zip")
        window.on_worker_progress(key, 1, 4, "1.0 KB/s", "--", "Downloading")
        window.torrent_snapshots = [torrent("one"), torrent("two")]
        self.menu.aboutToShow.emit()
        self.assertEqual(self.actions.status.text(), "Downloading 4 - 3 KB/s")
        self.assertEqual(sum(a.isVisible() for a in self.actions.shortcuts), 3)
        second = self.actions.shortcuts[1]
        self.assertIn("...", second.text())
        self.assertTrue(second.text().endswith(".zip - 25%"))
        table = window.downloads_tab.table
        table.removeRow(0)
        window.tabs.setCurrentWidget(window.torrents_tab)
        second.trigger()
        self.assertTrue(window.isVisible())
        self.assertIs(window.tabs.currentWidget(), window.downloads_tab)
        self.assertEqual(table.selectionModel().selectedRows()[0].row(), 0)

    def test_upload_and_torrent_selection_then_paused(self):
        window = self.window
        window._torrent_row("other")
        window._torrent_row("seed")
        window.torrent_snapshots = [torrent("seed", "Completed", 0, 307200)]
        window.refresh_tray_activity()
        self.assertEqual(self.actions.status.text(), "Uploading 1 - 300 KB/s")
        self.actions.shortcuts[0].trigger()
        self.assertIs(window.tabs.currentWidget(), window.torrents_tab)
        self.assertEqual(window.torrents_tab.table.currentRow(), 1)
        window.torrent_snapshots = [torrent("other", "Paused")]
        window.refresh_tray_activity()
        self.assertEqual(self.actions.status.text(), "1 paused")
        self.assertFalse(self.actions.shortcuts[0].isVisible())
        self.assertTrue(self.actions.resume.isVisible())
        self.assertFalse(self.actions.pause.isVisible())

    def test_add_url_suggests_only_a_copied_link(self):
        for text, suggested in (
            ("some words", ""), ("ftp://example.org", ""),
            (" https://example.org/a ", "https://example.org/a"),
        ):
            self.read.return_value = text
            with patch(
                "udm.ui.window_add_downloads.QInputDialog.getText", return_value=("", False)
            ) as ask:
                self.trigger("Add URL...")
            self.assertEqual(ask.call_args.kwargs["text"], suggested)
        for link, method in (
            ("https://example.org/a", "offer_download"),
            ("magnet:?xt=urn:btih:abc", "add_torrent_source"),
        ):
            with patch(
                "udm.ui.window_add_downloads.QInputDialog.getText", return_value=(link, True)
            ), patch.object(self.window, method) as add:
                self.trigger("Add URL...")
            add.assert_called_once_with(link)

    def test_rings_fill_with_progress_and_spin_without_a_total(self):
        window = self.window
        key = window.add_to_downloads("https://example.org/a.iso")
        slot = self.actions.shortcuts[0]
        window.refresh_tray_activity()
        spinning = slot.icon().cacheKey()
        window.refresh_tray_activity()
        self.assertNotEqual(slot.icon().cacheKey(), spinning)
        window.on_worker_progress(key, 1, 4, "1.0 KB/s", "--", "Downloading")
        window.refresh_tray_activity()
        quarter = slot.icon().cacheKey()
        window.refresh_tray_activity()
        self.assertEqual(slot.icon().cacheKey(), quarter)
        window.on_worker_progress(key, 2, 4, "1.0 KB/s", "--", "Downloading")
        window.refresh_tray_activity()
        self.assertNotEqual(slot.icon().cacheKey(), quarter)

    def test_finished_download_is_listed_and_shown_in_its_folder(self):
        window, recent = self.window, self.actions.recent
        self.assertFalse(recent.action.isVisible())
        key = window.add_to_downloads("https://example.org/a.iso")
        saved = self.manager.download_root / "R&D.iso"
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(b"x")
        window.on_worker_relocated(key, str(saved))
        window.on_worker_completed(key, True, "")
        self.assertTrue(recent.action.isVisible())
        self.assertEqual(recent.slots[0].text(), "R&&D.iso")
        with patch("udm.ui.tray_recent.show_file") as show:
            recent.slots[0].trigger()
        show.assert_called_once_with(saved)
        saved.unlink()
        self.menu.aboutToShow.emit()
        self.assertFalse(recent.action.isVisible())

    def test_toggle_preserves_state_while_menu_is_open(self):
        with patch("udm.ui.window_tray.is_in_front", return_value=True) as front:
            self.menu.aboutToShow.emit()
            front.return_value = False
            self.window.refresh_tray_activity()
            with patch.object(self.window, "hide_to_tray") as hide:
                self.trigger("Hide UDM")
                hide.assert_called_once_with()

    def test_dialogs_restore_first_and_folder_uses_configured_root(self):
        for label, method in (("Add URL...", "prompt_add_url"), ("Options...", "show_options")):
            self.window.hide()
            with patch.object(self.window, method, side_effect=lambda: self.assertTrue(
                self.window.isVisible()
            )) as dialog:
                self.trigger(label)
                dialog.assert_called_once_with()
        with patch("udm.ui.tray_actions.QDesktopServices.openUrl") as open_url:
            self.trigger("Open Downloads Folder")
            self.assertEqual(
                Path(open_url.call_args.args[0].toLocalFile()), self.manager.download_root
            )
