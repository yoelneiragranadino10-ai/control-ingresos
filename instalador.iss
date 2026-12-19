; Script de Inno Setup (https://jrsoftware.org/isinfo.php)
[Setup]
AppName=Control de Ingresos
AppVersion=2.0
AppPublisher=Yoel Neira
DefaultDirName={autopf}\Control de Ingresos
DefaultGroupName=Control de Ingresos
OutputDir=instalador
OutputBaseFilename=Instalador_Control_Ingresos
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Control_Ingresos.exe
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin
; funciona en Windows 7 SP1 en adelante (32 y 64 bits)
MinVersion=6.1

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\Control_Ingresos\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Control de Ingresos"; Filename: "{app}\Control_Ingresos.exe"
Name: "{autodesktop}\Control de Ingresos"; Filename: "{app}\Control_Ingresos.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Control_Ingresos.exe"; Description: "Abrir Control de Ingresos"; Flags: nowait postinstall skipifsilent
