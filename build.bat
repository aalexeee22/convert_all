@echo off
rem Face pachetul pentru Windows in dist\ConvertAll si pune iconita pe desktop.
cd /d "%~dp0"
call installer\prepare.bat
if errorlevel 1 goto eroare
backend\.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check "pyinstaller>=6.22"
if errorlevel 1 goto eroare
echo Impachetez aplicatia. Dureaza cateva minute...
backend\.venv\Scripts\python.exe -m PyInstaller --noconfirm --log-level WARN --distpath dist --workpath "%TEMP%\convertall-build" installer\convert_all.spec
if errorlevel 1 goto eroare
copy /y "installer\Create desktop shortcut.bat" dist\ConvertAll >nul
copy /y user_manual.md dist\ConvertAll >nul
call "dist\ConvertAll\Create desktop shortcut.bat"
echo.
echo Gata. Aplicatia este in dist\ConvertAll, iar iconita "Convert All" este pe desktop.
echo Pentru alt laptop, copiaza tot folderul ConvertAll.
pause
exit /b 0

:eroare
echo.
echo Ceva nu a mers. Mesajul de mai sus spune ce anume.
pause
exit /b 1
