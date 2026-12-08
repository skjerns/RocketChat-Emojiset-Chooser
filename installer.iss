; Inno Setup script: installs an emoji font of your choice for the current user,
; so Rocket.Chat (>= 8.7) shows that emoji style instead of Windows' emojis.
; No administrator rights needed, no system files are touched.
; Uninstall via Settings > Apps ("Rocket.Chat Emojiset Chooser").

#define AppName "Rocket.Chat Emojiset Chooser"
#define AppVersion "1.2.2"
#define FontName "Apple Color Emoji"
#include "build\fonts\packinfo.iss"

[Setup]
AppId={{6C1C3E0B-6E43-4E5B-9C0A-0E2B8E5C7A41}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=RocketChat-Emojiset-Chooser
AppPublisherURL=https://github.com/skjerns/RocketChat-Emojiset-Chooser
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
DisableReadyPage=yes
InfoBeforeFile=README_install.txt
OutputDir=dist
OutputBaseFilename=RocketChat-Emojiset-Chooser-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#AppName}
MinVersion=10.0.17763
WizardSizePercent=110,120

[InstallDelete]
; switching styles: remove the previously installed pack
Type: files; Name: "{autofonts}\RocketChatOldEmojis-emojione.ttf"; Check: not IsPack('emojione')
Type: files; Name: "{autofonts}\RocketChatOldEmojis-twemoji.ttf";  Check: not IsPack('twemoji')
Type: files; Name: "{autofonts}\RocketChatOldEmojis-noto.ttf";     Check: not IsPack('noto')
Type: files; Name: "{autofonts}\RocketChatOldEmojis-openmoji.ttf"; Check: not IsPack('openmoji')

[Files]
Source: "build\fonts\emojione.ttf"; DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-emojione.ttf"; FontInstall: "{#FontName}"; Check: IsPack('emojione'); Flags: ignoreversion
Source: "build\fonts\twemoji.ttf";  DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-twemoji.ttf";  FontInstall: "{#FontName}"; Check: IsPack('twemoji');  Flags: ignoreversion
Source: "build\fonts\noto.ttf";     DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-noto.ttf";     FontInstall: "{#FontName}"; Check: IsPack('noto');     Flags: ignoreversion
Source: "build\fonts\openmoji.ttf"; DestDir: "{autofonts}"; DestName: "RocketChatOldEmojis-openmoji.ttf"; FontInstall: "{#FontName}"; Check: IsPack('openmoji'); Flags: ignoreversion
Source: "README_install.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\fonts\*.bmp"; Flags: dontcopy

[Run]
Filename: "{localappdata}\Programs\Rocket.Chat\Rocket.Chat.exe"; Description: "Start Rocket.Chat now"; Flags: postinstall nowait skipifsilent; Check: RocketChatInstalled

[Code]
const
  PackCount = 4;
var
  PackPage: TWizardPage;
  PackRadio: array[0..3] of TNewRadioButton;
  PackKeys: array[0..3] of String;
  Preview: TBitmapImage;
  PreviewLabel: TNewStaticText;
  PackInfo: array[0..3] of TNewStaticText;

function SelectedPack(): String;
var
  i: Integer;
begin
  Result := 'emojione';
  if PackPage = nil then exit;
  for i := 0 to PackCount - 1 do
    if PackRadio[i].Checked then
      Result := PackKeys[i];
end;

function IsPack(Key: String): Boolean;
begin
  Result := SelectedPack() = Key;
end;

procedure ShowPreview(Sender: TObject);
begin
  Preview.Bitmap.LoadFromFile(ExpandConstant('{tmp}\') + SelectedPack() + '.bmp');
end;

procedure InitializeWizard();
var
  i, Y: Integer;
  Captions, Infos: array[0..3] of String;
begin
  Infos[0] := '{#Info_emojione}';
  Infos[1] := '{#Info_twemoji}';
  Infos[2] := '{#Info_noto}';
  Infos[3] := '{#Info_openmoji}';
  PackKeys[0] := 'emojione'; Captions[0] := 'EmojiOne  -  the classic Rocket.Chat emojis (before 8.7)';
  PackKeys[1] := 'twemoji';  Captions[1] := 'Twemoji  -  Twitter / Discord style';
  PackKeys[2] := 'noto';     Captions[2] := 'Noto Color Emoji  -  Google / Android style';
  PackKeys[3] := 'openmoji'; Captions[3] := 'OpenMoji  -  open-source line-art style';

  PackPage := CreateCustomPage(wpInfoBefore, 'Choose an emoji style',
    'Rocket.Chat will show emojis in this style. Run the setup again any time to switch.');

  Y := 0;
  for i := 0 to PackCount - 1 do
  begin
    ExtractTemporaryFile(PackKeys[i] + '.bmp');
    PackRadio[i] := TNewRadioButton.Create(PackPage);
    PackRadio[i].Parent := PackPage.Surface;
    PackRadio[i].Caption := Captions[i];
    PackRadio[i].Top := Y;
    PackRadio[i].Width := PackPage.SurfaceWidth;
    PackRadio[i].Height := ScaleY(20);
    PackRadio[i].OnClick := @ShowPreview;
    PackInfo[i] := TNewStaticText.Create(PackPage);
    PackInfo[i].Parent := PackPage.Surface;
    PackInfo[i].Caption := Infos[i];
    PackInfo[i].Left := ScaleX(18);
    PackInfo[i].Top := Y + ScaleY(18);
    PackInfo[i].Font.Color := clGray;
    Y := Y + ScaleY(38);
  end;

  PreviewLabel := TNewStaticText.Create(PackPage);
  PreviewLabel.Parent := PackPage.Surface;
  PreviewLabel.Caption := 'Preview:';
  PreviewLabel.Top := Y + ScaleY(2);

  Preview := TBitmapImage.Create(PackPage);
  Preview.Parent := PackPage.Surface;
  Preview.Top := PreviewLabel.Top + PreviewLabel.Height + ScaleY(6);
  Preview.Width := ScaleX(414);
  Preview.Height := ScaleY(40);
  Preview.Stretch := True;
  { select the default only now: it fires OnClick, which needs Preview }
  PackRadio[0].Checked := True;
  ShowPreview(nil);
end;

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
