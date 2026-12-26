@echo off
rem Instaleaza ce lipseste si construieste interfata. Chemat de porneste.bat si impacheteaza.bat.
cd /d "%~dp0.."
set "PY=%CD%\backend\.venv\Scripts\python.exe"

where npm >nul 2>nul
if errorlevel 1 (
  echo Lipseste Node.js. Instaleaza-l de pe https://nodejs.org si incearca din nou.
  exit /b 1
)
if not exist "%PY%" (
  echo Creez mediul Python...
  py -3 -m venv backend\.venv || python -m venv backend\.venv
)
if not exist "%PY%" (
  echo Lipseste Python 3.11 sau mai nou. Instaleaza-l de pe https://python.org si incearca din nou.
  exit /b 1
)
"%PY%" -m pip --version >nul 2>nul || "%PY%" -m ensurepip --upgrade

echo Verific pachetele Python...
"%PY%" -m pip install --quiet --disable-pip-version-check -r backend\requirements.txt
if errorlevel 1 exit /b 1

echo Verific pachetele interfetei...
cd frontend
call npm install --no-audit --no-fund --loglevel=error
if errorlevel 1 exit /b 1

echo Construiesc interfata...
call npm run build
if errorlevel 1 exit /b 1
cd ..
exit /b 0
