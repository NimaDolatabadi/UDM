"""Tests for the native macOS copy of a menu; AppKit exists only there."""

import sys
import unittest
from unittest.mock import patch

from PyQt6.QtWidgets import QMenu

from tests.qt_support import QtTestCase
from udm.ui.mac_menu import HEADER_PROPERTY, NativeMenu
from udm.ui.menu_icons import SYMBOL_PROPERTY, progress_ring


@unittest.skipUnless(sys.platform == "darwin", "AppKit is macOS-only")
class NativeMenuTests(QtTestCase):
    def setUp(self):
        self.menu = QMenu()
        self.status = self.menu.addAction("Downloading 1")
        self.status.setProperty(HEADER_PROPERTY, True)
        self.menu.addSeparator()
        self.chosen = []
        self.add = self.menu.addAction("Fish && Chips...", lambda: self.chosen.append(1))
        self.add.setProperty(SYMBOL_PROPERTY, "plus")
        self.native = NativeMenu(self.menu)
        self.native.refresh()

    def item(self, index):
        return self.native.native.itemAtIndex_(index)

    def test_items_mirror_the_actions(self):
        self.assertEqual(self.native.native.numberOfItems(), 3)
        self.assertEqual(self.item(0).title(), "Downloading 1")
        self.assertTrue(self.item(1).isSeparatorItem())
        self.assertEqual(self.item(2).title(), "Fish & Chips\u2026")
        self.assertIsNotNone(self.item(2).image())
        self.add.setEnabled(False)
        self.status.setVisible(False)
        self.native.refresh()
        self.assertFalse(self.item(2).isEnabled())
        self.assertTrue(self.item(0).isHidden())

    def test_choosing_an_item_triggers_its_action_after_tracking(self):
        with patch("udm.ui.mac_menu.QTimer.singleShot") as later:
            self.native.target.choose_(self.item(2))
        self.assertEqual(self.chosen, [])
        later.call_args.args[1]()
        self.assertEqual(self.chosen, [1])

    def test_submenus_and_drawn_icons_are_copied(self):
        submenu = QMenu("Recent")
        submenu.addAction("a.iso")
        self.menu.addMenu(submenu)
        self.add.setProperty(SYMBOL_PROPERTY, None)
        self.add.setIcon(progress_ring(25))
        self.native = NativeMenu(self.menu)
        self.native.refresh()
        self.assertEqual(self.item(3).submenu().itemAtIndex_(0).title(), "a.iso")
        first = self.item(2).image()
        self.native.refresh()
        self.assertEqual(self.item(2).image(), first)
        self.add.setIcon(progress_ring(50))
        self.native.refresh()
        self.assertNotEqual(self.item(2).image(), first)
