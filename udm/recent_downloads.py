"""The last few finished downloads, remembered across launches."""

import json
import logging
from pathlib import Path

LIMIT = 5


class RecentDownloads:
    """Keep the newest finished downloads first in a small JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self._entries = self._load()

    def _load(self):
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            return [(str(name), str(target)) for name, target in saved][:LIMIT]
        except FileNotFoundError:
            return []
        except (OSError, ValueError, TypeError) as error:
            logging.error("Recent downloads could not be read: %s", error)
            return []

    def add(self, name, target):
        """Put one finished download first.

        ``target`` is its file, or its folder when the file name is unknown.
        """
        entry = (str(name), str(target))
        others = [saved for saved in self._entries if saved != entry]
        self._save([entry, *others][:LIMIT])

    def clear(self):
        """Forget every entry; the downloaded files stay."""
        self._save([])

    def existing(self):
        """Return (name, path) pairs whose file or folder is still there."""
        pairs = [(name, Path(target)) for name, target in self._entries]
        return [(name, target) for name, target in pairs if target.exists()]

    def _save(self, entries):
        self._entries = entries
        try:
            self.path.write_text(
                json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError as error:
            logging.error("Recent downloads could not be saved: %s", error)
