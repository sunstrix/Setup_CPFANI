@echo off
setlocal EnableDelayedExpansion
chcp 1252 >nul
title ArtCraft Office Migration Tool - v1.0

:: ============================================================
:: ARTCRAFT OFFICE MIGRATION - FERRAMENTA DE MIGRACAO OFFICE
:: ============================================================
:: Esta ferramenta executa a migracao do Microsoft Office em 4 etapas:
:: 1. BACKUP - Coleta chaves de produto e configuracoes do Office atual
:: 2. UNINSTALL - Remove versoes anteriores do Office (2010/2013/2016/2019/365)
:: 3. CLEANUP - Limpa registros, pastas e tarefas agendadas residuais
:: 4. INSTALL - Instala o novo Office 2021 LTSC via ODT (Office Deployment Tool)
:: ============================================================

if not defined SCRIPT_DIR set "SCRIPT_DIR=C:\Scripts"
set "LOG_DIR=%SCRIPT_DIR%\Logs"
set "ARTIFACT_DIR=%SCRIPT_DIR%\OfficeMigration"

mkdir "%LOG_DIR%" 2>nul
mkdir "%ARTIFACT_DIR%" 2>nul

set "LOG_FILE=%LOG_DIR%\office_migration_%date:~6,4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%%time:~6,2%.log"
set "LOG_FILE=!LOG_FILE: =0!"

type nul > "!LOG_FILE!" 2>nul

call :LOG "============================================"
call :LOG "ARTCRAFT OFFICE MIGRATION - INICIADO"
call :LOG "Data: %date% %time%"
call :LOG "SCRIPT_DIR: %SCRIPT_DIR%"
call :LOG "LOG_FILE: !LOG_FILE!"
call :LOG "============================================"

:: Verifica administrador
net session >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    call :LOG "[ERRO] NAO E ADMINISTRADOR! Execute como Administrador."
    echo [ERRO] NAO E ADMINISTRADOR! Execute como Administrador.
    pause >nul
    exit /b 1
)
call :LOG "[OK] Privilegios de Administrador confirmados."

:: ============================================================
:: ETAPA 1 - BACKUP DE CHAVES E CONFIGURACOES
:: ============================================================
call :LOG ""
call :LOG "===== ETAPA 1/4: BACKUP DE CHAVES E CONFIGURACOES ====="

call :LOG "[1.1] Coletando chaves de produto do Office instalado..."
set "BACKUP_FILE=%ARTIFACT_DIR%\office_backup_%date:~6,4%%date:~3,2%%date:~0,2%.reg"
reg export "HKLM\SOFTWARE\Microsoft\Office" "%BACKUP_FILE%" /y >> "!LOG_FILE!" 2>&1
if %ERRORLEVEL% EQU 0 (
    call :LOG "[OK] Backup do registro Office salvo em: !BACKUP_FILE!"
) else (
    call :LOG "[AVISO] Falha ao exportar chaves do Office (pode nao existir)."
)

call :LOG "[1.2] Verificando Office instalado via WMI..."
wmic product where "Name like '%%Office%%'" get Name, Version, IdentifyingNumber > "%ARTIFACT_DIR%\office_inventory.txt" 2>> "!LOG_FILE!"
call :LOG "[OK] Inventario salvo em office_inventory.txt"

call :LOG "[1.3] Backup de templates e configuracoes do usuario..."
set "USER_TEMPLATES=%APPDATA%\Microsoft\Templates"
if exist "%USER_TEMPLATES%" (
    xcopy "%USER_TEMPLATES%" "%ARTIFACT_DIR%\Templates_Backup\" /E /I /H /Y >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Templates do usuario copiados."
)

:: ============================================================
:: ETAPA 2 - DESINSTALACAO COMPLETA DO OFFICE ANTIGO
:: ============================================================
call :LOG ""
call :LOG "===== ETAPA 2/4: DESINSTALACAO DO OFFICE ANTIGO ====="

call :LOG "[2.1] Executando Office Scrubber (Microsoft Support and Recovery Assistant)..."
set "SCRUBBER_URL=https://aka.ms/SaRA-OfficeUninstall-Alchemy"
set "SCRUBBER_EXE=%TEMP%\OfficeUninstall.exe"
curl -L --fail --max-time 120 -o "!SCRUBBER_EXE!" "!SCRUBBER_URL!" 2>> "!LOG_FILE!"
if exist "!SCRUBBER_EXE!" (
    call :LOG "[OK] Office Scrubber baixado. Executando em modo silencioso..."
    "!SCRUBBER_EXE!" /quiet /uninstall >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Office Scrubber concluido (ExitCode: %ERRORLEVEL%)."
    del "!SCRUBBER_EXE!" 2>nul
) else (
    call :LOG "[AVISO] Falha ao baixar Office Scrubber. Tentando desinstalacao via WMI..."
)

