; ---------------------------------------------------------------------------
;  Instalador do Conversor NFS-e (Inno Setup 6).
;
;  NAO compile este arquivo direto: use `tools\build_installer.py` (chamado
;  pelo `build.bat release`), que le a versao de src\version.py -- a MESMA
;  fonte do APP_VERSION do aplicativo -- e passa /DAppVersion e /DSourceDir.
;
;  Decisoes (ver "Instalador" em DOCUMENTACAO_CONVERSAO.md):
;  - Instalacao POR USUARIO, sem administrador (PrivilegesRequired=lowest):
;    a pasta fica em %LOCALAPPDATA%\Programs\Conversor NFS-e, onde o proprio
;    usuario pode escrever -- e e isso que deixa o atualizador automatico
;    trocar os arquivos sem pedir elevacao (UAC).
;  - AppId FIXO: e por ele que uma versao nova reconhece a instalada e
;    atualiza por cima (mesma pasta, mesmos atalhos, mesmo desinstalador).
;  - Empacota a GUI onedir (dist\nfse_converter_gui\). O CLI nao entra: nao
;    e publicado no Release, nao tem atalho para o usuario final e quem o usa
;    (automacao) chama o executavel direto de onde o construiu.
;  - O app nao grava configuracao na pasta de instalacao; mesmo assim so
;    `_internal\` (arquivos do proprio app) e limpo antes de copiar a versao
;    nova -- nada fora dele e apagado numa atualizacao.
;  - Em modo silencioso (atualizacao automatica) o setup NAO abre o app: quem
;    relanca e o script de troca do atualizador, que tambem registra falha.
; ---------------------------------------------------------------------------

#ifndef AppVersion
  #error Passe /DAppVersion=X.Y.Z (tools\build_installer.py le de src\version.py)
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\nfse_converter_gui"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif

#define AppName "Conversor NFS-e para ABRASF XML"
#define AppShortName "Conversor NFS-e"
#define AppExe "nfse_converter_gui.exe"
#define AppRepo "https://github.com/anderson561/conversordenotasparaxmlabrasf"

[Setup]
AppId={{5704F113-3CA2-442B-82CC-FBD95B6CD612}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Norte Contabil
AppPublisherURL={#AppRepo}
AppSupportURL={#AppRepo}/issues
AppUpdatesURL={#AppRepo}/releases/latest
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Instalador do {#AppName}
DefaultDirName={autopf}\{#AppShortName}
DefaultGroupName={#AppShortName}
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
DirExistsWarning=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=nfse_converter_setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll,*.pyd
RestartApplications=no
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
SetupLogging=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Arquivos da versao anterior que a nova nao traz mais (DLLs, modulos) nao
; podem sobrar misturados com os novos.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppShortName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppShortName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppShortName}}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

