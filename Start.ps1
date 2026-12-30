$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python) -or !(Test-Path 'frontend\node_modules')) { throw 'Run .\Setup.ps1 first.' }
$backend = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','backend.app.main:app','--port','8000' -WorkingDirectory $PSScriptRoot -PassThru
try {
    $healthy = $false
    for ($i=0; $i -lt 20; $i++) {
        if ($backend.HasExited) { throw 'Backend exited. Check dependencies and port 8000.' }
        try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/api/health' -TimeoutSec 2; if ($r.status -eq 'ok') { $healthy=$true; break } } catch { Start-Sleep -Seconds 1 }
    }
    if (!$healthy) { throw 'Backend health check failed.' }
    Write-Host 'Backend: http://localhost:8000/docs'
    Write-Host 'Frontend: http://localhost:5173'
    Push-Location frontend
    try { npm.cmd run dev -- --strictPort } finally { Pop-Location }
} finally { if (!$backend.HasExited) { Stop-Process -Id $backend.Id -ErrorAction SilentlyContinue } }
