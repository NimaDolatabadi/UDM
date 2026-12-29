"""Show a ``QMenu``'s actions as a real macOS menu.

The menu is built with AppKit and opened by UDM rather than attached to the
status item, which avoids the Qt crash described in ``tray_menu.py`` while
keeping the system's appearance, keyboard control, and dismissal.
"""

from functools import lru_cache

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QTimer

from udm.ui.menu_icons import SYMBOL_PROPERTY

# QAction property that marks an action as a section title.
HEADER_PROPERTY = "macHeader"
_ICON_POINTS = 16


@lru_cache(maxsize=None)
def _target_class():
    """Define the Objective-C receiver once, and only on macOS."""
    from Foundation import NSObject

    class UDMMenuTarget(NSObject):
        def choose_(self, item):
            action = self.actions.get(item.tag())
            if action is not None:
                # Run after menu tracking ends: actions may open dialogs.
                QTimer.singleShot(0, action.trigger)

    return UDMMenuTarget


class NativeMenu:
    """One opening of a native copy of ``menu`` that follows its changes."""

    def __init__(self, menu):
        import AppKit

        self._appkit = AppKit
        self.source = menu
        self.target = _target_class().alloc().init()
        self.target.actions = {}
        self.native = AppKit.NSMenu.alloc().init()
        # Enabled states come from the actions, not from the responder chain.
        self.native.setAutoenablesItems_(False)
        self.submenus = []
        self._drawn = {}
        self.items = [
            (action, self._add(tag, action))
            for tag, action in enumerate(menu.actions(), start=1)
        ]

    def _add(self, tag, action):
        kit = self._appkit
        if action.isSeparator():
            item = kit.NSMenuItem.separatorItem()
        elif action.property(HEADER_PROPERTY):
            item = kit.NSMenuItem.sectionHeaderWithTitle_("")
        else:
            item = kit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "", "choose:", ""
            )
            item.setTarget_(self.target)
            item.setTag_(tag)
            self.target.actions[tag] = action
            symbol = action.property(SYMBOL_PROPERTY)
            if symbol:
                item.setImage_(
                    kit.NSImage.imageWithSystemSymbolName_accessibilityDescription_(
                        symbol, None
                    )
                )
            if action.menu() is not None:
                submenu = NativeMenu(action.menu())
                self.submenus.append(submenu)
                item.setSubmenu_(submenu.native)
        self.native.addItem_(item)
        return item

    def refresh(self):
        """Copy the actions' current text, state, and visibility."""
        for action, item in self.items:
            if action.isSeparator():
                continue
            # Qt doubles ampersands to show them literally.
            title = action.text().replace("&&", "&").replace("...", "\u2026")
            if item.title() != title:
                item.setTitle_(title)
            item.setEnabled_(action.isEnabled())
            item.setHidden_(not action.isVisible())
            self._copy_icon(action, item)
        for submenu in self.submenus:
            submenu.refresh()

    def _copy_icon(self, action, item):
        icon = action.icon()
        if icon.isNull() or self._drawn.get(item.tag()) == icon.cacheKey():
            return
        self._drawn[item.tag()] = icon.cacheKey()
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        icon.pixmap(_ICON_POINTS * 2, _ICON_POINTS * 2).save(buffer, "PNG")
        image = self._appkit.NSImage.alloc().initWithData_(data.data())
        image.setSize_((_ICON_POINTS, _ICON_POINTS))
        item.setImage_(image)

    def show(self, left, below_top):
        """Open the menu at a point ``below_top`` from the main screen's top.

        Blocks until the menu closes; Qt timers keep running, so transfer
        progress updates while it is open.
        """
        self.source.aboutToShow.emit()
        self.refresh()
        for action, _item in self.items:
            action.changed.connect(self.refresh)
        try:
            # AppKit measures from the bottom of the main screen.
            height = self._appkit.NSScreen.screens()[0].frame().size.height
            self.native.popUpMenuPositioningItem_atLocation_inView_(
                None, (left, height - below_top), None
            )
        finally:
            for action, _item in self.items:
                action.changed.disconnect(self.refresh)
            self.source.aboutToHide.emit()
