@echo off
rem Pixel Kedi'yi konsol penceresiyle acar: kedi gorunmuyorsa hatayi burada okuyabilirsiniz.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto kurulmamis
echo.
echo  Kedi baslatiliyor. Bir hata olursa asagida yazacak.
echo  (Kedi calisiyorsa bu pencere acik kalir; kediyi kapatinca o da biter.)
echo.
".venv\Scripts\python.exe" -m kedi
echo.
echo  Program kapandi. Yukarida bir hata yazisi varsa kopyalayip gonderin.
pause
exit /b 0

:kurulmamis
echo.
echo  Once baslat.bat dosyasini calistirin (kurulumu o yapar).
echo.
pause
exit /b 1
