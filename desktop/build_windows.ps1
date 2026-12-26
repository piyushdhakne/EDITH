$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "[EDITH] Installing build dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check

Write-Host "[EDITH] Running test suite..."
$env:QT_QPA_PLATFORM = "offscreen"
python -m tools.ci_report --strict
if ($LASTEXITCODE -ne 0) { throw "EDITH tests failed; refusing to package." }

Write-Host "[EDITH] Building Windows desktop application..."
python -m PyInstaller --noconfirm --clean --windowed --onedir --name EDITH --paths . --collect-all PySide6 --collect-submodules fastapi --collect-submodules uvicorn --collect-submodules websockets run.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

Copy-Item README.md dist\EDITH\README.txt -Force
Write-Host "[EDITH] Build ready: $PSScriptRoot\dist\EDITH\EDITH.exe"
Write-Host "This is a portable build folder, not yet a signed installer."
