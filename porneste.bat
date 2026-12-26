@echo off
rem Porneste aplicatia din cod. Prima data are nevoie de internet si dureaza cateva minute.
cd /d "%~dp0"
call impachetare\pregateste.bat
if errorlevel 1 goto eroare
echo Pornesc aplicatia...
backend\.venv\Scripts\python.exe backend\main.py
if errorlevel 1 goto eroare
exit /b 0

:eroare
echo.
echo Ceva nu a mers. Mesajul de mai sus spune ce anume.
pause
exit /b 1
