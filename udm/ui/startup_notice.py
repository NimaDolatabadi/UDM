"""Tell the user when the system did not accept a startup change."""

from PyQt6.QtWidgets import QMessageBox

from udm.startup_macos import open_login_settings
from udm.startup_state import StartupState


def report_startup_change(parent, requested, state):
    """Explain a startup change that is blocked or failed; otherwise stay quiet."""
    if requested and state == StartupState.NEEDS_APPROVAL:
        answer = QMessageBox.question(
            parent,
            "Allow UDM to Open at Login",
            "macOS is blocking UDM from opening at login. Allow it in "
            "System Settings > General > Login Items.\n\nOpen System Settings now?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            open_login_settings()
    elif requested != (state != StartupState.DISABLED):
        QMessageBox.warning(
            parent,
            "Startup Setting Not Changed",
            "The system did not accept the change. Details are in the UDM log.",
        )
