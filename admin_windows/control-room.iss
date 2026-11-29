; Per-Windows-user installer. It never enrolls a staff device or grants a console role.
#ifndef AppVersion
  #error Pass /DAppVersion=<version>
#endif
#ifndef SourceFolder
  #define SourceFolder "..\dist-admin\Swangz Control Room"
#endif
#ifndef OutputDir
  #define OutputDir "..\artifacts-admin"
#endif

[Setup]
AppId={{96cfaf50-9f70-4e06-a9e2-1745391ae4a7}
AppName=Swangz Control Room
AppVersion={#AppVersion}
AppVerName=Swangz Control Room {#AppVersion}
AppPublisher=Swangz Avenue
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Swangz Control Room desktop installer (UNSIGNED)
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Swangz Control Room
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=no
UninstallDisplayName=Swangz Control Room
UninstallDisplayIcon={app}\Swangz Control Room.exe
OutputDir={#OutputDir}
OutputBaseFilename=Swangz-Control-Room-Setup-{#AppVersion}-UNSIGNED
SetupIconFile=control-room.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=no
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "{#SourceFolder}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Swangz Control Room"; Filename: "{app}\Swangz Control Room.exe"; WorkingDir: "{app}"; AppUserModelID: "SwangzAvenue.ControlRoom"
Name: "{userdesktop}\Swangz Control Room"; Filename: "{app}\Swangz Control Room.exe"; WorkingDir: "{app}"; AppUserModelID: "SwangzAvenue.ControlRoom"; Tasks: desktopicon

[Run]
Filename: "{app}\Swangz Control Room.exe"; Description: "Open Swangz Control Room"; Flags: postinstall nowait skipifsilent unchecked
