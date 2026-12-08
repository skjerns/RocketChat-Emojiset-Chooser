; Inno Setup script: installs an emoji font of your choice for the current user,
; so Rocket.Chat (>= 8.7) shows that emoji style instead of Windows' emojis.
; No administrator rights needed, no system files are touched.
; Uninstall via Settings > Apps ("Rocket.Chat Old Emojis").

#define AppName "Rocket.Chat Old Emojis"
#define AppVersion "1.1.0"
#define FontName "Apple Color Emoji"

[Setup]
AppId={{6C1C3E0B-6E43-4E5B-9C0A-0E2B8E5C7A41}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=RocketChatOldEmojis
AppPublisherURL=https://github.com/
AppComments=Changes the emoji style in Rocket.Chat by installing an emoji font for the current user.
VersionInfoVersion={#AppVersion}
VersionInfoDescription={#AppName} Setup
VersionInfoProductName={#AppName}
; per-user install: no UAC prompt, fonts go to %LOCALAPPDATA%\Microsoft\Windows\Fonts
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\RocketChatOldEmojis
DisableDirPage=yes
DisableProgramGroupPage=yes
InfoBeforeFile=README_install.txt
OutputDir=dist
OutputBaseFilename=RocketChatOldEmojis-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#AppName}
MinVersion=10.0.17763

[Types]
Name: "custom"; Description: "Emoji style"; Flags: iscustom

[Components]
Name: "emojione"; Description: "EmojiOne – the classic Rocket.Chat emojis (before 8.7)"; Flags: exclusive
Name: "twemoji";  Description: "Twemoji – Twitter / Discord style"; Flags: exclusive
Name: "noto";     Description: "Noto Color Emoji – Google / Android style"; Flags: exclusive
Name: "openmoji"; Description: "OpenMoji – open-source line-art style"; Flags: exclusive

[InstallDelete]
; switching styles: remove the previously installed pack
Type: files; Name: "{autofonts}\RocketChatOldEmojis-emojione.ttf"; Components: not emojione
Type: files; Name: "{autofonts}\RocketChatOldEmojis-twemoji.ttf";  Components: not twemoji
Type: files; Name: "{autofonts}\RocketChatOldEmojis-noto.ttf";     Components: not noto
Type: files; Name: "{autofonts}\RocketChatOldEmojis-openmoji.ttf"; Components: not openmoji

[Files]
Source: "build\fonts\emojione.ttf"; DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-emojione.ttf"; FontInstall: "{#FontName}"; Components: emojione; Flags: ignoreversion
Source: "build\fonts\twemoji.ttf";  DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-twemoji.ttf";  FontInstall: "{#FontName}"; Components: twemoji;  Flags: ignoreversion
Source: "build\fonts\noto.ttf";     DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-noto.ttf";     FontInstall: "{#FontName}"; Components: noto;     Flags: ignoreversion
Source: "build\fonts\openmoji.ttf"; DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-openmoji.ttf"; FontInstall: "{#FontName}"; Components: openmoji; Flags: ignoreversion
Source: "README_install.txt"; DestDir: "{app}"; Flags: ignoreversion

[Run]
Filename: "{localappdata}\Programs\Rocket.Chat\Rocket.Chat.exe"; Description: "Start Rocket.Chat now"; Flags: postinstall nowait skipifsilent; Check: RocketChatInstalled

[Code]
function RocketChatInstalled(): Boolean;
begin
  Result := FileExists(ExpandConstant('{localappdata}\Programs\Rocket.Chat\Rocket.Chat.exe'));
end;

function RocketChatRunning(): Boolean;
var
  Locator, Service, Procs: Variant;
begin
  Result := False;
  try
    Locator := CreateOleObject('WbemScripting.SWbemLocator');
    Service := Locator.ConnectServer('.', 'root\CIMV2');
    Procs := Service.ExecQuery('SELECT ProcessId FROM Win32_Process WHERE Name = ''Rocket.Chat.exe''');
    Result := Procs.Count > 0;
  except
    Result := False;
  end;
end;

{ Rocket.Chat (Chromium) reads the installed fonts only at startup, so it must
  be fully closed. Closing the window only hides it to the tray. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  if RocketChatRunning() then
  begin
    if WizardSilent() or (MsgBox('Rocket.Chat is running. It has to be closed completely for the new emojis to show up.' + #13#10#13#10 +
              'Close Rocket.Chat now?', mbConfirmation, MB_YESNO) = IDYES) then
      Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM Rocket.Chat.exe /T /F', '', SW_HIDE, ewWaitUntilTerminated, ResultCode)
    else
      MsgBox('Please quit Rocket.Chat later (right-click the tray icon > Quit) and start it again.', mbInformation, MB_OK);
  end;
end;
