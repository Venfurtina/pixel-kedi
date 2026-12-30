@echo off
rem Pixel Kedi'yi tek dosyalik Pixelcat.exe haline getirir (Python kurulu olmayan bilgisayarda da calisir).
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto kurulmamis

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
echo  Derleme basarisiz oldu. Yukaridaki hata yazisini kopyalayip gonderin.
echo.
pause
exit /b 1
