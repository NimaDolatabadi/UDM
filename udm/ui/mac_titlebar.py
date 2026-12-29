"""Show the logo in the macOS title bar, beside the window buttons.

macOS hides the standard title bar icon until the pointer rests on the title,
so the logo is added as a title bar accessory, which stays visible.
"""

from PyQt6.QtGui import QGuiApplication

_ICON_POINTS = 16
_ACCESSORY_WIDTH = 24
_ACCESSORY_HEIGHT = 28


def add_titlebar_logo(window, image_path):
    """Add the image to ``window``'s title bar; do nothing outside macOS.

    Creates the native window if needed. Returns the accessory controller, or
    ``None`` when the window is not a native macOS one, as in offscreen tests.
    """
    if QGuiApplication.platformName() != "cocoa":
        return None
    import AppKit
    import objc

    view = objc.objc_object(c_void_p=int(window.winId()))
    image = AppKit.NSImage.alloc().initWithContentsOfFile_(str(image_path))
    if image is None or view.window() is None:
        return None
    margin = (_ACCESSORY_HEIGHT - _ICON_POINTS) / 2
    icon = AppKit.NSImageView.alloc().initWithFrame_(
        ((_ACCESSORY_WIDTH - _ICON_POINTS, margin), (_ICON_POINTS, _ICON_POINTS))
    )
    icon.setImage_(image)
    icon.setImageScaling_(AppKit.NSImageScaleProportionallyUpOrDown)
    icon.setAutoresizingMask_(AppKit.NSViewMinYMargin | AppKit.NSViewMaxYMargin)
    holder = AppKit.NSView.alloc().initWithFrame_(
        ((0, 0), (_ACCESSORY_WIDTH, _ACCESSORY_HEIGHT))
    )
    holder.addSubview_(icon)
    accessory = AppKit.NSTitlebarAccessoryViewController.alloc().init()
    accessory.setLayoutAttribute_(AppKit.NSLayoutAttributeLeading)
    accessory.setView_(holder)
    view.window().addTitlebarAccessoryViewController_(accessory)
    return accessory
