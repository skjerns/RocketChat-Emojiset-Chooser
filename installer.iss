; Inno Setup script: lets the user pick an emoji style for Rocket.Chat and
; installs it as a font for the current user.
;
; Vector styles (Twemoji, Noto, OpenMoji; open licenses) are included as
; ready fonts. For the image-based styles (Apple, EmojiOne) the installer
; contains no artwork: it downloads the official image package (pinned
; version, SHA-256 checked) and the bundled EmojiFontBuilder.exe (source:
; converter/EmojiFontBuilder.cs) turns it into a font on this PC.
; No administrator rights needed, no system files touched.
;
; Silent install, e.g. for IT:  Setup.exe /VERYSILENT /PACK=apple
; Uninstall via Settings > Apps ("Rocket.Chat Emojiset Chooser").

#define AppName "Rocket.Chat Emojiset Chooser"
#define AppVersion "2.1.1"
#define FontName "Apple Color Emoji"
#include "build\packs\packinfo.iss"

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
WizardSizePercent=110,130
UninstallDisplayName={#AppName}
MinVersion=10.0.17763

[InstallDelete]
; fonts from earlier installs (switching styles / older versions)
Type: files; Name: "{autofonts}\RocketChatEmojiset-*.ttf"
Type: files; Name: "{autofonts}\RocketChatOldEmojis-*.ttf"

[Files]
; used during setup only
Source: "build\EmojiFontBuilder.exe"; Flags: dontcopy
Source: "build\packs\*.ttf"; Flags: dontcopy
Source: "build\packs\*.txt"; Flags: dontcopy
Source: "build\packs\*.bmp"; Flags: dontcopy
; the font built on this PC by EmojiFontBuilder.exe
Source: "{tmp}\RocketChatEmojiset.ttf"; DestDir: "{autofonts}"; DestName: "{code:FontFileName}"; FontInstall: "{#FontName}"; Flags: external ignoreversion
Source: "README_install.txt"; DestDir: "{app}"; Flags: ignoreversion

[Run]
Filename: "{localappdata}\Programs\Rocket.Chat\Rocket.Chat.exe"; Description: "Start Rocket.Chat now"; Flags: postinstall nowait skipifsilent; Check: RocketChatInstalled

[Code]
const
  PackCount = 5;
var
  PackPage: TWizardPage;
  PackRadio: array[0..4] of TNewRadioButton;
  PackKeys: array[0..4] of String;
  PackInfo: array[0..4] of TNewStaticText;
  Preview: TBitmapImage;
  PreviewLabel: TNewStaticText;
  DownloadPage: TDownloadWizardPage;
  FontStamp: String;

function SelectedPack(): String;
var
  i: Integer;
begin
  if (PackPage = nil) or WizardSilent() then
  begin
    Result := Lowercase(ExpandConstant('{param:PACK|twemoji}'));
    exit;
  end;
  Result := 'emojione';
  for i := 0 to PackCount - 1 do
    if PackRadio[i].Checked then
      Result := PackKeys[i];
end;

{ unique file name per install, so a font that is still in use by a running
  program never has to be overwritten }
function FontFileName(Param: String): String;
begin
  if FontStamp = '' then
    FontStamp := GetDateTimeString('yyyymmddhhnnss', #0, #0);
  Result := 'RocketChatEmojiset-' + SelectedPack() + '-' + FontStamp + '.ttf';
end;

function PackUrl(Key: String): String;
begin
  case Key of
    'apple':    Result := '{#Url_apple}';
    'emojione': Result := '{#Url_emojione}';
    'twemoji':  Result := '{#Url_twemoji}';
    'noto':     Result := '{#Url_noto}';
    'openmoji': Result := '{#Url_openmoji}';
  else
    Result := '';
  end;
end;

function PackSha(Key: String): String;
begin
  case Key of
    'apple':    Result := '{#Sha_apple}';
    'emojione': Result := '{#Sha_emojione}';
    'twemoji':  Result := '{#Sha_twemoji}';
    'noto':     Result := '{#Sha_noto}';
    'openmoji': Result := '{#Sha_openmoji}';
  else
    Result := '';
  end;
end;

function PackExt(Key: String): String;
begin
  case Key of
    'apple':    Result := '{#Ext_apple}';
    'emojione': Result := '{#Ext_emojione}';
    'twemoji':  Result := '{#Ext_twemoji}';
    'noto':     Result := '{#Ext_noto}';
    'openmoji': Result := '{#Ext_openmoji}';
  else
    Result := '';
  end;
end;

function IsVectorPack(Key: String): Boolean;
begin
  Result := (Key = 'twemoji') or (Key = 'noto') or (Key = 'openmoji');
end;

procedure ShowPreview(Sender: TObject);
begin
  if IsVectorPack(SelectedPack()) then
    PreviewLabel.Caption := 'Preview (vector based, recommended):'
  else
    PreviewLabel.Caption := 'Preview (bitmap):';
  Preview.Bitmap.LoadFromFile(ExpandConstant('{tmp}\') + SelectedPack() + '.bmp');
end;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

{ Noto's vector font uses COLRv1 color glyphs, which Windows 10 cannot draw. }
function IsWindows11(): Boolean;
var
  V: TWindowsVersion;
begin
  GetWindowsVersionEx(V);
  Result := V.Build >= 22000;
end;

{ Put the font for the chosen pack into the temp folder: vector packs are
  inside this setup; image-based packs are downloaded and built here. }
function PrepareFont(): Boolean;
var
  Key, Archive, Tmp: String;
  ResultCode: Integer;
begin
  Result := False;
  Key := SelectedPack();
  Tmp := ExpandConstant('{tmp}\');
  if IsVectorPack(Key) then
  begin
    if (Key = 'noto') and not IsWindows11() then
    begin
      SuppressibleMsgBox('The Noto style needs Windows 11.', mbCriticalError, MB_OK, IDOK);
      exit;
    end;
    ExtractTemporaryFile(Key + '_v.ttf');
    Result := FileCopy(Tmp + Key + '_v.ttf', Tmp + 'RocketChatEmojiset.ttf', False);
    exit;
  end;
  if PackUrl(Key) = '' then
  begin
    SuppressibleMsgBox('Unknown emoji style: ' + Key, mbCriticalError, MB_OK, IDOK);
    exit;
  end;
  Archive := 'pack-' + Key + PackExt(Key);

  DownloadPage.Clear;
  DownloadPage.Add(PackUrl(Key), Archive, PackSha(Key));
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      if not DownloadPage.AbortedByUser then
        SuppressibleMsgBox('Downloading the emoji images failed:' + #13#10 + GetExceptionMessage,
                           mbCriticalError, MB_OK, IDOK);
      exit;
    end;

    DownloadPage.SetText('Building the emoji font...', 'This takes up to two minutes.');
    DownloadPage.ProgressBar.Style := npbstMarquee;
    ExtractTemporaryFile('EmojiFontBuilder.exe');
    ExtractTemporaryFile(Key + '.ttf');
    ExtractTemporaryFile(Key + '.txt');
    Log('Building font for pack ' + Key);
    if not Exec(Tmp + 'EmojiFontBuilder.exe',
                '"' + Tmp + Archive + '" "' + Tmp + Key + '.txt" "' + Tmp + Key + '.ttf" "' +
                Tmp + 'RocketChatEmojiset.ttf"',
                Tmp, SW_HIDE, ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
    begin
      SuppressibleMsgBox('Building the emoji font failed (code ' + IntToStr(ResultCode) + ').',
                         mbCriticalError, MB_OK, IDOK);
      exit;
    end;
    DeleteFile(Tmp + Archive);
    Result := True;
  finally
    DownloadPage.ProgressBar.Style := npbstNormal;
    DownloadPage.Hide;
  end;
end;

procedure InitializeWizard();
var
  i, Y: Integer;
  Captions, Infos: array[0..4] of String;
begin
  { vector styles first: they stay sharp at every size }
  PackKeys[0] := 'twemoji';  Captions[0] := 'Twemoji  -  Twitter / Discord style';
  PackKeys[1] := 'noto';     Captions[1] := 'Noto Color Emoji  -  Google / Android style';
  PackKeys[2] := 'openmoji'; Captions[2] := 'OpenMoji  -  open-source line-art style';
  PackKeys[3] := 'emojione'; Captions[3] := 'EmojiOne  -  the classic Rocket.Chat emojis (before 8.7)';
  PackKeys[4] := 'apple';    Captions[4] := 'Apple  -  iPhone / Mac style';
  Infos[0] := 'vector based (recommended)';
  Infos[1] := 'vector based (recommended)';
  Infos[2] := 'vector based (recommended)';
  Infos[3] := 'bitmap  |  {#Missing_emojione} emojis missing';
  Infos[4] := 'bitmap';

  DownloadPage := CreateDownloadPage('Getting the emoji images',
    'The chosen emoji style is downloaded from its official package and turned into a font.',
    @OnDownloadProgress);

  PackPage := CreateCustomPage(wpInfoBefore, 'Choose an emoji style',
    'Vector styles stay sharp at every size and zoom level. Image-based styles can look ' +
    'slightly blocky at some zoom levels. Run the setup again any time to switch.');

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
    Y := Y + ScaleY(36);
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
  if not IsWindows11() then
  begin
    PackRadio[1].Enabled := False;
    PackInfo[1].Caption := 'Needs Windows 11';
  end;
  PackRadio[0].Checked := True;
  ShowPreview(nil);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = PackPage.ID then
    Result := PrepareFont();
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

{ Silent installs never see the chooser page, so build the font here.
  Rocket.Chat (Chromium) reads the installed fonts only at startup, so it must
  be fully closed. Closing the window only hides it to the tray. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  if WizardSilent() and not FileExists(ExpandConstant('{tmp}\RocketChatEmojiset.ttf')) then
    if not PrepareFont() then
    begin
      Result := 'Could not get the emoji images.';
      exit;
    end;
  if RocketChatRunning() then
  begin
    if WizardSilent() or (MsgBox('Rocket.Chat is running. It has to be closed completely for the new emojis to show up.' + #13#10#13#10 +
              'Close Rocket.Chat now?', mbConfirmation, MB_YESNO) = IDYES) then
      Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM Rocket.Chat.exe /T /F', '', SW_HIDE, ewWaitUntilTerminated, ResultCode)
    else
      MsgBox('Please quit Rocket.Chat later (right-click the tray icon > Quit) and start it again.', mbInformation, MB_OK);
  end;
end;
