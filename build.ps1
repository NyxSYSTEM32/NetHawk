[CmdletBinding()]
param([string]$PythonPath = 'python')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
& $PythonPath -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment. Use Python 3.12 x64.' }
$buildPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $buildPython -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $buildPython -m PyInstaller --noconfirm --clean --windowed --name NetHawk --hidden-import speedtest --icon 'assets\nethawk.ico' --add-data 'assets;assets' --add-data 'version.json;.' --add-data 'templates;templates' desktop_app.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
Write-Host 'Ready: dist\NetHawk\NetHawk.exe'
