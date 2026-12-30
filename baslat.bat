@echo off
rem Pixel Kedi - Windows baslaticisi. Ilk calistirmada gerekli kutuphaneyi kendisi kurar.
setlocal
cd /d "%~dp0"

if not exist "kedi\uygulama.py" goto zipte
if not exist ".venv\Scripts\python.exe" goto kur
".venv\Scripts\python.exe" -c "import PySide6.QtWidgets" >nul 2>nul
if errorlevel 1 goto kur
goto calistir

:kur
echo.
echo  Pixel Kedi: ilk kurulum yapiliyor (1-3 dakika surebilir).
echo  Lutfen bu pencereyi kapatmayin, bitince kendisi kapanacak...
echo.
if exist ".venv\Scripts\python.exe" goto paket
where py >nul 2>nul
if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
if errorlevel 1 goto pythonyok
:paket
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto kurulamadi

:calistir
start "" ".venv\Scripts\pythonw.exe" pixel_kedi.py
exit /b 0

:zipte
echo.
echo  Bu dosya ZIP'in icinden calistirilmis gorunuyor.
echo  Once ZIP dosyasina sag tiklayip "Tumunu ayikla" deyin,
echo  sonra ayiklanan klasordeki baslat.bat dosyasini acin.
echo.
pause
exit /b 1

:pythonyok
echo.
echo  Python bulunamadi.
echo  1. https://www.python.org/downloads/ adresinden Python'u indirin.
echo  2. Kurulum penceresinin en altindaki "Add python.exe to PATH" kutusunu isaretleyin.
echo  3. "Install Now" ile kurun, sonra baslat.bat dosyasini yeniden acin.
echo.
pause
exit /b 1

:kurulamadi
echo.
echo  Gerekli kutuphane (PySide6) kurulamadi.
echo  - Internet baglantinizi kontrol edip baslat.bat dosyasini yeniden acin.
echo  - Python surumunuz 3.10 veya daha yeni olmali. Kurulu surum:
".venv\Scripts\python.exe" --version
echo.
pause
exit /b 1
