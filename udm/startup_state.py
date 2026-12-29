"""States an operating system can report for UDM's startup entry."""

from enum import Enum


class StartupState(Enum):
    """Whether UDM opens at login, according to the operating system."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    # Registered, but the user must allow it in the system settings.
    NEEDS_APPROVAL = "needs_approval"
