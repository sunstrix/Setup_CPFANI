<#
.SYNOPSIS
    CP Fani Manutenção de Rede - Executa manutencao_rede.bat oculto
.DESCRIPTION
    Wrapper para executar o .bat de manutenção de rede de forma oculta via Task Scheduler.
.VERSION
    6.4.0
#>

$ErrorActionPreference = "Continue"

$batPath = "C:\Scripts\manutencao_rede.bat"
$logDir = "C:\Scripts\Logs"
$logFile = Join-Path $logDir "cpfani_manutencao_rede.log"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
    "$timestamp $Message" | Out-File -FilePath $logFile -Append -Encoding ascii
}

Write-Log "[INFO] Iniciando manutencao de rede agendada."

if (Test-Path $batPath) {
    try {
        $process = Start-Process -FilePath $batPath -WindowStyle Hidden -Wait -PassThru -ErrorAction Stop
        Write-Log "[OK] manutencao_rede.bat executado (ExitCode: $($process.ExitCode))."
    } catch {
        Write-Log "[ERRO] Falha ao executar manutencao_rede.bat: $_"
    }
} else {
    Write-Log "[AVISO] Arquivo nao encontrado: $batPath"
}