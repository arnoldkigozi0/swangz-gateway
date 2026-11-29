"""Windows entry point for the existing Swangz Control Room, not a second admin client."""

import ctypes
from pathlib import Path
import subprocess
import sys

TITLE = "Swangz Control Room"
ADMIN_URL = "https://hub.ictconnect.org/admin"
CSIDL_PROGRAM_FILES = 0x0026
CSIDL_PROGRAM_FILES_X86 = 0x002A
CSIDL_LOCAL_APPDATA = 0x001C
BROWSERS = (
    ("Edge", ("Microsoft", "Edge", "Application", "msedge.exe")),
    ("Chrome", ("Google", "Chrome", "Application", "chrome.exe")),
)


def windows_folder(kind):
    # Use Windows' known folders rather than environment variables, PATH, the
    # current directory, an arbitrary app path, or arguments from a shortcut.
    result = ctypes.create_unicode_buffer(260)  # SHGetFolderPathW requires MAX_PATH.
    if ctypes.windll.shell32.SHGetFolderPathW(None, kind, None, 0, result) != 0:
        return None
    folder = Path(result.value)
    return folder if folder.is_absolute() else None


def find_browser(program_folders):
    for browser, parts in BROWSERS:
        for root in dict.fromkeys(program_folders):
            if root is None or not root.is_absolute():
                continue
            exe = root.joinpath(*parts)
            if exe.is_file():
                return browser, exe
    return None


def launch_command(browser, exe, local_data):
    profile = local_data / TITLE / "Browser" / browser
    return [
        str(exe),
        "--app=" + ADMIN_URL,
        "--user-data-dir=" + str(profile),
        "--no-first-run",
        "--no-default-browser-check",
    ]


def show_error(message):
    ctypes.windll.user32.MessageBoxW(None, message, TITLE, 0x10)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # This installer smoke check resolves the same trusted browser and OS
    # folders as a normal launch but never creates a profile or opens a site.
    verify = argv == ["--verify-install"]
    if sys.platform != "win32" or (argv and not verify):
        return 2

    data = windows_folder(CSIDL_LOCAL_APPDATA)
    found = find_browser([windows_folder(CSIDL_PROGRAM_FILES), windows_folder(CSIDL_PROGRAM_FILES_X86)])
    if not data or not found:
        if not verify:
            show_error(
                "Swangz Control Room could not find Microsoft Edge or Google Chrome in Windows' "
                "Program Files folders, or could not locate your local Windows profile. Ask IT "
                "to check your Windows account and install an approved browser for this computer."
            )
        return 1
    if verify:
        return 0

    browser, exe = found
    try:
        # The native browser keeps its normal sandbox, TLS and sign-in flows.
        # No credentials, staff enrollment, custom HTTP or loopback server.
        subprocess.Popen(launch_command(browser, exe, data), executable=str(exe), cwd=exe.parent, shell=False)
    except OSError:
        show_error("The browser did not open. Try again, or ask Swangz IT to check the approved browser.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
