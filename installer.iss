#ifndef Variant
#define Variant "CLEAN"
#endif
[Setup]
AppId=SKLAD-{#Variant}{code:Suffix}
AppName=SKLAD {#Variant}
AppVersion=0.9.2
AppVerName=SKLAD 0.9.2 {#Variant}{code:Suffix}
WizardStyle=modern
SetupIconFile=build\icons\SKLAD.ico
DisableProgramGroupPage=yes
DisableDirPage=yes
UsePreviousAppDir=no
UsePreviousLanguage=no
UsePreviousPrivileges=no
DefaultDirName={localappdata}\Programs\SKLAD-{#Variant}{code:Suffix}
PrivilegesRequired=lowest
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=SKLAD-0.9.2-{#Variant}-Windows-Setup
UninstallDisplayIcon={app}\SKLAD-{#Variant}{code:Suffix}.exe
[Languages]
Name: "czech"; MessagesFile: "compiler:Languages\Czech.isl"
[Files]
Source: "release\SKLAD-{#Variant}\*"; Excludes: "SKLAD-{#Variant}.exe"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "release\SKLAD-{#Variant}\SKLAD-{#Variant}.exe"; DestDir: "{app}"; DestName: "SKLAD-{#Variant}{code:Suffix}.exe"; Flags: ignoreversion
[Icons]
Name: "{userdesktop}\SKLAD {#Variant}{code:Suffix}"; Filename: "{app}\SKLAD-{#Variant}{code:Suffix}.exe"
Name: "{userprograms}\SKLAD {#Variant}{code:Suffix}"; Filename: "{app}\SKLAD-{#Variant}{code:Suffix}.exe"
[Run]
Filename: "{app}\SKLAD-{#Variant}{code:Suffix}.exe"; WorkingDir: "{app}"; Flags: nowait skipifsilent
[Code]
var
  Extra: String;
  Transfer: Boolean;

function Suffix(Param: String): String;
begin
  Result := Extra;
end;

function InitializeSetup(): Boolean;
var
  Root: String;
  N, Answer: Integer;
begin
  Result := True;
#if Variant == "CLEAN"
  Root := ExpandConstant('{localappdata}\');
  if DirExists(Root+'SKLAD-data') or DirExists(Root+'Programs\SKLAD-CLEAN') then begin
    N := 1;
    repeat
      N := N+1;
      Extra := '-'+IntToStr(N);
    until not DirExists(Root+'SKLAD-data'+Extra) and not DirExists(Root+'Programs\SKLAD-CLEAN'+Extra);
    if FileExists(Root+'SKLAD-data\sklad.db') then begin
      Answer := SuppressibleMsgBox('Převzít data a účty z '+Root+'SKLAD-data\sklad.db do nové instalace SKLAD CLEAN'+Extra+'?'+#13#10+
        'Ano – vytvořit zálohu a převést kopii. Před pokračováním ukončete SKLAD.'+#13#10+
        'Ne – začít s prázdnou databází.'+#13#10+
        'Původní program i data zůstanou v obou případech zachované.', mbConfirmation, MB_YESNOCANCEL, IDNO);
      Result := Answer <> IDCANCEL;
      Transfer := Answer = IDYES;
    end;
  end;
#endif
end;

procedure CurStepChanged(Step: TSetupStep);
var
  Status: Integer;
begin
  if (Step = ssPostInstall) and Transfer then begin
    if not Exec(ExpandConstant('{app}\SKLAD-CLEAN'+Extra+'.exe'), '--copy-original', '', SW_HIDE, ewWaitUntilTerminated, Status)
       or (Status <> 0) then
      RaiseException('Převzetí dat selhalo. Původní databáze zůstala zachována. Ukončete SKLAD, ověřte volné místo a kompatibilitu databáze. Novou instalaci nepoužívejte bez ověření dat.');
  end;
end;
