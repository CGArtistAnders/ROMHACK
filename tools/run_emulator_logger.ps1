#!/usr/bin/env powershell
<#
.SYNOPSIS
    SNES9X Emulator Logger - Wrapper script for easy ROM testing
.DESCRIPTION
    Launches SNES9X with a ROM and captures sprite/enemy loading data
    Verifies which ROM offset contains the first enemy sprite
.PARAMETER RomPath
    Path to the ROM file to test
.PARAMETER Mode
    Testing mode: 'run' (launch emulator), 'analyze' (analyze ROM only), 'compare' (compare two ROMs)
.PARAMETER CompareWith
    Path to ROM to compare with (for compare mode)
.PARAMETER Timeout
    Timeout in seconds for emulator execution
.EXAMPLE
    .\run_emulator_logger.ps1 -RomPath "Super Mario Bros. SNES.sfc" -Mode analyze
    .\run_emulator_logger.ps1 -RomPath "sonnet_21930E__PRIORITY1_first_enemy.sfc" -Mode run -Timeout 60
    .\run_emulator_logger.ps1 -RomPath "Super Mario Bros. SNES.sfc" -Mode compare -CompareWith "sonnet_test.sfc"
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$RomPath,

    [Parameter(Mandatory=$false)]
    [ValidateSet('run', 'analyze', 'compare')]
    [string]$Mode = 'analyze',

    [Parameter(Mandatory=$false)]
    [string]$CompareWith = '',

    [Parameter(Mandatory=$false)]
    [int]$Timeout = 30,

    [Parameter(Mandatory=$false)]
    [string]$Output = ''
)

# Setup paths
$DesktopPath = "C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack"
$ToolsPath = Join-Path $DesktopPath "tools"
$LoggerScript = Join-Path $ToolsPath "emulator_logger.py"
$EmulatorPath = Join-Path $DesktopPath "snes9x-1.60-win32-x64\snes9x-x64.exe"

# Resolve ROM path
if (-not [System.IO.Path]::IsPathRooted($RomPath)) {
    $RomPath = Join-Path $DesktopPath $RomPath
}

# Verify files exist
if (-not (Test-Path $LoggerScript)) {
    Write-Error "Logger script not found: $LoggerScript"
    exit 1
}

if (-not (Test-Path $RomPath)) {
    Write-Error "ROM not found: $RomPath"
    exit 1
}

if ($Mode -eq 'run' -and -not (Test-Path $EmulatorPath)) {
    Write-Error "Emulator not found: $EmulatorPath"
    exit 1
}

# Create output filename if not specified
if (-not $Output) {
    $romName = [System.IO.Path]::GetFileNameWithoutExtension($RomPath)
    $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $Output = Join-Path $ToolsPath "reports\sprite_analysis_${romName}_${timestamp}.json"

    # Create reports directory if needed
    $reportsDir = Join-Path $ToolsPath "reports"
    if (-not (Test-Path $reportsDir)) {
        New-Item -ItemType Directory -Path $reportsDir | Out-Null
    }
}

# Build Python command
$pythonCmd = @(
    $LoggerScript,
    $RomPath,
    "--emulator", $EmulatorPath,
    "--timeout", $Timeout,
    "--output", $Output
)

# Add mode-specific arguments
switch ($Mode) {
    'analyze' {
        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host "SPRITE ANALYSIS MODE (ROM Analysis Only)" -ForegroundColor Cyan
        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host ""
        Write-Host "ROM: $(Split-Path -Leaf $RomPath)" -ForegroundColor Yellow
        Write-Host ""

        $pythonCmd += "--analyze-only"
    }

    'run' {
        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host "EMULATOR RUN MODE (Live Monitoring)" -ForegroundColor Cyan
        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host ""
        Write-Host "ROM: $(Split-Path -Leaf $RomPath)" -ForegroundColor Yellow
        Write-Host "Emulator will run for $Timeout seconds" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Controls:" -ForegroundColor Green
        Write-Host "  Arrows: Move"
        Write-Host "  V: A button, C: B button"
        Write-Host "  Space: Start, Enter: Select"
        Write-Host ""
    }

    'compare' {
        if (-not $CompareWith) {
            Write-Error "Compare mode requires -CompareWith parameter"
            exit 1
        }

        if (-not [System.IO.Path]::IsPathRooted($CompareWith)) {
            $CompareWith = Join-Path $DesktopPath $CompareWith
        }

        if (-not (Test-Path $CompareWith)) {
            Write-Error "Comparison ROM not found: $CompareWith"
            exit 1
        }

        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host "ROM COMPARISON MODE" -ForegroundColor Cyan
        Write-Host "="*80 -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Original ROM: $(Split-Path -Leaf $RomPath)" -ForegroundColor Yellow
        Write-Host "Test ROM:     $(Split-Path -Leaf $CompareWith)" -ForegroundColor Yellow
        Write-Host ""

        $pythonCmd += "--compare", $CompareWith
    }
}

# Run Python script
Write-Host "Executing analysis..." -ForegroundColor Green
Write-Host ""

try {
    & python $pythonCmd

    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "="*80 -ForegroundColor Green
        Write-Host "ANALYSIS COMPLETE" -ForegroundColor Green
        Write-Host "="*80 -ForegroundColor Green
        Write-Host ""
        Write-Host "Report saved to: $Output" -ForegroundColor Cyan
        Write-Host ""

        # Try to display the JSON report
        if (Test-Path $Output) {
            Write-Host "Report Contents:" -ForegroundColor Yellow
            Write-Host "-"*80
            Get-Content $Output | Write-Host
        }
    } else {
        Write-Error "Analysis failed with exit code $LASTEXITCODE"
        exit 1
    }
} catch {
    Write-Error "Failed to execute Python script: $_"
    exit 1
}
