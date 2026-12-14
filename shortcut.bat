@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$root=(Get-Location).Path; $file=Join-Path $root 'FacePrivacy.lnk'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($file); $s.TargetPath=Join-Path $root 'start.bat'; $s.WorkingDirectory=$root; $s.IconLocation=(Join-Path $root 'assets\FacePrivacy.ico')+',0'; $s.Save()"
if errorlevel 1 pause
