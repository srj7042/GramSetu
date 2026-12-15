$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RootDir

function New-HexSecret {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ($bytes | ForEach-Object { $_.ToString("x2") }) -join ""
}

# 1. Ensure .env exists with strong random secrets
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example..."
    $content = Get-Content ".env.example" -Raw
    $jwtVal = New-HexSecret
    $urlVal = New-HexSecret
    $content = $content -replace "(?m)^JWT_SECRET=$", "JWT_SECRET=$jwtVal"
    $content = $content -replace "(?m)^SIGNED_URL_SECRET=$", "SIGNED_URL_SECRET=$urlVal"
    Set-Content -Path ".env" -Value $content -Encoding UTF8
}

# 2. Ensure backend venv & dependencies
if (-not (Test-Path "backend\.venv\Scripts\python.exe")) {
    Write-Host "Setting up Python virtual environment..."
    Push-Location "backend"
    uv venv .venv
    uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
    Pop-Location
}

# 3. Ensure frontend dependencies
if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "Installing frontend dependencies..."
    Push-Location "frontend"
    pnpm install
    Pop-Location
}

# 4. Run database migrations
Write-Host "Applying database migrations..."
Push-Location "backend"
.\.venv\Scripts\alembic.exe upgrade head
if ($LASTEXITCODE -ne 0) {
    Pop-Location
    Write-Error "Alembic migration failed. Check DATABASE_URL in .env and ensure PostgreSQL + pgvector are running."
}
Pop-Location

# 5. Seed demo data
Write-Host "Seeding demonstration data..."
Push-Location "backend"
.\.venv\Scripts\python.exe -m scripts.seed_demo
.\.venv\Scripts\python.exe -m scripts.seed_crop_advisories
Pop-Location

# 6. Start backend and frontend on localhost
Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..."
$backendProc = Start-Process -FilePath "$RootDir\backend\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory "$RootDir\backend" -NoNewWindow -PassThru

Write-Host "Starting Next.js PWA on http://127.0.0.1:3000 ..."
$frontendProc = Start-Process -FilePath "pnpm.cmd" `
    -ArgumentList "dev", "--hostname", "127.0.0.1", "--port", "3000" `
    -WorkingDirectory "$RootDir\frontend" -NoNewWindow -PassThru

Write-Host ""
Write-Host "GramSetu is running:"
Write-Host "  Frontend PWA : http://127.0.0.1:3000"
Write-Host "  API Docs     : http://127.0.0.1:8000/api/v1/docs"
Write-Host "Press Ctrl+C to stop both servers."
Write-Host ""

try {
    Wait-Process -Id $backendProc.Id, $frontendProc.Id
} finally {
    if ($frontendProc -and -not $frontendProc.HasExited) { Stop-Process -Id $frontendProc.Id -Force -ErrorAction SilentlyContinue }
    if ($backendProc -and -not $backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue }
}
