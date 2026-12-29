"""macOS login item: ``SMAppService`` for the app, a LaunchAgent for source runs.

``SMAppService`` lists UDM under System Settings > General > Login Items, where
the user can also remove or block it. It needs an app bundle, so running from
source keeps the older LaunchAgent property list.
"""

import logging
from pathlib import Path
import plistlib

from udm import paths
from udm.startup_state import StartupState

STARTUP_LABEL = "com.udm.manager"
# SMAppServiceStatus values.
_ENABLED = 1
_REQUIRES_APPROVAL = 2


def launch_agent_path():
    """Return the property list used by source runs and by UDM before 0.13."""
    return Path.home() / "Library/LaunchAgents" / f"{STARTUP_LABEL}.plist"


def uses_login_item():
    """Return whether this run can register itself as a login item."""
    return paths.app_bundle() is not None


def state(service=None, plist_path=None):
    """Return the startup state macOS currently holds."""
    if not uses_login_item():
        path = plist_path or launch_agent_path()
        return StartupState.ENABLED if path.exists() else StartupState.DISABLED
    status = (service or _service()).status()
    if status == _ENABLED:
        return StartupState.ENABLED
    if status == _REQUIRES_APPROVAL:
        return StartupState.NEEDS_APPROVAL
    return StartupState.DISABLED


def set_login_item(enable, service=None):
    """Register or unregister the running app bundle; return the new state."""
    service = service or _service()
    if enable:
        done, error = service.registerAndReturnError_(None)
    else:
        done, error = service.unregisterAndReturnError_(None)
    current = state(service)
    # Registering an item the user has blocked reports an error, but the item
    # is only waiting for approval.
    if not done and current != StartupState.NEEDS_APPROVAL:
        logging.error("Login item change failed: %s", error)
    return current


def migrate_launch_agent(service=None, plist_path=None):
    """Replace the LaunchAgent of an older UDM with a login item, once.

    The property list is kept until the login item works, so UDM still opens at
    login while the user has yet to approve it.
    """
    path = plist_path or launch_agent_path()
    if launches_app_bundle(path) and set_login_item(True, service) == StartupState.ENABLED:
        remove_launch_agent(path)


def launches_app_bundle(plist_path):
    """Return whether the LaunchAgent starts an app rather than a source run."""
    try:
        arguments = plistlib.loads(plist_path.read_bytes())["ProgramArguments"]
        return ".app/Contents/MacOS/" in arguments[0]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def remove_launch_agent(plist_path=None):
    """Remove an older UDM's LaunchAgent, leaving one for a source run."""
    path = plist_path or launch_agent_path()
    if not launches_app_bundle(path):
        return
    try:
        path.unlink()
    except OSError as error:
        logging.error("Failed to remove the old startup plist: %s", error)


def open_login_settings():
    """Open the Login Items pane of System Settings."""
    _service_class().openSystemSettingsLoginItems()


def launch_agent_content(executable, script_path):
    """Return the property list that launches UDM at login."""
    return plistlib.dumps(
        {
            "Label": STARTUP_LABEL,
            "ProgramArguments": [executable, *([script_path] if script_path else [])],
            "RunAtLoad": True,
        },
        fmt=plistlib.FMT_XML,
        sort_keys=False,
    )


def sync_launch_agent(enable, executable, script_path, plist_path=None):
    """Write or remove the LaunchAgent, leaving a matching file untouched."""
    plist_path = plist_path or launch_agent_path()
    try:
        if not enable:
            plist_path.unlink(missing_ok=True)
            return
        desired = launch_agent_content(executable, script_path)
        if plist_path.exists() and plist_path.read_bytes() == desired:
            return
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        plist_path.write_bytes(desired)
    except OSError as error:
        logging.error("Failed to reconcile startup plist: %s", error)


def _service_class():
    # Imported lazily: the framework binding is only installed on macOS.
    from ServiceManagement import SMAppService

    return SMAppService


def _service():
    return _service_class().mainAppService()
