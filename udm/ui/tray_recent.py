"""Recent Downloads submenu of the tray menu."""

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMenu

from udm.bridge.browser_detect import reveal_command, run_quietly
from udm.recent_downloads import LIMIT
from udm.ui.menu_icons import set_symbol
from udm.ui.tray_transfers import menu_name


def show_file(path):
    """Show a finished download in the file manager without opening it."""
    if path.is_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    else:
        run_quietly([reveal_command(path)])


class RecentMenu:
    """Fixed action slots over a :class:`RecentDownloads` store."""

    def __init__(self, parent_menu, store):
        self.store = store
        self.targets = []
        # Retained: the parent menu does not own a submenu added to it.
        self.menu = QMenu("Recent Downloads")
        self.action = parent_menu.addMenu(self.menu)
        set_symbol(self.action, "recent")
        self.slots = []
        for index in range(LIMIT):
            slot = self.menu.addAction("")
            set_symbol(slot, "file")
            slot.triggered.connect(lambda checked=False, i=index: self._show(i))
            self.slots.append(slot)
        self.menu.addSeparator()
        set_symbol(self.menu.addAction("Clear Recent", self._clear), "clear")
        self.refresh()

    def refresh(self):
        """List the downloads that still exist; hide the submenu if none do."""
        entries = self.store.existing()
        self.targets = [target for _name, target in entries]
        for index, slot in enumerate(self.slots):
            if index < len(entries):
                slot.setText(menu_name(entries[index][0]))
            slot.setVisible(index < len(entries))
        self.action.setVisible(bool(entries))

    def _show(self, index):
        if index < len(self.targets):
            show_file(self.targets[index])

    def _clear(self):
        self.store.clear()
        self.refresh()
