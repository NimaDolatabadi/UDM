"""The tray menu, defined once for every desktop.

Linux exports these actions over D-Bus, Windows shows them directly, and macOS
copies them into a native menu, so all three offer the same items.
"""

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMenu, QMessageBox

from udm.ui.mac_menu import HEADER_PROPERTY
from udm.ui.menu_icons import SPIN_STEPS, progress_ring, set_symbol
from udm.ui.tray_recent import RecentMenu
from udm.ui.tray_transfers import TrayTransfers

_SHORTCUTS = 3


def _text(action, label):
    if action.text() != label:
        action.setText(label)


class TrayActions:
    """Own fixed action slots so desktop menu hosts can retain their IDs."""

    def __init__(self, window):
        self.window = window
        self.targets = []
        self.open = False
        self.step = 0
        menu = self.menu = QMenu()
        self.status = menu.addAction("No active transfers")
        self.status.setEnabled(False)
        self.status.setProperty(HEADER_PROPERTY, True)
        self.shortcuts = []
        self.rings = [None] * _SHORTCUTS
        for index in range(_SHORTCUTS):
            action = menu.addAction("")
            action.setVisible(False)
            action.triggered.connect(lambda checked=False, i=index: self._select(i))
            self.shortcuts.append(action)
        self.pause = self._add("Pause All", "pause", window.stop_all)
        self.resume = self._add("Resume All", "resume", window.resume_all)
        self.pause.setVisible(False)
        self.resume.setVisible(False)
        menu.addSeparator()
        self.toggle = self._add("Open UDM", "window", window._on_tray_show_triggered)
        self._add("Add URL...", "add", lambda: self._front(window.prompt_add_url))
        menu.addSeparator()
        self._add("Open Downloads Folder", "folder", self._open_folder)
        self.recent = RecentMenu(menu, window.recent_downloads)
        menu.addSeparator()
        self._add("Options...", "options", lambda: self._front(window.show_options))
        self._add("Quit UDM", "quit", window.quit_app)
        menu.aboutToShow.connect(self._opening)
        menu.aboutToHide.connect(self._closing)

    def _add(self, label, role, callback):
        action = self.menu.addAction(label, callback)
        set_symbol(action, role)
        return action

    def _closing(self):
        self.open = False

    def _opening(self):
        self.open = True
        self.window._capture_tray_window_state()
        self.recent.refresh()
        self.refresh(TrayTransfers(self.window))

    def refresh(self, transfers):
        """Update exported properties only when they change."""
        if not self.open:
            self.window._capture_tray_window_state()
        self.step = (self.step + 1) % SPIN_STEPS
        _text(self.status, transfers.label)
        # One slot: resuming is offered once nothing is left to pause.
        self._show(self.pause, transfers.can_pause)
        self._show(self.resume, bool(transfers.paused) and not transfers.can_pause)
        self.targets = transfers.running[:_SHORTCUTS]
        for index, action in enumerate(self.shortcuts):
            visible = index < len(self.targets)
            if visible:
                _text(action, self.targets[index].label())
                self._draw_ring(index, self.targets[index].percent)
            self._show(action, visible)

    @staticmethod
    def _show(action, visible):
        if action.isVisible() != visible:
            action.setVisible(visible)

    def _draw_ring(self, index, percent):
        ring = (percent, self.step if percent is None else 0)
        if self.rings[index] != ring:
            self.rings[index] = ring
            self.shortcuts[index].setIcon(progress_ring(*ring))

    def _front(self, callback):
        self.window.show_from_tray()
        callback()

    def _select(self, index):
        if index >= len(self.targets):
            return
        target = self.targets[index]
        self.window.show_from_tray()
        table = target.tab.table
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == target.key:
                self.window.tabs.setCurrentWidget(target.tab)
                table.selectRow(row)
                table.scrollToItem(item)
                return

    def _open_folder(self):
        root = self.window.config_manager.download_root
        try:
            root.mkdir(parents=True, exist_ok=True)
            if QDesktopServices.openUrl(QUrl.fromLocalFile(str(root))):
                return
        except OSError:
            pass
        self.window.show_from_tray()
        QMessageBox.warning(self.window, "Downloads", f"Could not open {root}")
