Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvActivate = Join-Path $root ".venv\Scripts\Activate.ps1"

if (-not (Test-Path $venvActivate)) {
  Write-Host "Missing virtual environment at .venv. Create it first:"
  Write-Host "python -m venv .venv"
  Write-Host ".venv\Scripts\activate"
  Write-Host "pip install -r ml_platform/requirements.txt"
  exit 1
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; . '$venvActivate'; python -m ml_platform.api"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\\frontend'; npm run dev"

Write-Host "Started backend and frontend in new terminal windows."
