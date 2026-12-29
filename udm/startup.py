"""Opening UDM when the user logs in: one interface over each platform.

macOS and Linux let the user change startup outside UDM, so there the system's
own record is the truth and the saved preference never overrides it.
"""

import logging

from udm import startup_linux, startup_macos
from udm.paths import DARWIN, LINUX, app_command, platform_key
from udm.startup_state import StartupState

WINDOWS_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
WINDOWS_VALUE_NAME = "UDMManager"


def sync_system_startup(enable):
    """Repair the startup entry at launch without undoing a user's change."""
    platform = platform_key()
    if platform == DARWIN and startup_macos.uses_login_item():
        startup_macos.migrate_launch_agent()
    elif platform == LINUX:
        startup_linux.refresh_command(app_command())
    else:
        set_system_startup(enable)


def set_system_startup(enable):
    """Apply a startup choice the user just made and return the new state."""
    platform = platform_key()
    command = app_command()
    if platform == LINUX:
        return startup_linux.set_autostart(enable, command)
    if platform == DARWIN and startup_macos.uses_login_item():
        if not enable:
            startup_macos.remove_launch_agent()
        return startup_macos.set_login_item(enable)
    executable, script_path = command[0], command[1] if len(command) > 1 else None
    if platform == DARWIN:
        startup_macos.sync_launch_agent(enable, executable, script_path)
    else:
        _sync_windows_startup(enable, executable, script_path)
    return StartupState.ENABLED if enable else StartupState.DISABLED


def startup_enabled(saved):
    """Return whether UDM opens at login, or ``saved`` where it is unknown.

    An entry waiting for approval counts as enabled: the user asked for it.
    """
    platform = platform_key()
    if platform == LINUX:
        return startup_linux.state() != StartupState.DISABLED
    if platform == DARWIN:
        return startup_macos.state() != StartupState.DISABLED
    return saved


def _sync_windows_startup(
    enable,
    executable,
    script_path,
    winreg_module=None,
):
    if winreg_module is None:
        import winreg as winreg_module

    desired = f'"{executable}"' + (f' "{script_path}"' if script_path else "")
    access = winreg_module.KEY_READ | winreg_module.KEY_SET_VALUE
    try:
        if enable:
            key = winreg_module.CreateKeyEx(
                winreg_module.HKEY_CURRENT_USER,
                WINDOWS_RUN_KEY,
                0,
                access,
            )
        else:
            try:
                key = winreg_module.OpenKey(
                    winreg_module.HKEY_CURRENT_USER,
                    WINDOWS_RUN_KEY,
                    0,
                    access,
                )
            except FileNotFoundError:
                return
        with key:
            try:
                current, _ = winreg_module.QueryValueEx(
                    key,
                    WINDOWS_VALUE_NAME,
                )
            except FileNotFoundError:
                current = None
            if enable and current != desired:
                winreg_module.SetValueEx(
                    key,
                    WINDOWS_VALUE_NAME,
                    0,
                    winreg_module.REG_SZ,
                    desired,
                )
            elif not enable and current is not None:
                winreg_module.DeleteValue(key, WINDOWS_VALUE_NAME)
    except OSError as error:
        logging.error("Failed to reconcile Windows registry startup: %s", error)
