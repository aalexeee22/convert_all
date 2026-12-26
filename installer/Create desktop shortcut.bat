@echo off
rem Creeaza pe desktop o scurtatura catre ConvertAll.exe din acest folder.
set "APP_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Convert All.lnk')); $s.TargetPath = Join-Path $env:APP_DIR 'ConvertAll.exe'; $s.WorkingDirectory = $env:APP_DIR; $s.Save()"
if errorlevel 1 (
  echo Nu am putut crea iconita. Click dreapta pe ConvertAll.exe, apoi Send to, Desktop.
  pause
)
