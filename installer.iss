#ifndef Variant
#define Variant "CLEAN"
#endif
[Setup]
AppId=SKLAD-{#Variant}
AppName=SKLAD {#Variant}
AppVersion=0.9.0
AppVerName=SKLAD 0.9-dev {#Variant}
DefaultDirName={localappdata}\Programs\SKLAD-{#Variant}
PrivilegesRequired=lowest
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=SKLAD-0.9-dev-{#Variant}-Windows-Setup
UninstallDisplayIcon={app}\SKLAD-{#Variant}.exe
[Files]
Source: "release\SKLAD-{#Variant}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userdesktop}\SKLAD {#Variant}"; Filename: "{app}\SKLAD-{#Variant}.exe"
Name: "{userprograms}\SKLAD {#Variant}"; Filename: "{app}\SKLAD-{#Variant}.exe"
; User data is outside {app}; deliberately no UninstallDelete entry.
