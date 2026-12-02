#Requires -Version 5.1
<#
.SYNOPSIS
  Universal Game Music Player - one-time setup.
.DESCRIPTION
  - Verifies Python 3
  - Creates local music folders (music/ + music2/)
  - Confirms no external dependencies needed (pure Python stdlib + Windows winmm/XInput/tkinter)
  - Optionally auto-starts the player at Windows logon
.USAGE
  powershell -ExecutionPolicy Bypass -File .\setup.ps1
  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Startup
#>
[CmdletBinding()]
param(
    [switch]$Startup
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $root 'universal-music-player.py'

Write-Host "=== Universal Game Music Player setup ===" -ForegroundColor Cyan
Write-Host "Root: $root"

# 1. Verify Python 3
$cmd = Get-Command python -ErrorAction SilentlyContinue; $py = if ($cmd) { $cmd.Source }
if (-not $py) { $cmd3 = Get-Command python3 -ErrorAction SilentlyContinue; $py = if ($cmd3) { $cmd3.Source } }
if (-not $py) {
    Write-Host "Python not found. Install Python 3 from https://python.org (tick 'Add python.exe to PATH')." -ForegroundColor Red
    exit 1
}
$ver = & $py --version 2>&1
Write-Host "Python: $ver ($py)" -ForegroundColor Green

# 2. Create local music folders
foreach ($d in @('music', 'music2')) {
    $p = Join-Path $root $d
    if (-not (Test-Path -LiteralPath $p)) {
        New-Item -ItemType Directory -Path $p -Force | Out-Null
        Write-Host "Created folder: $p"
    } else {
        Write-Host "Folder exists: $p"
    }
}

# 3. No external pip packages required
Write-Host "No external pip dependencies required (pure Python stdlib + Windows winmm/XInput/tkinter)."

# 4. Syntax check the player
& $py -m py_compile $script
Write-Host "Syntax check: OK"

# 5. Optional: auto-start at Windows logon
if ($Startup) {
    $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
    $cmd = "`"$py`" `"$script`""
    Set-ItemProperty -LiteralPath $runKey -Name 'UniversalMusicPlayer' -Value $cmd -Type String -Force
    Write-Host "Added to Windows startup (HKCU Run): UniversalMusicPlayer -> $cmd" -ForegroundColor Green
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "1. Drop MP3s into: $root\music   (local folder 1)"
Write-Host "2. Drop MP3s into: $root\music2  (local folder 2)"
Write-Host "3. Run: python `"$script`""
Write-Host ""
Write-Host "Controls:" 
Write-Host "  Keyboard: / or Ctrl+Shift+Space play/pause, Ctrl+Shift+Right/] next, Ctrl+Shift+Left/[ prev, Ctrl+Shift+Down stop, Ctrl+Alt+Up/Down volume"
Write-Host "  Xbox: BACK/LB+RB+A play/pause, LB+RB+Dpad next/prev, LB+RB+START stop, LB+RB+Y local folder 1, LB+RB+B local folder 2, LB+RB+X special"