call :LOG "[2.2] Removendo pacotes Office via WMI (Office 2010/2013/2016/2019/365)..."
for /f "tokens=*" %%P in ('wmic product where "Name like '%%Office%%'" get IdentifyingNumber /value ^| find "="') do (
    set "GUID=%%P"
    set "GUID=!GUID:IdentifyingNumber=!"
    call :LOG "[2.2.1] Desinstalando pacote: !GUID!"
    msiexec /x "!GUID!" /qn /norestart >> "!LOG_FILE!" 2>&1
    if %ERRORLEVEL% EQU 0 (
        call :LOG "[OK] Pacote !GUID! removido."
    ) else (
        call :LOG "[AVISO] Falha ao remover !GUID! (ExitCode: %ERRORLEVEL%)."
    )
)

call :LOG "[2.3] Removendo Click-to-Run (Office 365/2019 C2R) se presente..."
set "C2R_PATH=%ProgramFiles%\Common Files\Microsoft Shared\ClickToRun\OfficeC2RClient.exe"
if exist "!C2R_PATH!" (
    "!C2R_PATH!" /uninstall /configure "%ARTIFACT_DIR%\uninstall_config.xml" >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Click-to-Run removido."
) else (
    call :LOG "[INFO] Click-to-Run nao encontrado."
)

:: ============================================================
:: ETAPA 3 - LIMPEZA PROFUNDA (REGISTRO, PASTAS, TAREFAS)
:: ============================================================
call :LOG ""
call :LOG "===== ETAPA 3/4: LIMPEZA PROFUNDA ====="

call :LOG "[3.1] Limpando chaves de registro Office..."
reg delete "HKLM\SOFTWARE\Microsoft\Office" /f >> "!LOG_FILE!" 2>&1
reg delete "HKLM\SOFTWARE\WOW6432Node\Microsoft\Office" /f >> "!LOG_FILE!" 2>&1
reg delete "HKCU\SOFTWARE\Microsoft\Office" /f >> "!LOG_FILE!" 2>&1
reg delete "HKCU\SOFTWARE\Microsoft\Office\16.0" /f >> "!LOG_FILE!" 2>&1
reg delete "HKCU\SOFTWARE\Microsoft\Office\15.0" /f >> "!LOG_FILE!" 2>&1
reg delete "HKCU\SOFTWARE\Microsoft\Office\14.0" /f >> "!LOG_FILE!" 2>&1
call :LOG "[OK] Chaves de registro Office removidas."

call :LOG "[3.2] Removendo pastas residuais Office..."
set "FOLDERS_TO_CLEAN="
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %ProgramFiles%\Microsoft Office"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %ProgramFiles(x86)%\Microsoft Office"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %CommonProgramFiles%\Microsoft Shared\OFFICE16"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %CommonProgramFiles%\Microsoft Shared\OFFICE15"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %CommonProgramFiles%\Microsoft Shared\ClickToRun"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %LocalAppData%\Microsoft\Office"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %AppData%\Microsoft\Office"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %LocalAppData%\Microsoft\Office\16.0"
set "FOLDERS_TO_CLEAN=!FOLDERS_TO_CLEAN! %AppData%\Microsoft\Templates"

for %%F in (!FOLDERS_TO_CLEAN!) do (
    if exist "%%F" (
        rmdir /s /q "%%F" >> "!LOG_FILE!" 2>&1
        call :LOG "[OK] Pasta removida: %%F"
    )
)

call :LOG "[3.3] Limpando tarefas agendadas Office..."
schtasks /query /fo LIST /v | findstr /i "Office" > "%TEMP%\office_tasks.txt" 2>nul
for /f "tokens=2 delims=:" %%T in ('type "%TEMP%\office_tasks.txt" ^| find "TaskName"') do (
    set "TASK_NAME=%%T"
    set "TASK_NAME=!TASK_NAME: =!"
    schtasks /delete /tn "!TASK_NAME!" /f >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Tarefa agendada removida: !TASK_NAME!"
)
del "%TEMP%\office_tasks.txt" 2>nul

call :LOG "[3.4] Limpando servicos Office..."
for %%S in ("OfficeSvc" "ClickToRunSvc" "ose" "osppsvc") do (
    sc stop "%%S" >> "!LOG_FILE!" 2>&1
    sc delete "%%S" >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Servico %%S removido."
)

call :LOG "[3.5] Executando limpeza de disco temporaria..."
cleanmgr /sagerun:1 >> "!LOG_FILE!" 2>&1
call :LOG "[OK] Limpeza de disco executada."

:: ============================================================
:: ETAPA 4 - INSTALACAO DO NOVO OFFICE 2021 LTSC VIA ODT
:: ============================================================
call :LOG ""
call :LOG "===== ETAPA 4/4: INSTALACAO OFFICE 2021 LTSC ====="

call :LOG "[4.1] Verificando Office Deployment Tool (ODT)..."
set "ODT_DIR=%SCRIPT_DIR%\ODT"
set "ODT_SETUP=%ODT_DIR%\setup.exe"
set "ODT_CONFIG=%ODT_DIR%\configuration.xml"

