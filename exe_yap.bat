@echo off
rem Pixel Kedi'yi tek dosyalik Pixelcat.exe haline getirir (Python kurulu olmayan bilgisayarda da calisir).
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto kurulmamis

rem Calisan Pixelcat.exe yenisiyle degistirilemez (Windows dosyayi kilitler): once kapatilmasini bekler.
:calisiyor_mu
tasklist /FI "IMAGENAME eq Pixelcat.exe" /NH 2>nul | find /I "Pixelcat.exe" >nul
if errorlevel 1 goto derle
echo.
echo  Pixelcat.exe su anda calisiyor. Calisirken yenisiyle degistirilemez.
echo  Kediyi kapatin: kediye sag tiklayin, Cikis'i secin.
echo  Kedi ortada yoksa: Ctrl+Shift+Esc ile Gorev Yoneticisi'ni acin,
echo  listeden Pixelcat'i secip "Gorevi sonlandir" deyin.
echo.
echo  Kapattiktan sonra devam etmek icin bir tusa basin...
pause >nul
goto calisiyor_mu

:derle
echo.
echo  Pixelcat.exe hazirlaniyor. Bu islem 2-5 dakika surebilir, lutfen bekleyin...
echo.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check pyinstaller
if errorlevel 1 goto hata
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name Pixelcat --icon "%~dp0assets\kedi.ico" --add-data "%~dp0assets;assets" --distpath "%~dp0." --workpath "%TEMP%\pixelkedi_derleme" --specpath "%TEMP%\pixelkedi_derleme" pixel_kedi.py
if errorlevel 1 goto hata
if not exist "Pixelcat.exe" goto hata

echo.
echo  Hazir: bu klasordeki Pixelcat.exe
echo  Tek basina calisir; istediginiz yere kopyalayabilir, baskasina gonderebilirsiniz.
echo  Not: Pixelcat.exe kendini guncelleyemez, yeni surumu yalnizca bildirir.
echo  Kendiliginden guncelleme icin kediyi baslat.bat ile acin.
echo  (Ilk acilista Windows "bilinmeyen yayinci" uyarisi verebilir: Ek bilgi - Yine de calistir.)
echo.
pause
exit /b 0

:kurulmamis
echo.
echo  Once baslat.bat dosyasini bir kez calistirin (gerekli kurulumu o yapar).
echo.
pause
exit /b 1

:hata
echo.
echo  Derleme basarisiz oldu.
echo  Hata "PermissionError ... Pixelcat.exe" ise: eski Pixelcat.exe hala calisiyor
echo  ya da baska bir program onu kullaniyor. Kediyi kapatip bu dosyayi yeniden calistirin.
echo  Baska bir hataysa yukaridaki yaziyi kopyalayip gonderin.
echo.
pause
exit /b 1
