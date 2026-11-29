# Swangz Control Room for Windows

This separate installation opens **the existing web Control Room** at
[hub.ictconnect.org/admin](https://hub.ictconnect.org/admin). It shows the same monitoring,
Workstations, audit, and other pages as the website. It does not copy or redesign them.
An Internet connection, a Windows 10/11 x64-compatible computer, and a current Microsoft Edge
(preferred) or Google Chrome installed in Windows' Program Files are required.

## Install and open

1. From the internal Windows build artifact, download the setup executable and its matching
   SHA-256 file. Compare the file hash with `Get-FileHash -Algorithm SHA256 .\<setup-file>`.
   The internal build is unsigned. Use only a copy from the verified repository build. Do not bypass
   an organizational block; ask Swangz IT for an approved package.
2. Run setup as your usual Windows user. It installs separately from staff Workstation and adds
   **Swangz Control Room** to the Start menu; a desktop shortcut is optional.
3. Open **Swangz Control Room** and sign in with your already authorized admin account on the
   existing Hub page. The usual sign-in and any required MFA still apply. Installing this app
   does not grant an admin role, and a staff sign-in or device key cannot unlock the console.
   Monitoring, the roles that can read it, and the actions each role can take remain server-enforced.

The window uses the normal browser engine, dedicated to the Control Room. Its profile is not the
staff Workstation Chrome profile, and switching between Edge and Chrome requires signing in again.
The app does not receive credentials or cookies; the browser keeps its own session. Don't turn
on personal browser synchronization in this profile. No browser features or security checks are
disabled to make sign-in work.

## Sign out and uninstall

Use **Sign out** in the Control Room before leaving or uninstalling on a shared Windows account.
Uninstall **Swangz Control Room** via **Settings → Apps → Installed apps**. This removes the
launcher, its shortcuts and its uninstall entry, not the staff app or any browser installation.
The dedicated browser's data stays in `%LOCALAPPDATA%\Swangz Control Room\Browser` so a reinstall
doesn't unexpectedly erase it. To remove that local profile explicitly as well, sign out,
close the Control Room window, then delete only that folder. If this computer is lost, revoke
the relevant admin access or session using your established server-side procedure.

## Internal Windows build and acceptance

The separate **Admin Control Room (Windows internal test)** workflow builds an unsigned setup
and its SHA-256 sidecar. Its artifact is not a published release. For a new, same-repository
feature branch, open a review PR to trigger the check; manual dispatch becomes available when
the workflow exists on the default branch. The CI test installs the setup on the Windows runner,
verifies the actual Start-menu target and installed launcher's non-interactive check, and
uninstalls it. It never signs into the live Hub. The fixture tests check that the canonical admin
route serves the existing dashboard, and that staff sessions and device keys cannot read admin
monitoring; the viewer can read but cannot change workstation controls.

Before approving broader distribution, test a real Windows machine: verify the installed name,
app window and icons; sign in via the normal Hub flow and confirm Workstations and Activity open;
confirm a staff-only account is refused and an authorized viewer cannot make owner changes.
Verify that staff Workstation continues to work before and after uninstalling the separate app.
No production deployment, role grant, provider change, or signing is part of this package.

`control-room.svg` is the source artwork; `control-room.ico` bundles 16, 24, 32, 48, 64, 128,
and 256 px sizes so both setup and the launcher retain the branded mark.

Local source verification for this change: 33 launcher and Workstations tests ran successfully,
with one expected schema-version skip. The browser regression was attempted but this Linux
executor has a Chromium wrapper without a runnable browser binary. Windows packaging and a real
admin sign-in remain to be verified.
