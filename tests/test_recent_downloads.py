"""Tests for the remembered list of finished downloads."""

from pathlib import Path
import tempfile
import unittest

from udm.recent_downloads import LIMIT, RecentDownloads


class RecentDownloadsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "recent.json"

    def names(self, store):
        return [name for name, _path in store.existing()]

    def test_newest_first_bounded_and_reloaded(self):
        store = RecentDownloads(self.file)
        for index in range(LIMIT + 2):
            target = self.root / f"{index}.iso"
            target.touch()
            store.add(target.name, target)
        store.add("4.iso", self.root / "4.iso")
        expected = ["4.iso", "6.iso", "5.iso", "3.iso", "2.iso"]
        self.assertEqual(self.names(store), expected)
        self.assertEqual(self.names(RecentDownloads(self.file)), expected)
        (self.root / "6.iso").unlink()
        self.assertNotIn("6.iso", self.names(store))
        store.clear()
        self.assertEqual(self.names(RecentDownloads(self.file)), [])

    def test_damaged_file_starts_empty(self):
        self.file.write_text("{broken")
        with self.assertLogs(level="ERROR"):
            self.assertEqual(RecentDownloads(self.file).existing(), [])
