; NBI Watcher installer wizard (Inno Setup 6). Built by installer\build_windows.bat or by GitHub Actions.
#define MyAppName "NBI Watcher"
#define MyAppPublisher "Nebula Industries"
#ifndef MyAppVersion
  #define MyAppVersion "2.0.0"
#endif
#define MyAppExe "NBI-Watcher.exe"
#define MyAppId "5E0B4F7C-3D2A-4C61-9B87-6A1E2D9F4C30"

[Setup]
; Same AppId in every version => a new Setup finds the old install and updates it in place
AppId={{{#MyAppId}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
SourceDir=..
DefaultDirName={autopf}\Nebula Industries\{#MyAppName}
DefaultGroupName=Nebula Industries
DisableProgramGroupPage=yes
DisableDirPage=no
UsePreviousAppDir=yes
UsePreviousTasks=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist_installer
OutputBaseFilename=NBI-Watcher-Setup
SetupIconFile=assets\nbi.ico
UninstallDisplayIcon={app}\{#MyAppExe}
WizardImageFile=installer\wizard_large.bmp
WizardSmallImageFile=installer\wizard_small.bmp
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[CustomMessages]
spanish.PrevFound=Se detectó una versión anterior (%1). Se actualizará conservando tu configuración.
english.PrevFound=A previous version (%1) was detected. It will be updated and your settings kept.
french.PrevFound=Une version précédente (%1) a été détectée. Elle sera mise à jour et vos paramètres conservés.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; wipe old program files first so an update never leaves stale files (settings live in %APPDATA%)
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\NBI-Watcher\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Nebula Industries\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
; normal install: offer to launch;  silent auto-update: relaunch automatically
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#MyAppExe}"; Flags: nowait skipifnotsilent

[Code]
function PreviousVersion(): String;
var
  key, v: String;
begin
  Result := '';
  key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{' + '{#MyAppId}' + '}_is1';
  if RegQueryStringValue(HKCU, key, 'DisplayVersion', v) then
    Result := v
  else if RegQueryStringValue(HKLM, key, 'DisplayVersion', v) then
    Result := v;
end;

procedure InitializeWizard();
var
  pv: String;
begin
  pv := PreviousVersion();
  if pv <> '' then
    WizardForm.WelcomeLabel2.Caption := WizardForm.WelcomeLabel2.Caption + #13#10#13#10 +
      FmtMessage(CustomMessage('PrevFound'), [pv]);
end;
