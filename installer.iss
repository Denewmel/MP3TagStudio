[Setup]
AppId={{8D6E1C4A-52B1-4A9E-9A77-3C5E2D8F1001}
AppName=MP3 Tag Studio
AppVersion=1.0.0
AppPublisher=Denewmel
DefaultDirName={autopf}\MP3 Tag Studio
DefaultGroupName=MP3 Tag Studio
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousPrivileges=no
DisableDirPage=no
DisableProgramGroupPage=no
DisableReadyPage=no
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=icon.ico
OutputDir=.
OutputBaseFilename=MP3TagStudio_1.0.0_x64_installer
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\MP3TagStudio_1.0.0_portable.exe

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "startmenuicon"; Description: "Создать ярлык в меню «Пуск»"; GroupDescription: "Дополнительные значки:"
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные значки:"

[Files]
Source: "MP3TagStudio_1.0.0_portable.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\MP3 Tag Studio"; Filename: "{app}\MP3TagStudio_1.0.0_portable.exe"; Tasks: startmenuicon
Name: "{group}\Удалить MP3 Tag Studio"; Filename: "{uninstallexe}"; Tasks: startmenuicon
Name: "{autodesktop}\MP3 Tag Studio"; Filename: "{app}\MP3TagStudio_1.0.0_portable.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MP3TagStudio_1.0.0_portable.exe"; Description: "Запустить MP3 Tag Studio"; Flags: nowait postinstall skipifsilent
