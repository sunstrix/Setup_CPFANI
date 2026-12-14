<#
.SYNOPSIS
    CP Fani Snapshot Diário - Agendado para 11:00 como SYSTEM
.DESCRIPTION
    Executa run_snapshot_only.py --scheduled diariamente.
    Logs em C:\Scripts\Logs\cpfani_snapshot_diario.log
.VERSION
    6.4.0
#>

$ErrorActionPreference = "Continue"

$logDir = "C:\Scripts\Logs"
if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

$logFile = Join-Path $logDir "cpfani_snapshot_diario.log"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$timestamp $Message" | Out-File -FilePath $logFile -Append -Encoding ascii
}

Write-Log "[INFO] Iniciando snapshot agendado CP FANI."

function Get-RealPython {
    $commands = @("py", "python", "python3")

    foreach ($cmd in $commands) {
        try {
            $found = Get-Command $cmd -ErrorAction Stop
            if ($found -and $found.Source -and (Test-Path $found.Source)) {
                return $found.Source
            }
        } catch {}
    }

    $paths = @(
        "$env:ProgramData\chocolatey\bin\python.exe",
        "$env:ProgramData\chocolatey\bin\pythonw.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe",
        "C:\Python*\python.exe"
    )

    foreach ($p in $paths) {
        $item = Get-Item $p -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($item) {
            return $item.FullName
        }
    }

    return $null
}

# Caminho do script Python (ajustado dinamicamente pelo mod_config.py)
$scriptPath = "@SCRIPT_PATH@"

$python = Get-RealPython

if (-not $python) {
    Write-Log "[ERRO] Python nao encontrado para executar o snapshot agendado."
    exit 1
}

Write-Log "[INFO] Python encontrado: $python"

try {
    & $python "$scriptPath" --scheduled *>> $logFile
    Write-Log "[OK] Execucao do snapshot agendado finalizada."
} catch {
    Write-Log "[ERRO] Falha ao executar snapshot agendado: $_"
    exit 1
}