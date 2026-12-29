"""Tests for finished-download notifications and what a click opens."""

import sys
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtDBus import QDBusMessage

from tests.qt_support import MainWindowTestCase, QtTestCase
from udm.ui.linux_notifications import LinuxNotifications
from udm.ui.notifier import Notifier


class NotifierTests(MainWindowTestCase):
    def setUp(self):
        super().setUp()
        self.service = Mock()
        self.window.notifier = Notifier(self.window, self.service)
        self.window.start_worker = self._recording_starter([])

    def finish(self, name="a.iso"):
        key = self.window.add_to_downloads("https://example.org/a.iso")
        saved = self.manager.download_root / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.touch()
        self.window.on_worker_relocated(key, str(saved))
        self.window.on_worker_completed(key, True, "")
        return saved

    def test_finished_download_follows_the_option_not_the_tray_icon(self):
        self.finish()
        self.service.show.assert_not_called()
        self.manager.config["sound_on_complete"] = True
        self.window.tray_icon.hide()
        saved = self.finish("b.iso")
        self.service.show.assert_called_once_with("Download complete", "b.iso", str(saved))

    def test_failed_download_is_not_announced_as_complete(self):
        self.manager.config["sound_on_complete"] = True
        key = self.window.add_to_downloads("https://example.org/a.iso")
        self.window.on_worker_completed(key, False, "timeout")
        self.service.show.assert_not_called()

    def test_click_reveals_the_file_or_opens_udm(self):
        saved = self.finish()
        with (
            patch("udm.ui.notifier.show_file") as show,
            patch.object(self.window, "show_from_tray") as open_window,
        ):
            self.window.notifier.clicked.emit(str(saved))
            show.assert_called_once_with(saved)
            open_window.assert_not_called()
            saved.unlink()
            self.window.notifier.clicked.emit(str(saved))
            self.window.notifier.clicked.emit("")
        show.assert_called_once()
        self.assertEqual(open_window.call_count, 2)


class LinuxNotificationTests(QtTestCase):
    def signal(self, *arguments):
        message = QDBusMessage.createSignal("/a", "a.b", "c")
        message.setArguments(list(arguments))
        return message

    def test_only_clicks_on_our_notifications_count(self):
        clicked = Mock()
        service = LinuxNotifications(clicked, Mock(), bus=Mock())
        service.targets[7] = "/a.iso"
        service._invoked(self.signal(8, "default"))
        clicked.assert_not_called()
        service._invoked(self.signal(7, "default"))
        clicked.assert_called_once_with("/a.iso")
        service._closed(self.signal(7, 2))
        service._invoked(self.signal(7, "default"))
        clicked.assert_called_once()


@unittest.skipUnless(sys.platform == "darwin", "UserNotifications is macOS-only")
class MacNotificationTests(unittest.TestCase):
    def setUp(self):
        from udm.ui.mac_notifications import MacNotifications

        self.center = Mock()
        self.clicked = Mock()
        self.service = MacNotifications(self.clicked, self.center)

    def answer(self, granted):
        call = self.center.requestAuthorizationWithOptions_completionHandler_.call_args
        call.args[1](granted, None)

    def test_sends_only_after_permission(self):
        self.service.show("Download complete", "a.iso", "/a.iso")
        self.answer(False)
        self.center.addNotificationRequest_withCompletionHandler_.assert_not_called()
        self.answer(True)
        request = self.center.addNotificationRequest_withCompletionHandler_.call_args.args[0]
        self.assertEqual(request.content().body(), "a.iso")
        self.assertEqual(request.content().userInfo()["target"], "/a.iso")

    def test_only_a_click_opens_the_target(self):
        import UserNotifications as UN

        response, done = Mock(), Mock()
        content = response.notification().request().content()
        content.userInfo.return_value = {"target": "/a.iso"}
        name = "userNotificationCenter_didReceiveNotificationResponse_withCompletionHandler_"
        respond = getattr(self.service.delegate, name)
        response.actionIdentifier.return_value = UN.UNNotificationDismissActionIdentifier
        respond(None, response, done)
        self.clicked.assert_not_called()
        response.actionIdentifier.return_value = UN.UNNotificationDefaultActionIdentifier
        respond(None, response, done)
        self.clicked.assert_called_once_with("/a.iso")
        self.assertEqual(done.call_count, 2)
