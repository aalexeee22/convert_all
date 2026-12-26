@echo off
rem Face pachetul pentru Windows in pachet\ConvertAll si pune iconita pe desktop.
cd /d "%~dp0"
call impachetare\pregateste.bat
if errorlevel 1 goto eroare
backend\.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check "pyinstaller>=6.22"
if errorlevel 1 goto eroare
echo Impachetez aplicatia. Dureaza cateva minute...
backend\.venv\Scripts\python.exe -m PyInstaller --noconfirm --log-level WARN --distpath pachet --workpath "%TEMP%\convertall-build" impachetare\convert_all.spec
if errorlevel 1 goto eroare
copy /y "impachetare\Pune iconita pe desktop.bat" pachet\ConvertAll >nul
copy /y user_manual.md pachet\ConvertAll >nul
call "pachet\ConvertAll\Pune iconita pe desktop.bat"
echo.
echo Gata. Aplicatia este in pachet\ConvertAll, iar iconita "Convert All" este pe desktop.
echo Pentru alt laptop, copiaza tot folderul ConvertAll.
pause
exit /b 0

:eroare
echo.
echo Ceva nu a mers. Mesajul de mai sus spune ce anume.
pause
exit /b 1
