; Inno Setup script for MobTrazo (a derived product built on IngeTrazo).
;
; Builds a professional Windows installer: multilingual wizard, GPL license page,
; shortcuts, "Add or Remove Programs" entry and a clean uninstaller.
;
; Local build (needs Inno Setup 6+):
;     iscc /DMyAppVersion=0.1 installer\ingetrazo.iss
;
; CI build: see .github/workflows/build-windows.yml
;
; The AppId is a FIXED GUID — never change it between versions, or Windows
; treats every release as a different app and upgrades stop being clean. This
; GUID is NEW: MobTrazo installs beside IngeTrazo, not over it. The internal
; executable name stays ingetrazo.exe so the upstream PyInstaller spec and its
; tests keep working; only the product identity below is MobTrazo.

#define MyAppName "MobTrazo"
#define MyAppPublisher "Ing. Marco Sumari Tellez"
#define MyAppURL "https://github.com/tuxiasumari/ingetrazo"
#define MyAppExeName "ingetrazo.exe"

; MyAppVersion is injected from the build command with /DMyAppVersion=X.Y.Z
#ifndef MyAppVersion
  #define MyAppVersion "0.0.0-dev"
#endif

[Setup]
; FIXED AppId GUID — generated once for MobTrazo. Changing it breaks upgrades.
AppId={{188BB96E-B990-4D9A-973A-7401D830EBAB}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL=https://github.com/tuxiasumari/ingetrazo/issues
AppUpdatesURL=https://github.com/tuxiasumari/ingetrazo/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Modelador 3D libre derivado de IngeTrazo, enfocado en TrazoMob
VersionInfoProductName={#MyAppName}

DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog

; Free software: the "license" page shows the GPL-3.0 text.
LicenseFile=..\LICENSE

OutputDir=..\dist
OutputBaseFilename=mobtrazo-setup-v{#MyAppVersion}

WizardStyle=modern
; (Saved as UTF-8 WITH a BOM: that is how Inno Setup knows the texts
; below are UTF-8 — without it «Associações» would come out garbled.)
; The wizard speaks the language of Windows (English, Spanish, Brazilian
; Portuguese or Polish) and asks only when none of them matches (issue #135).
ShowLanguageDialog=auto
; Follow Windows on every install, upgrades included. Inno Setup reuses the
; language of the previous install by default, and every install up to
; 0.5.3 was Spanish-only: upgrading kept showing Spanish on an English
; Windows (issue #591).
UsePreviousLanguage=no
DisableProgramGroupPage=yes
; We register file-type icons/associations — tells Explorer to refresh them.
ChangesAssociations=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=..\resources\icons\ingetrazo.ico

[Languages]
; English first: it is the fallback when Windows speaks something else.
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"

[CustomMessages]
english.SkpDefault=Open .skp files with MobTrazo (double-click)
english.FileAssociations=File associations:
english.IgzDocument=MobTrazo document
english.DaeModel=COLLADA model (MobTrazo)
english.SkpModel=SKP model (MobTrazo)
spanish.SkpDefault=Abrir archivos .skp con MobTrazo (doble clic)
spanish.FileAssociations=Asociaciones de archivos:
spanish.IgzDocument=Documento de MobTrazo
spanish.DaeModel=Modelo COLLADA (MobTrazo)
spanish.SkpModel=Modelo SKP (MobTrazo)
brazilianportuguese.SkpDefault=Abrir arquivos .skp com o MobTrazo (clique duplo)
brazilianportuguese.FileAssociations=Associações de arquivos:
brazilianportuguese.IgzDocument=Documento do MobTrazo
brazilianportuguese.DaeModel=Modelo COLLADA (MobTrazo)
brazilianportuguese.SkpModel=Modelo SKP (MobTrazo)
polish.SkpDefault=Otwieraj pliki .skp w MobTrazo (dwukrotne kliknięcie)
polish.FileAssociations=Skojarzenia plików:
polish.IgzDocument=Dokument MobTrazo
polish.DaeModel=Model COLLADA (MobTrazo)
polish.SkpModel=Model SKP (MobTrazo)

[Tasks]
Name: "skpdefault"; Description: "{cm:SkpDefault}"; \
    GroupDescription: "{cm:FileAssociations}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; \
    GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; An update copies the new bundle over the old one, and [Files] only adds
; and replaces: whatever the new version no longer ships stayed behind.
; 83 files of earlier releases were found in one upgraded install, among
; them Qt's OpenSSL TLS backend and libssl that 0.5.9 dropped (#564), so
; the extension manager still failed its certificate check (#783). The
; bundle's _internal folder is rebuilt whole by [Files]; nothing of the
; user's lives there (settings, extensions and autosaves are per-user).
Type: filesandordirs; Name: "{app}\_internal"

[Files]
; The whole PyInstaller one-dir bundle.
Source: "..\dist\ingetrazo\*"; DestDir: "{app}"; \
    Flags: ignoreversion recursesubdirs createallsubdirs
; Branded document icons, copied to the {app} root so [Registry] DefaultIcon
; entries can reference them with a stable path.
Source: "..\resources\icons\mimetypes\ingetrazo-igz.ico"; DestDir: "{app}"; \
    Flags: ignoreversion
Source: "..\resources\icons\mimetypes\ingetrazo-dae.ico"; DestDir: "{app}"; \
    Flags: ignoreversion
Source: "..\resources\icons\mimetypes\ingetrazo-skp.ico"; DestDir: "{app}"; \
    Flags: ignoreversion
; Windows Explorer thumbnail provider for .igz (built from the .cs by CI).
Source: "IngeTrazoThumbnailProvider.dll"; DestDir: "{app}"; \
    Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; \
    Tasks: desktopicon

[Registry]
; ── Hybrid laptops (Intel + NVIDIA/AMD): run on the discrete GPU ─────────────
; This is the value Settings ▸ System ▸ Display ▸ Graphics writes when the user
; picks "High performance" for a program; without it Windows starts MobTrazo
; on the integrated chip and the viewport crawls. Only written when the user
; has not chosen anything yet (the app repeats the check at start-up).
Root: HKCU; Subkey: "Software\Microsoft\DirectX\UserGpuPreferences"; \
    ValueType: string; ValueName: "{app}\{#MyAppExeName}"; \
    ValueData: "GpuPreference=2;"; Flags: createvalueifdoesntexist uninsdeletevalue

; ── .igz — the document format inherited from IngeTrazo, now MobTrazo's ──
; Double-click opens the document in MobTrazo and Explorer shows the .igz icon.
Root: HKA; Subkey: "Software\Classes\.igz"; ValueType: string; \
    ValueData: "MobTrazo.Document"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\MobTrazo.Document"; ValueType: string; \
    ValueData: "{cm:IgzDocument}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\MobTrazo.Document\DefaultIcon"; \
    ValueType: string; ValueData: "{app}\ingetrazo-igz.ico,0"
Root: HKA; Subkey: "Software\Classes\MobTrazo.Document\shell\open\command"; \
    ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

; ── Thumbnail Handler (IThumbnailProvider COM) for Windows Explorer ──────────
; Explorer asks the handler registered on .igz for the preview stored inside
; the ZIP at meta/thumbnail.png. mscoree.dll hosts the managed COM class;
; the DLL itself is a generated, Authenticode-signed artifact.
Root: HKA; Subkey: "Software\Classes\.igz\ShellEx\{{e357fccd-a995-4576-b01f-234630154e96}"; \
    ValueType: string; ValueData: "{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}"; \
    ValueType: string; ValueData: "MobTrazo Thumbnail Provider"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueData: "mscoree.dll"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueName: "ThreadingModel"; ValueData: "Both"
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueName: "Class"; ValueData: "IngeTrazo.Shell.IngeTrazoThumbnailProvider"
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueName: "Assembly"; ValueData: "IngeTrazoThumbnailProvider, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null"
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueName: "RuntimeVersion"; ValueData: "v4.0.30319"
Root: HKA; Subkey: "Software\Classes\CLSID\{{A4C84E91-2E97-4D99-8FE5-E8B2B7D60D2B}\InprocServer32"; \
    ValueType: string; ValueName: "CodeBase"; ValueData: "file:///{app}\IngeTrazoThumbnailProvider.dll"

; ── .dae / .skp — standard interchange formats: "Open with" only ────────────
; We DO NOT take over the default program or the file icon (Windows ties the
; shown icon to the default handler, and stealing .dae/.skp from the
; programs the user already has would surprise them). Instead we register a ProgId and add it to
; each extension's OpenWithProgids list, so MobTrazo appears in the right-click
; "Open with" menu. The ProgId carries the branded icon, which only takes visual
; effect if the user later chooses MobTrazo as the default for these files.
; Uninstalling undoes the entries last to first, so each extension's own key is
; listed before what goes inside it, and goes only if nothing else is left there.
Root: HKA; Subkey: "Software\Classes\.dae"; Flags: uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\.skp"; Flags: uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\MobTrazo.dae"; ValueType: string; \
    ValueData: "{cm:DaeModel}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\MobTrazo.dae\DefaultIcon"; \
    ValueType: string; ValueData: "{app}\ingetrazo-dae.ico,0"
Root: HKA; Subkey: "Software\Classes\MobTrazo.dae\shell\open\command"; \
    ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKA; Subkey: "Software\Classes\.dae\OpenWithProgids"; \
    ValueType: string; ValueName: "MobTrazo.dae"; ValueData: ""; \
    Flags: uninsdeletevalue uninsdeletekeyifempty

Root: HKA; Subkey: "Software\Classes\MobTrazo.skp"; ValueType: string; \
    ValueData: "{cm:SkpModel}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\MobTrazo.skp\DefaultIcon"; \
    ValueType: string; ValueData: "{app}\ingetrazo-skp.ico,0"
Root: HKA; Subkey: "Software\Classes\MobTrazo.skp\shell\open\command"; \
    ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKA; Subkey: "Software\Classes\.skp\OpenWithProgids"; \
    ValueType: string; ValueName: "MobTrazo.skp"; ValueData: ""; \
    Flags: uninsdeletevalue uninsdeletekeyifempty
; Optional task: make MobTrazo the DEFAULT opener for .skp (double-click).
; Checked by default — .skp now opens natively (openskp backend). Users who
; prefer another program for .skp can untick it; uninstall removes the value
; and Windows falls back to the previous handler.
; The [Code] section below copies the previous thumbnail handler to MobTrazo.skp.
Root: HKA; Subkey: "Software\Classes\.skp"; ValueType: string; \
    ValueData: "MobTrazo.skp"; Tasks: skpdefault; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#MyAppExeName}"; \
    Description: "{cm:LaunchProgram,{#MyAppName}}"; \
    Flags: nowait postinstall skipifsilent

[Code]
// Explorer previews a file with the thumbnail handler of its ProgID, so making
// MobTrazo.skp the default for .skp hides the previews of the program that
// owned the extension before (issue #804). Our own handler is registered on
// .igz only, so MobTrazo.skp borrows the one Windows used until now.
const
  SkpProgId = 'MobTrazo.skp';
  ThumbnailHandlerKey = 'ShellEx\{E357FCCD-A995-4576-B01F-234630154E96}';

var
  PreviousSkpProgId: String;

function ReadThumbnailHandler(const Owner: String; var Clsid: String): Boolean;
begin
  Result := False;
  if Owner <> '' then
    if RegQueryStringValue(HKCR, Owner + '\' + ThumbnailHandlerKey, '', Clsid) then
      Result := Clsid <> '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Clsid: String;
  Found: Boolean;
begin
  if CurStep = ssInstall then
  begin
    // Before [Registry] replaces the default of .skp.
    if not RegQueryStringValue(HKCR, '.skp', '', PreviousSkpProgId) then
      PreviousSkpProgId := '';
  end
  else if CurStep = ssPostInstall then
  begin
    // An upgrade finds MobTrazo.skp as the previous ProgID: it is not a source.
    if CompareText(PreviousSkpProgId, SkpProgId) = 0 then
      PreviousSkpProgId := '';
    Found := ReadThumbnailHandler(PreviousSkpProgId, Clsid);
    if not Found then
      Found := ReadThumbnailHandler('.skp', Clsid);
    if not Found then
      Found := ReadThumbnailHandler('SystemFileAssociations\.skp', Clsid);
    // The key is deleted with MobTrazo.skp (uninsdeletekey) on uninstall.
    if Found then
      RegWriteStringValue(HKA, 'Software\Classes\' + SkpProgId + '\' + ThumbnailHandlerKey, '', Clsid);
  end;
end;
