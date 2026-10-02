@echo off

cd /d "%~dp0"

if exist "dist\NetHawk-2.0.10\NetHawk.exe" (

 start "" "dist\NetHawk-2.0.10\NetHawk.exe"

) else if exist "dist\NetHawk\NetHawk.exe" (
 start "" "dist\NetHawk\NetHawk.exe"
) else (

 echo Build first using build.ps1 or run desktop_app.py with Python.

 pause

)
