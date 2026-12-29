"""Tests for the macOS login item, Linux autostart, and their dispatch."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from udm import startup, startup_linux, startup_macos
from udm.startup_state import StartupState


class FakeService:
    """Stand in for ``SMAppService`` with a scripted registration result."""

    def __init__(self, status=0, status_after=1, succeeds=True):
        self.current, self.after, self.succeeds = status, status_after, succeeds
        self.calls = []

    def status(self):
        return self.current

    def registerAndReturnError_(self, _error):
        self.calls.append("register")
        self.current = self.after
        return self.succeeds, None if self.succeeds else "denied"

    def unregisterAndReturnError_(self, _error):
        self.calls.append("unregister")
        self.current = 0
        return True, None


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)


class MacLoginItemTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.plist = self.root / "com.udm.manager.plist"
        bundled = patch.object(startup_macos, "uses_login_item", return_value=True)
        bundled.start()
        self.addCleanup(bundled.stop)

    def write_agent(self, executable="/Applications/UDM.app/Contents/MacOS/UDM"):
        self.plist.write_bytes(startup_macos.launch_agent_content(executable, None))

    def test_agent_stays_until_the_login_item_is_approved(self):
        self.write_agent()
        startup_macos.migrate_launch_agent(
            FakeService(status_after=2, succeeds=False), self.plist
        )
        self.assertTrue(self.plist.exists())
        startup_macos.remove_launch_agent(self.plist)
        self.assertFalse(self.plist.exists())

    def test_agent_of_a_source_run_is_left_alone(self):
        self.write_agent("/usr/bin/python3")
        service = FakeService()
        startup_macos.migrate_launch_agent(service, self.plist)
        startup_macos.remove_launch_agent(self.plist)
        self.assertTrue(self.plist.exists())
        self.assertEqual(service.calls, [])

    def test_register_and_unregister_report_the_system_state(self):
        service = FakeService()
        self.assertEqual(startup_macos.set_login_item(True, service), StartupState.ENABLED)
        self.assertEqual(startup_macos.set_login_item(False, service), StartupState.DISABLED)

    def test_blocked_item_reports_that_it_needs_approval(self):
        service = FakeService(status_after=2, succeeds=False)
        self.assertEqual(
            startup_macos.set_login_item(True, service), StartupState.NEEDS_APPROVAL
        )

    def test_migration_replaces_the_launch_agent_once(self):
        self.write_agent()
        service = FakeService()
        startup_macos.migrate_launch_agent(service, self.plist)
        startup_macos.migrate_launch_agent(service, self.plist)
        self.assertFalse(self.plist.exists())
        self.assertEqual(service.calls, ["register"])

    def test_failed_migration_keeps_the_launch_agent(self):
        self.write_agent()
        with self.assertLogs(level="ERROR"):
            startup_macos.migrate_launch_agent(
                FakeService(status_after=0, succeeds=False), self.plist
            )
        self.assertTrue(self.plist.exists())


class LinuxAutostartTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.entry = self.root / "autostart" / "udm.desktop"

    def test_enable_then_disable(self):
        state = startup_linux.set_autostart(True, ["/opt/udm/UDM"], self.entry)
        self.assertEqual(state, StartupState.ENABLED)
        self.assertIn('Exec="/opt/udm/UDM"\n', self.entry.read_text())
        state = startup_linux.set_autostart(False, ["/opt/udm/UDM"], self.entry)
        self.assertEqual(state, StartupState.DISABLED)
        self.assertFalse(self.entry.exists())

    def test_exec_arguments_are_escaped(self):
        self.assertEqual(startup_linux.quote_exec_argument("/a b/100%"), '"/a b/100%%"')
        self.assertEqual(startup_linux.quote_exec_argument('a"$b'), '"a\\\\"\\\\$b"')

    def test_refresh_updates_a_moved_app_but_respects_the_user(self):
        startup_linux.refresh_command(["/new"], self.entry)
        self.assertFalse(self.entry.exists())
        startup_linux.set_autostart(True, ["/old"], self.entry)
        startup_linux.refresh_command(["/new"], self.entry)
        self.assertIn('Exec="/new"', self.entry.read_text())
        for switch in ("Hidden=true", "X-GNOME-Autostart-enabled=false"):
            disabled = startup_linux.entry_content(["/old"]) + switch + "\n"
            self.entry.write_text(disabled)
            startup_linux.refresh_command(["/new"], self.entry)
            self.assertEqual(self.entry.read_text(), disabled)
            self.assertEqual(startup_linux.state(self.entry), StartupState.DISABLED)


class DispatchTests(unittest.TestCase):
    def test_launch_never_registers_a_login_item_the_user_removed(self):
        with (
            patch.object(startup, "platform_key", return_value="darwin"),
            patch.object(startup_macos, "uses_login_item", return_value=True),
            patch.object(startup_macos, "migrate_launch_agent") as migrate,
            patch.object(startup_macos, "set_login_item") as register,
        ):
            startup.sync_system_startup(True)
        migrate.assert_called_once_with()
        register.assert_not_called()

    def test_linux_launch_only_refreshes(self):
        with (
            patch.object(startup, "platform_key", return_value="linux"),
            patch.object(startup_linux, "refresh_command") as refresh,
            patch.object(startup_linux, "set_autostart") as write,
        ):
            startup.sync_system_startup(True)
        refresh.assert_called_once()
        write.assert_not_called()