if not exist "%ODT_SETUP%" (
    call :LOG "[INFO] ODT nao encontrado. Baixando..."
    mkdir "%ODT_DIR%" 2>nul
    set "ODT_URL=https://download.microsoft.com/download/2/7/A/27A7539B-6F5B-4D8A-9C3F-4E5F8A8B9C/officedeploymenttool_14326-20288.exe"
    curl -L --fail --max-time 180 -o "%TEMP%\odt_installer.exe" "!ODT_URL!" 2>> "!LOG_FILE!"
    if exist "%TEMP%\odt_installer.exe" (
        "%TEMP%\odt_installer.exe" /quiet /extract:"%ODT_DIR%" >> "!LOG_FILE!" 2>&1
        call :LOG "[OK] ODT extraido para %ODT_DIR%"
        del "%TEMP%\odt_installer.exe" 2>nul
    ) else (
        call :LOG "[ERRO] Falha ao baixar ODT."
        exit /b 1
    )
)

call :LOG "[4.2] Gerando configuration.xml para Office 2021 LTSC..."
(
    echo ^<Configuration^>
    echo   ^<Add OfficeClientEdition="64" Channel="PerpetualVL2021" AllowCdnFallback="TRUE" ForceUpgrade="TRUE"^>
    echo     ^<Product ID="ProPlus2021Volume" PIDKEY="XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"^>
    echo       ^<Language ID="pt-br" /^>
    echo       ^<Language ID="en-us" /^>
    echo       ^<ExcludeApp ID="Groove" /^>
    echo       ^<ExcludeApp ID="OneDrive" /^>
    echo       ^<ExcludeApp ID="Teams" /^>
    echo       ^<ExcludeApp ID="Publisher" /^>
    echo       ^<ExcludeApp ID="Access" /^>
    echo     ^</Product^>
    echo   ^</Add^>
    echo   ^<Property Name="SharedComputerLicensing" Value="0" /^>
    echo   ^<Property Name="FORCEAPPSHUTDOWN" Value="TRUE" /^>
    echo   ^<Property Name="AUTOACTIVATE" Value="1" /^>
    echo   ^<Updates Enabled="TRUE" Channel="PerpetualVL2021" /^>
    echo   ^<RemoveMSI All="TRUE" /^>
    echo   ^<Display Level="None" AcceptEULA="TRUE" /^>
    echo   ^<Logging Level="Standard" Path="%LOG_DIR%" /^>
    echo ^</Configuration^>
) > "%ODT_CONFIG%"

call :LOG "[OK] configuration.xml gerado em %ODT_CONFIG%"

call :LOG "[4.3] Baixando arquivos de instalacao do Office 2021 LTSC (pode demorar 10-30 min)..."
"%ODT_SETUP%" /download "%ODT_CONFIG%" >> "!LOG_FILE!" 2>&1
if %ERRORLEVEL% EQU 0 (
    call :LOG "[OK] Download dos arquivos de instalacao concluido."
) else (
    call :LOG "[ERRO] Falha no download dos arquivos ODT (ExitCode: %ERRORLEVEL%)."
    exit /b 1
)

call :LOG "[4.4] Instalando Office 2021 LTSC..."
"%ODT_SETUP%" /configure "%ODT_CONFIG%" >> "!LOG_FILE!" 2>&1
if %ERRORLEVEL% EQU 0 (
    call :LOG "[OK] Office 2021 LTSC instalado com sucesso!"
) else (
    call :LOG "[ERRO] Falha na instalacao do Office 2021 (ExitCode: %ERRORLEVEL%)."
    exit /b 1
)

call :LOG "[4.5] Ativando Office (se chave KMS/MAK configurada)..."
if exist "%ProgramFiles%\Microsoft Office\Office16\OSPP.VBS" (
    cscript "%ProgramFiles%\Microsoft Office\Office16\OSPP.VBS" /act >> "!LOG_FILE!" 2>&1
    call :LOG "[OK] Ativacao tentada via OSPP.VBS."
)

:: ============================================================
:: FINALIZACAO
:: ============================================================
call :LOG ""
call :LOG "============================================"
call :LOG "ARTCRAFT OFFICE MIGRATION - CONCLUIDO COM SUCESSO"
call :LOG "Data final: %date% %time%"
call :LOG "Log completo: !LOG_FILE!"
call :LOG "Artefatos em: %ARTIFACT_DIR%"
call :LOG "============================================"

echo.
echo ============================================
echo ARTCRAFT OFFICE MIGRATION - CONCLUIDO
echo ============================================
echo Log: !LOG_FILE!
echo Artefatos: %ARTIFACT_DIR%
echo.
pause >nul
exit /b 0

:LOG
set "MSG=%~1"
echo [%date% %time%] %MSG%
echo [%date% %time%] %MSG% >> "!LOG_FILE!"
exit /b 0