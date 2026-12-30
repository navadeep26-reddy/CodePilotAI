$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python --version
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 or newer.' }
node --version
if ($LASTEXITCODE -ne 0) { throw 'Install Node.js 22 or newer.' }
if (!(Test-Path '.venv\Scripts\python.exe')) { python -m venv .venv }
& '.\.venv\Scripts\python.exe' -m pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
Push-Location frontend
try {
    npm.cmd install
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
} finally { Pop-Location }
Write-Host 'Setup complete. Run .\Start.ps1.'
