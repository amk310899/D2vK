; Установщик «Дюна 2000 — Издание Михаила Александровича». Собирается из готовой папки игры (GameDir).
; ISCC /DGameDir=C:\D2K_Build\game /DOutDir=C:\D2K_Build\out dune2000_mk.iss
#define Name "Дюна 2000 — Издание Михаила Александровича"

[Setup]
AppId={{7D200050-4D41-4B55-9B1E-D2E000502026}
AppName={#Name}
AppVersion=1.2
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
  Excludes: "\CustomCampaignData,\Launch Dune 2000.exe,\MissionLauncher*,\*.lnk,\spawn.ini,\mkres\current.txt,\FAILURE.TXT,*.bak,\stats.dmp,\GameSave\*,\data\GAMESFXFre,\data\GAMESFXGer,\data\GAMESFXSpa"

[InstallDelete]
; ярлык настроек из версии 1.1: разрешение теперь выбирается в главном меню игры
Type: files; Name: "{autodesktop}\Дюна 2000 — настройки экрана.lnk"
Type: files; Name: "{group}\Настройки экрана.lnk"
Type: files; Name: "{app}\mkres\current.txt"

[Icons]
Name: "{autodesktop}\{#Name}"; Filename: "{app}\Dune2000MK.exe"; WorkingDir: "{app}"
Name: "{group}\{#Name}"; Filename: "{app}\Dune2000MK.exe"; WorkingDir: "{app}"
Name: "{group}\Скачать видеоролики (английские)"; Filename: "{app}\Dune2000Cutscenes.exe"; WorkingDir: "{app}"
Name: "{group}\Удалить игру"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\Dune2000MK.exe"; WorkingDir: "{app}"; Description: "Начать игру"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\mkres\current.txt"

[Code]
procedure InitializeWizard;
begin
  { весь текст приветствия жирным, чтобы сразу бросился в глаза }
  WizardForm.WelcomeLabel1.Font.Style := [fsBold];
  WizardForm.WelcomeLabel2.Font.Style := [fsBold];
  WizardForm.WelcomeLabel2.Font.Size := WizardForm.WelcomeLabel2.Font.Size + 1;
end;
