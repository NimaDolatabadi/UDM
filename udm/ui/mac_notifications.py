"""macOS notifications through the UserNotifications framework.

Qt still uses ``NSUserNotification``, which Apple deprecated in macOS 11. The
framework identifies the sender by its app bundle and raises an exception
without one, so callers must only use this module in the bundled app.
"""

from functools import lru_cache
import logging
import uuid

_TARGET_KEY = "target"


@lru_cache(maxsize=None)
def _delegate_class():
    """Define the Objective-C delegate once, and only on macOS."""
    import objc
    from Foundation import NSObject
    import UserNotifications as UN

    class UDMNotificationDelegate(
        NSObject, protocols=[objc.protocolNamed("UNUserNotificationCenterDelegate")]
    ):
        def userNotificationCenter_willPresentNotification_withCompletionHandler_(
            self, _center, _notification, done
        ):
            # Without this, macOS hides notifications while UDM is in front.
            done(
                UN.UNNotificationPresentationOptionBanner
                | UN.UNNotificationPresentationOptionList
                | UN.UNNotificationPresentationOptionSound
            )

        def userNotificationCenter_didReceiveNotificationResponse_withCompletionHandler_(
            self, _center, response, done
        ):
            if response.actionIdentifier() == UN.UNNotificationDefaultActionIdentifier:
                info = response.notification().request().content().userInfo()
                self.on_click(str(info.get(_TARGET_KEY) or ""))
            done()

    return UDMNotificationDelegate


class MacNotifications:
    """Send notifications as UDM; ``on_click`` may run on a system thread."""

    def __init__(self, on_click, center=None):
        import UserNotifications

        self._un = UserNotifications
        self.center = (
            center or UserNotifications.UNUserNotificationCenter.currentNotificationCenter()
        )
        # Retained here: the center only keeps a weak reference.
        self.delegate = _delegate_class().alloc().init()
        self.delegate.on_click = on_click
        self.center.setDelegate_(self.delegate)

    def prepare(self):
        """Ask for permission; macOS prompts only the first time."""
        self._when_allowed(lambda: None)

    def show(self, title, body, target):
        """Send one notification, once the user has allowed them."""
        content = self._un.UNMutableNotificationContent.alloc().init()
        content.setTitle_(title)
        content.setBody_(body)
        content.setSound_(self._un.UNNotificationSound.defaultSound())
        content.setUserInfo_({_TARGET_KEY: target})
        request = self._un.UNNotificationRequest.requestWithIdentifier_content_trigger_(
            str(uuid.uuid4()), content, None
        )
        self._when_allowed(
            lambda: self.center.addNotificationRequest_withCompletionHandler_(
                request, _log_failure
            )
        )

    def _when_allowed(self, action):
        def answered(granted, error):
            if granted:
                action()
            elif error is not None:
                _log_failure(error)

        options = (
            self._un.UNAuthorizationOptionAlert | self._un.UNAuthorizationOptionSound
        )
        self.center.requestAuthorizationWithOptions_completionHandler_(options, answered)


def _log_failure(error):
    if error is not None:
        logging.error("Notification failed: %s", error)
