; Pixel Kedi kurulum programi (Inno Setup 6).
; Derleme:  iscc /DSURUM=0.14.0 kurulum\PixelKedi.iss      (once: python kurulum\paketle.py)
; Cikti:    build\PixelKedi-Kurulum.exe
;
; Yonetici izni istemez: kullanicinin kendi klasorune kurar (%LOCALAPPDATA%\Programs\PixelKedi).
; Kurulu kedi kendi klasorune yazmaz: yeni surumu haber verir, guncellemeyi bu kurulum programi yapar
; (uzerine kurulur; XP ve ayarlar %APPDATA%\pixel-kedi icinde kalir). Derlenmis dosyalar (.pyc) kurulumla gelir.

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
; (ZIP'ten calistirma dosyalari ve konsollu python.exe kurulu kedide kullanilmaz: kurulmaz.)
Source: "..\build\uygulama\*"; DestDir: "{app}"; Excludes: "\*.bat,\baslat.sh,\runtime\python.exe"; Flags: recursesubdirs createallsubdirs ignoreversion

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
; Uzerine kurulum temiz baslar: onceki surumun kodu, gorselleri ve Python'u butunuyle silinir, sonra yenisi
; kurulur. Boylece eski surumden kalma dosya (artik olmayan bir modul, eski bir kitaplik dosyasi) kalmaz.
Type: filesandordirs; Name: "{app}\kedi"
Type: filesandordirs; Name: "{app}\assets"
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\__pycache__"
; Onceki surumlerin kendini guncellerken kullandigi calisma klasoru (yedekler, yarim kalmis islem kaydi).
; Kalirsa ilk acilista eski dosyalar yeni kurulumun ustune geri konabilirdi.
Type: filesandordirs; Name: "{app}\.guncelleme"
; ZIP'ten calistirma dosyalari (onceki kurulumlar bunlari da kurardi).
Type: files; Name: "{app}\*.bat"
Type: files; Name: "{app}\baslat.sh"

[UninstallRun]
; Kaldirmadan once acik kedi kapatilir: kedinin kendi "--kapat" komutu (kedi/tekil.py).
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\pixel_kedi.py"" --kapat"; WorkingDir: "{app}"; Flags: runhidden; RunOnceId: "KediyiKapat2"

[UninstallDelete]
; Kurulum kaydinda olmayan ama uygulamaya ait olanlar: guncellemeyle gelmis dosyalar, Python'un onbellegi,
; guncelleyicinin calisma klasoru. Yalnizca uygulamanin kendi alt klasorleri ve dosyalari silinir; klasore
; kullanicinin koydugu baska bir sey varsa ona dokunulmaz (klasor de o durumda kalir).
; (Ayarlar, XP ve kedinin adi %APPDATA%\pixel-kedi icindedir; onlar kalir.)
Type: filesandordirs; Name: "{app}\kedi"
Type: filesandordirs; Name: "{app}\assets"
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\.guncelleme"
Type: files; Name: "{app}\pixel_kedi.py"
Type: files; Name: "{app}\surum.json"
Type: files; Name: "{app}\requirements.txt"
Type: files; Name: "{app}\baslat.bat"
Type: files; Name: "{app}\baslat.sh"
Type: files; Name: "{app}\exe_yap.bat"
Type: files; Name: "{app}\deneme_modu.bat"
Type: files; Name: "{app}\hata_goster.bat"
Type: dirifempty; Name: "{app}"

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
