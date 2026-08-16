param(
    [switch]$E2E
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

Push-Location (Join-Path $root 'backend')
try {
    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed.' }
    python scripts/check_evaluation_regression.py
    if ($LASTEXITCODE -ne 0) { throw 'Clinical regression failed.' }
} finally {
    Pop-Location
}

Push-Location (Join-Path $root 'frontend')
try {
    npm.cmd run check
    if ($LASTEXITCODE -ne 0) { throw 'Frontend checks failed.' }
    if ($E2E) {
        npm.cmd run test:e2e
        if ($LASTEXITCODE -ne 0) { throw 'End-to-end tests failed.' }
    }
} finally {
    Pop-Location
}

Write-Host 'CareFlow local verification passed.'
