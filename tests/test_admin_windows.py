"""Installer identity, isolated normal launch, and the real Hub's unchanged console boundary."""

from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

from admin_windows import launcher
from .test_devices import DeviceBase

ROOT = Path(__file__).resolve().parents[1]


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = temp.name
        self.program = Path(self.tmp) / "Program Files (trusted)"
        self.program_x86 = Path(self.tmp) / "Program Files (x86)"
        self.local = Path(self.tmp) / "Local Data"

    def browser(self, index, root=None):
        browser, parts = launcher.BROWSERS[index]
        exe = (root or self.program).joinpath(*parts)
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.touch()
        return browser, exe

    def test_edge_preferred_and_chrome_available_when_edge_is_not(self):
        chrome = self.browser(1)
        self.assertEqual(launcher.find_browser([self.program, self.program_x86]), chrome)
        edge = self.browser(0, self.program_x86)
        self.assertEqual(launcher.find_browser([None, self.program, self.program_x86]), edge)

    def test_discovery_does_not_search_path_current_directory_or_user_files(self):
        self.browser(0, self.local)
        self.browser(1, self.local)
        with mock.patch.dict("os.environ", {"PATH": str(self.local), "ProgramFiles": str(self.local)}):
            self.assertIsNone(launcher.find_browser([None, Path("."), self.program, self.program_x86]))

    def test_browser_command_only_opens_canonical_https_room_in_distinct_normal_profile(self):
        edge_name, edge_exe = self.browser(0)
        chrome_name, chrome_exe = self.browser(1)
        edge = launcher.launch_command(edge_name, edge_exe, self.local)
        chrome = launcher.launch_command(chrome_name, chrome_exe, self.local)
        for args, exe, name in ((edge, edge_exe, edge_name), (chrome, chrome_exe, chrome_name)):
            self.assertEqual(args, [
                str(exe), "--app=https://hub.ictconnect.org/admin",
                "--user-data-dir=" + str(self.local / "Swangz Control Room" / "Browser" / name),
                "--no-first-run", "--no-default-browser-check",
            ])
        self.assertNotEqual(edge[2], chrome[2])
        self.assertFalse(self.local.exists())

    def test_actual_entrypoint_uses_no_shell_or_untrusted_command_line_override(self):
        browser, exe = self.browser(0)
        folders = {launcher.CSIDL_LOCAL_APPDATA: self.local, launcher.CSIDL_PROGRAM_FILES: self.program,
                   launcher.CSIDL_PROGRAM_FILES_X86: self.program_x86}
        with (mock.patch.object(launcher.sys, "platform", "win32"),
              mock.patch.object(launcher, "windows_folder", side_effect=folders.get),
              mock.patch.object(launcher.subprocess, "Popen") as spawn):
            self.assertEqual(launcher.main(["https://other.example/admin"]), 2)
            self.assertEqual(launcher.main(["--verify-install"]), 0)
            spawn.assert_not_called()
            self.assertEqual(launcher.main([]), 0)
            spawn.assert_called_once_with(launcher.launch_command(browser, exe, self.local),
                                          executable=str(exe), cwd=exe.parent, shell=False)

    def test_unavailable_browser_has_no_default_browser_or_staff_profile_fallback(self):
        with (mock.patch.object(launcher.sys, "platform", "win32"),
              mock.patch.object(launcher, "windows_folder", return_value=self.local),
              mock.patch.object(launcher, "show_error") as notice,
              mock.patch.object(launcher.subprocess, "Popen") as spawn):
            self.assertEqual(launcher.main(["--verify-install"]), 1)
            notice.assert_not_called()
            self.assertEqual(launcher.main([]), 1)
            notice.assert_called_once()
            spawn.assert_not_called()

    def test_installer_is_per_user_and_does_not_clean_staff_or_browser_profile(self):
        config = (ROOT / "admin_windows/control-room.iss").read_text()
        workstation = [(ROOT / name).read_text() for name in
                       ("packaging/windows/swangz.iss", "packaging/windows/swangz-company.iss")]
        setup = dict(line.split("=", 1) for line in config.split("[Setup]", 1)[1].split("[Languages]", 1)[0].splitlines()
                     if "=" in line)
        for existing in workstation:
            self.assertNotIn(setup["AppId"], existing)
        self.assertEqual(setup["PrivilegesRequired"], "lowest")
        self.assertEqual(setup["DefaultDirName"], r"{localappdata}\Programs\Swangz Control Room")
        self.assertIn("AppUserModelID: \"SwangzAvenue.ControlRoom\"", config)
        self.assertIn(r"{userprograms}\Swangz Control Room", config)
        self.assertNotIn("[UninstallDelete]", config)
        self.assertNotIn("[Registry]", config)
        self.assertNotIn("taskkill", config)
        self.assertNotIn("startup", config)
        ico = (ROOT / "admin_windows/control-room.ico").read_bytes()
        self.assertEqual(ico[:4], b"\0\0\1\0")
        count, = struct.unpack_from("<H", ico, 4)
        actual = {ico[6 + 16*i] or 256 for i in range(count)}
        self.assertTrue({16, 32, 48, 256} <= actual)


class ConsoleAuthorityTests(DeviceBase):
    def test_launcher_target_is_the_same_admin_ui_not_a_staff_view(self):
        target = "/" + launcher.ADMIN_URL.rsplit("/", 1)[1]
        status, _, html = self.rig.request("GET", target)
        self.assertEqual(status, 200)
        self.assertIn(b"Swangz AI Hub", html)
        self.assertIn(b"/static/admin.js", html)
        self.assertIn(b"/static/admin-monitor.js", html)

    def test_monitoring_reads_only_with_console_session_not_staff_device_or_cookie(self):
        for path in ("/admin/api/workstations", "/admin/api/timeline"):
            for extra in ({}, {"cookie": self.person_cookie}, {"authorization": "Bearer " + self.rig.key}):
                with self.subTest(path=path, kind=tuple(extra)):
                    status, _, _ = self.rig.request("GET", path, None, {"x-gateway-admin": "1", **extra})
                    self.assertEqual(status, 401)
        for role in ("owner", "viewer"):
            self.assertEqual(self.rig.api("GET", "/workstations", who=role)[0], 200)
            self.assertEqual(self.rig.api("GET", "/timeline", who=role)[0], 200)

    def test_console_viewer_cannot_change_workstation(self):
        device = self.enrol()["device_id"]
        status, _ = self.rig.api("POST", f"/devices/{device}/workspace",
                                 {"action": "suspend", "reason": "fixture"}, who="viewer")
        self.assertEqual(status, 403)
