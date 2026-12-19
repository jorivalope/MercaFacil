; ============================================================================
;  Instalador de MercaFácil (Inno Setup 6)
;  Compilar con:  ISCC.exe empaquetado\instalador.iss
;  Resultado:     dist\Instalador_MercaFacil_1.0.0.exe
; ============================================================================

#define Nombre "MercaFácil"
#define Version "1.0.0"
#define Ejecutable "MercaFacil.exe"

[Setup]
AppId={{6B1E0C52-3F7A-4C8E-9C2B-5A1D2E7F9A10}
AppName={#Nombre}
AppVersion={#Version}
AppVerName={#Nombre} {#Version}
AppPublisher=Equipo MercaFácil - TecMD
DefaultDirName={autopf}\MercaFacil
DefaultGroupName={#Nombre}
; No exige permisos de administrador: se instala para el usuario actual
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=Instalador_MercaFacil_{#Version}
SetupIconFile=..\assets\icono.ico
UninstallDisplayIcon={app}\{#Ejecutable}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "..\dist\MercaFacil\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#Nombre}"; Filename: "{app}\{#Ejecutable}"
Name: "{group}\Desinstalar {#Nombre}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#Nombre}"; Filename: "{app}\{#Ejecutable}"; Tasks: escritorio

[Run]
Filename: "{app}\{#Ejecutable}"; Description: "Abrir {#Nombre} ahora"; Flags: nowait postinstall skipifsilent
