<#
.SYNOPSIS
    CP Fani Watchdog - Self-Healing Script
.DESCRIPTION
    Mantém o wallpaper corporativo e serviços de suporte (AnyDesk) ativos.
    Executado como SYSTEM via Task Scheduler (CPFANI_Watchdog) no logon.
.VERSION
    6.4.0
#>

$ErrorActionPreference = "Continue"
$officialWp = "C:\Windows\Web\Wallpaper\Windows\cpfani_wallpaper.jpg"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logDir = "C:\Scripts\Logs"
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
    "$timestamp $Message" | Out-File -FilePath (Join-Path $logDir "cpfani_watchdog.log") -Append -Encoding ascii
}

Write-Log "[INFO] Watchdog iniciado."

while ($true) {
    try {
        # Verifica e restaura wallpaper para todos os explorers ativos
        $explorers = Get-CimInstance Win32_Process -Filter "Name='explorer.exe'" -ErrorAction SilentlyContinue
        if ($explorers) {
            foreach ($exp in $explorers) {
                $ownerInfo = Invoke-CimMethod -InputObject $exp -MethodName GetOwner -ErrorAction SilentlyContinue
                if ($ownerInfo -and $ownerInfo.User) {
                    $user = $ownerInfo.Domain + "\" + $ownerInfo.User
                    try {
                        $sid = (New-Object System.Security.Principal.NTAccount($user)).Translate([System.Security.Principal.SecurityIdentifier]).Value
                        $regPath = "Registry::HKEY_USERS\$sid\Control Panel\Desktop"
                        if (Test-Path $regPath) {
                            $currentWp = (Get-ItemProperty -Path $regPath -Name Wallpaper -ErrorAction SilentlyContinue).Wallpaper
                            if ($currentWp -ne $officialWp -and (Test-Path $officialWp)) {
                                Set-ItemProperty -Path $regPath -Name Wallpaper -Value $officialWp -ErrorAction SilentlyContinue
                                Write-Log "[OK] Wallpaper restaurado para SID $sid"
                            }
                        }
                    } catch {
                        Write-Log "[AVISO] Falha ao processar SID para usuario $user: $_"
                    }
                }
            }
        }

        # Garante AnyDesk rodando
        $ad = Get-Service -Name "AnyDesk" -ErrorAction SilentlyContinue
        if ($ad -and $ad.Status -ne 'Running') {
            try {
                Start-Service -Name "AnyDesk" -ErrorAction SilentlyContinue
                Write-Log "[OK] Servico AnyDesk iniciado."
            } catch {
                Write-Log "[AVISO] Falha ao iniciar AnyDesk: $_"
            }
        }
    } catch {
        Write-Log "[ERRO] Excecao no loop principal: $_"
    }

    Start-Sleep -Seconds 10
}