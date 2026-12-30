; Pixel Kedi kurulum programi (Inno Setup 6).
; Derleme:  iscc /DSURUM=0.14.0 kurulum\PixelKedi.iss      (once: python kurulum\paketle.py)
; Cikti:    build\PixelKedi-Kurulum.exe
;
; Yonetici izni istemez: kullanicinin kendi klasorune kurar (%LOCALAPPDATA%\Programs\PixelKedi).
; Klasor kullaniciya ait oldugu icin kedi sonradan kendini guncelleyebilir.

#ifndef SURUM
  #define SURUM "0.0.0"
#endif
#define AD "Pixel Kedi"

[Setup]
AppId={{6F1C0B7E-3D52-4A8C-9B41-7E2D5A90C3F4}
AppName={#AD}
AppVersion={#SURUM}
AppVerName={#AD} {#SURUM}
AppPublisher={#AD}
VersionInfoVersion={#SURUM}
DefaultDirName={localappdata}\Programs\PixelKedi
DefaultGroupName={#AD}
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\build
OutputBaseFilename=PixelKedi-Kurulum
SetupIconFile=..\assets\kedi.ico
UninstallDisplayIcon={app}\assets\kedi.ico
UninstallDisplayName={#AD}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
CloseApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "masaustu"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "acilis"; Description: "{cm:AutoStartProgram,{#AD}}"; GroupDescription: "{cm:AutoStartProgramGroupDescription}"; Flags: unchecked

[Files]
Source: "..\build\uygulama\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AD}"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\kedi.ico"
Name: "{autodesktop}\{#AD}"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\kedi.ico"; Tasks: masaustu

[Registry]
; Windows acilisinda baslat: uygulamanin kendi ayariyla (Ayarlar - Windows ile baslat) ayni kayit (kedi/acilis.py).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PixelKedi"; ValueData: """{app}\runtime\pythonw.exe"" ""{app}\pixel_kedi.py"""; Tasks: acilis
; Kaldirilirken acilis kaydi da silinir (uygulamanin icinden acilmis olsa bile).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "PixelKedi"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AD}}"; Flags: nowait postinstall skipifsilent

[InstallDelete]
; Eski kurulumlar kediyi pythonw.exe'nin adi degistirilmis bir kopyasiyla acardi; o kopya artik kullanilmiyor.
Type: files; Name: "{app}\runtime\PixelKedi.exe"

[UninstallRun]
; Kaldirmadan once acik kedi kapatilir: kedinin kendi "--kapat" komutu (kedi/tekil.py).
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"" --kapat"; WorkingDir: "{app}"; Flags: runhidden; RunOnceId: "KediyiKapat2"

[UninstallDelete]
; Guncellemelerle gelen dosyalar ve Python'un onbellegi kurulum kaydinda yoktur: klasor butunuyle silinir.
; (Ayarlar, XP ve kedinin adi %APPDATA%\pixel-kedi icindedir; onlar kalir.)
Type: filesandordirs; Name: "{app}"

[Code]
// Uzerine kurarken calisan kedi kapatilir: calisan dosyalar degistirilemez.
// Yeni kurulumlarda kedinin kendi "--kapat" komutu kullanilir (acik kediden kapanmasini ister).
// 0.14.3 ve oncesi kurulumlarda kedi PixelKedi.exe adiyla calisirdi ve bu komutu bilmezdi;
// yalnizca o eski kopya duruyorsa eski yol (gorevi sonlandirma) kullanilir.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Kod: Integer;
begin
  if FileExists(ExpandConstant('{app}\runtime\PixelKedi.exe')) then
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM PixelKedi.exe /F', '', SW_HIDE, ewWaitUntilTerminated, Kod)
  else if FileExists(ExpandConstant('{app}\runtime\pythonw.exe')) and FileExists(ExpandConstant('{app}\pixel_kedi.py')) then
    Exec(ExpandConstant('{app}\runtime\pythonw.exe'), '"' + ExpandConstant('{app}\pixel_kedi.py') + '" --kapat',
         ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Kod);
  Sleep(600);
  Result := '';
end;
