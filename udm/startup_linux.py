"""Linux startup through an XDG autostart desktop entry."""

import logging
import os
from pathlib import Path

from udm.startup_state import StartupState

_ENTRY_NAME = "udm.desktop"


def autostart_path():
    """Return the per-user autostart entry path."""
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "autostart" / _ENTRY_NAME


def quote_exec_argument(argument):
    """Quote one ``Exec`` argument as the Desktop Entry Specification requires.

    Quoting escapes the reserved characters, then the value itself is a string
    whose backslashes are escaped again; ``%`` would start a field code.
    """
    quoted = "".join(f"\\{char}" if char in '"`$\\' else char for char in str(argument))
    return '"' + quoted.replace("\\", "\\\\").replace("%", "%%") + '"'


def entry_content(command):
    """Return the desktop entry that runs ``command`` at login."""
    exec_line = " ".join(quote_exec_argument(argument) for argument in command)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=UDM\n"
        "Comment=Umbrella Download Manager\n"
        f"Exec={exec_line}\n"
        "Icon=udm\n"
        "Terminal=false\n"
    )


def state(path=None):
    """Return the startup state, honoring switches made in desktop settings."""
    return _state_of(_read_lines(path or autostart_path()))


def _read_lines(path):
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _state_of(lines):
    if lines is None:
        return StartupState.DISABLED
    settings = {line.replace(" ", "").lower() for line in lines}
    if settings & {"hidden=true", "x-gnome-autostart-enabled=false"}:
        return StartupState.DISABLED
    return StartupState.ENABLED


def set_autostart(enable, command, path=None):
    """Write or remove the autostart entry; return the new state."""
    path = path or autostart_path()
    try:
        if enable:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(entry_content(command), encoding="utf-8")
        else:
            path.unlink(missing_ok=True)
    except OSError as error:
        logging.error("Failed to change the autostart entry: %s", error)
    return state(path)


def refresh_command(command, path=None):
    """Point an enabled entry at this copy of UDM after it moved or updated.

    A missing or disabled entry is the user's choice and is left alone.
    """
    path = path or autostart_path()
    lines = _read_lines(path)
    if _state_of(lines) != StartupState.ENABLED:
        return
    exec_line = entry_content(command).splitlines()[4]
    if exec_line not in lines:
        set_autostart(True, command, path)
