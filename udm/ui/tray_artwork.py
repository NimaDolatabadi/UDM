"""Tray icon artwork: one umbrella whose lower half shows the current activity.

The canopy never moves, so the icon stays recognizable; only the part below it
changes. Shapes are filled, never stroked, because GTK recolors symbolic icons
by overriding fills.
"""

from enum import Enum
from pathlib import Path

CANOPY = (
    "M448 125V108A64 64 0 0 1 576 108V125C790 153 953 315 982 523C986 551 957 567 "
    "935 548Q815 438 691 553Q671 572 651 553Q512 420 373 553Q353 572 333 553Q209 "
    "438 89 548C67 567 38 551 42 523C71 315 234 153 448 125Z"
)
_LEFT_ARM = (
    "M383.01 698.99L553.01 868.99A58 58 0 0 1 470.99 951.01L300.99 781.01"
    "A58 58 0 0 1 383.01 698.99Z"
)
_RIGHT_ARM = (
    "M640.99 698.99L470.99 868.99A58 58 0 0 0 553.01 951.01L723.01 781.01"
    "A58 58 0 0 0 640.99 698.99Z"
)
# Vertical offsets of the arrowhead per frame, on the 1024 grid. The repeated
# rest position gives each cycle a pause, so the motion reads as a pulse.
_DROP = (-170, -110, -50, 0, 0, 0)
_CLIMB = (100, 66, 33, 0, 0, 0)
ICON_PREFIX = "udm-tray"


class TrayActivity(Enum):
    """What the tray icon says UDM is doing."""

    IDLE = "idle"
    DOWNLOADING = "downloading"
    UPLOADING = "uploading"
    PAUSED = "paused"


def frame_count(activity):
    """Return the number of animation frames; still states have one."""
    if activity == TrayActivity.DOWNLOADING:
        return len(_DROP)
    if activity == TrayActivity.UPLOADING:
        return len(_CLIMB)
    return 1


def rest_frame(activity):
    """Return the frame that represents ``activity`` without motion."""
    return frame_count(activity) - 1


def icon_name(activity, frame):
    """Return the symbolic theme icon name of one frame."""
    return f"{ICON_PREFIX}-{activity.value}-{frame}-symbolic"


def frame_svg(activity, frame, color, symbolic=False):
    """Return one frame as an SVG document in ``color``.

    A ``symbolic`` document lets the desktop recolor it: GTK overrides fills,
    and Plasma replaces the named style. Other hosts show ``color``.
    """
    attributes = f'fill="{color}"'
    style = ""
    if symbolic:
        attributes = 'class="ColorScheme-Text" fill="currentColor"'
        style = (
            '<style type="text/css" id="current-color-scheme">'
            f".ColorScheme-Text {{ color: {color}; }}</style>"
        )
    shapes = "".join(
        f"<{shape} {attributes}/>"
        for shape in (f'path d="{CANOPY}"', *_lower_shapes(activity, frame))
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        f'viewBox="0 0 1024 1024">{style}{shapes}</svg>'
    )


def write_symbolic_icons(directory, color):
    """Write every frame as a themed icon file for Linux packages."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for activity in TrayActivity:
        for frame in range(frame_count(activity)):
            path = directory / f"{icon_name(activity, frame)}.svg"
            path.write_text(
                frame_svg(activity, frame, color, symbolic=True), encoding="utf-8"
            )


def _lower_shapes(activity, frame):
    if activity == TrayActivity.PAUSED:
        return [_bar(400, 690, 910), _bar(624, 690, 910)]
    if activity == TrayActivity.UPLOADING:
        # The head is flipped to point up, and kept clear of the canopy: joined
        # to it, the shape reads as a figure with legs instead of an arrow.
        offset = _CLIMB[frame]
        move = f'transform="translate(0 {1570 + offset}) scale(1 -1)"'
        return [_bar(512, 660 + offset, 910), *_head(move)]
    offset = _DROP[frame] if activity == TrayActivity.DOWNLOADING else 0
    return [_bar(512, 478, 910 + offset), *_head(f'transform="translate(0 {offset})"')]


def _head(transform):
    return [f'path d="{arm}" {transform}' for arm in (_LEFT_ARM, _RIGHT_ARM)]


def _bar(center, top, bottom):
    """Return a round-ended vertical bar between two end-cap centers."""
    return (
        f'rect x="{center - 58}" y="{top - 58}" width="116" '
        f'height="{bottom - top + 116}" rx="58"'
    )
