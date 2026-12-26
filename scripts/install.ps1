# Instalador 1-comando do AGY Bridge (Windows PowerShell)
# Uso: irm https://raw.githubusercontent.com/gviegasg/agy-bridge-amazfit/main/scripts/install.ps1 | iex
$ErrorActionPreference = "Stop"

$RepoZip = "https://github.com/gviegasg/agy-bridge-amazfit/archive/refs/heads/main.zip"
$BaseDir = Join-Path $env:USERPROFILE ".agy-bridge"
$AppDir  = Join-Path $BaseDir "app"
$BinDir  = Join-Path $BaseDir "bin"
$EnvFile = Join-Path $BaseDir ".env"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AGY Bridge — Quick Installer (Windows)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$PyCmd = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    $PyCmd = "py"
    $PyArgs = "-3"
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PyCmd = "python"
    $PyArgs = ""
} else {
    Write-Error "Python 3.10+ not found. Install Python 3 from https://www.python.org/downloads/ and try again."
    exit 1
}

New-Item -ItemType Directory -Force -Path $BaseDir, $BinDir | Out-Null

Write-Host "[1/4] Downloading AGY Bridge..."
$TmpZip = Join-Path $env:TEMP "agy-bridge-main.zip"
$TmpExt = Join-Path $env:TEMP "agy-bridge-extract"
if (Test-Path $TmpExt) { Remove-Item -Recurse -Force $TmpExt }
Invoke-WebRequest -Uri $RepoZip -OutFile $TmpZip -UseBasicParsing
Expand-Archive -Path $TmpZip -DestinationPath $TmpExt -Force
$Extracted = Get-ChildItem -Path $TmpExt -Directory | Select-Object -First 1
if (Test-Path $AppDir) { Remove-Item -Recurse -Force $AppDir }
Move-Item -Path $Extracted.FullName -Destination $AppDir
Remove-Item -Force $TmpZip
Remove-Item -Recurse -Force $TmpExt

Write-Host "[2/4] Creating agy-bridge and agy-cli commands..."
$PyInvoke = if ($PyArgs) { "$PyCmd $PyArgs" } else { "$PyCmd" }
@"
@echo off
set AGY_BRIDGE_ENV_FILE=$EnvFile
$PyInvoke "$AppDir\server\bridge_server.py" %*
"@ | Set-Content -Path (Join-Path $BinDir "agy-bridge.cmd") -Encoding ASCII

@"
@echo off
set AGY_BRIDGE_ENV_FILE=$EnvFile
$PyInvoke "$AppDir\server\cli.py" %*
"@ | Set-Content -Path (Join-Path $BinDir "agy-cli.cmd") -Encoding ASCII

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath -notlike "*$BinDir*") {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$BinDir", "User")
    $env:Path = "$env:Path;$BinDir"
}

Write-Host "[3/4] Generating secure .env credentials..."
$env:AGY_BRIDGE_ENV_FILE = $EnvFile
if (-not (Test-Path $EnvFile)) {
    & $PyCmd @($PyArgs.Split(' ', [System.StringSplitOptions]::RemoveEmptyEntries)) -c "import sys; sys.path.insert(0, r'$AppDir'); from server.config import ensure_first_run_env; ensure_first_run_env(r'$EnvFile')"
    Write-Host "  [OK] Secure .env created at $EnvFile" -ForegroundColor Green
} else {
    Write-Host "  [OK] Existing .env preserved at $EnvFile" -ForegroundColor Green
}

$AgyRoot = Join-Path $env:USERPROFILE ".gemini\antigravity"
$SkillSrc = Join-Path $AppDir "antigravity-skill\SKILL.md"
if ((Test-Path $AgyRoot) -and (Test-Path $SkillSrc)) {
    $SkillDst = Join-Path $AgyRoot "skills\agy-bridge"
    New-Item -ItemType Directory -Force -Path $SkillDst | Out-Null
    Copy-Item -Path $SkillSrc -Destination (Join-Path $SkillDst "SKILL.md") -Force
    Write-Host "  [OK] Antigravity Skill installed automatically!" -ForegroundColor Green
}

Write-Host "[4/4] Done!"
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  Run:  agy-bridge --open" -ForegroundColor White
Write-Host "  Then copy URL + Token into the Zepp App (AGY Bridge -> Settings)." -ForegroundColor Gray
Write-Host "============================================================" -ForegroundColor Green
