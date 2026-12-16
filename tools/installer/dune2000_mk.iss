; Установщик «Дюна 2000 — Издание Михаила Александровича». Собирается из готовой папки игры (GameDir).
; ISCC /DGameDir=C:\D2K_Build\game /DOutDir=C:\D2K_Build\out dune2000_mk.iss
#define Name "Дюна 2000 — Издание Михаила Александровича"

[Setup]
AppId={{7D200050-4D41-4B55-9B1E-D2E000502026}
AppName={#Name}
AppVersion=1.0
DefaultDirName={autopf}\Dune 2000 MK
DisableDirPage=auto
DisableProgramGroupPage=yes
DefaultGroupName={#Name}
DisableWelcomePage=no
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
OutputDir={#OutDir}
OutputBaseFilename=Dune2000_MK_Setup
UninstallDisplayName={#Name}
UninstallDisplayIcon={app}\DUNE2000.EXE
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline
SetupIconFile={#OutDir}\dune.ico
ShowLanguageDialog=no

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[Messages]
WelcomeLabel1=Михаил Александрович, с юбилеем!
WelcomeLabel2=Ваш Аракис ждёт.%n%nЭта Дюна 2000 собрана специально для Вас.%n%nНажмите «Далее», чтобы установить игру.

[Dirs]
; игра хранит сохранения и настройки в своей папке
Name: "{app}"; Permissions: users-modify
Name: "{app}\GameSave"; Permissions: users-modify

[Files]
Source: "{#GameDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion; \
  Excludes: "\CustomCampaignData,\Launch Dune 2000.exe,\MissionLauncher*,\*.lnk,\spawn.ini,\FAILURE.TXT,*.bak,\stats.dmp,\GameSave\*,\data\GAMESFXFre,\data\GAMESFXGer,\data\GAMESFXSpa"

[Icons]
Name: "{autodesktop}\{#Name}"; Filename: "{app}\DUNE2000.EXE"; WorkingDir: "{app}"
Name: "{group}\{#Name}"; Filename: "{app}\DUNE2000.EXE"; WorkingDir: "{app}"
Name: "{group}\Настройки экрана"; Filename: "{app}\Dune2000Config.exe"; WorkingDir: "{app}"
Name: "{group}\Скачать видеоролики (английские)"; Filename: "{app}\Dune2000Cutscenes.exe"; WorkingDir: "{app}"
Name: "{group}\Удалить игру"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\DUNE2000.EXE"; WorkingDir: "{app}"; Description: "Начать игру"; Flags: postinstall nowait skipifsilent

[Code]
function GetSystemMetrics(i: Integer): Integer; external 'GetSystemMetrics@user32.dll stdcall';

procedure InitializeWizard;
begin
  { весь текст приветствия жирным, чтобы сразу бросился в глаза }
  WizardForm.WelcomeLabel1.Font.Style := [fsBold];
  WizardForm.WelcomeLabel2.Font.Style := [fsBold];
  WizardForm.WelcomeLabel2.Font.Size := WizardForm.WelcomeLabel2.Font.Size + 1;
end;

procedure CurStepChanged(Step: TSetupStep);
var w, h: Integer; f: String;
begin
  if Step <> ssPostInstall then exit;
  { поле высотой около 720 точек с пропорциями экрана: растягивается на весь экран, юниты и текст крупные }
  h := 720; w := (GetSystemMetrics(0) * h div GetSystemMetrics(1)) div 8 * 8;
  if w < 960 then w := 960;
  f := ExpandConstant('{app}\dune2000.ini');
  SetIniInt('Options', 'GameWidth', w, f); SetIniInt('Options', 'GameHeight', h, f);
end;
