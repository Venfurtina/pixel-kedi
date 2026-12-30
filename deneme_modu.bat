@echo off
rem Pixel Kedi - deneme modu: bu oturumda magazadaki butun ogeler aciktir.
rem Kayitli XP'ye ve acilan ogelere dokunmaz; normal baslatinca her sey eskisi gibidir.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" goto kurulmamis
start "" ".venv\Scripts\pythonw.exe" pixel_kedi.py --deneme
exit /b 0

:kurulmamis
echo.
echo  Once baslat.bat dosyasini bir kez calistirin (gerekli kurulumu o yapar).
echo.
pause
exit /b 1
