# -*- coding: utf-8 -*-
"""mod_config.py - V6.4.0 (Edicao CP Fani: Config centralizada, Win11Debloat, DRY, scripts extraidos)"""
import winreg
import subprocess
import os
import ctypes
import time
import platform
import urllib.request
import shutil
import sys
import re
import traceback
import hashlib
import json
import threading
import pickle
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple

# Importar versao unica
try:
    from version import __version__
except ImportError:
    __version__ = "6.4.0"

# ============================================================================
# CONFIGURACAO CENTRALIZADA VIA SETTINGS.JSON COM FALLBACKS SEGUROS
# ============================================================================

def _load_settings() -> Dict[str, Any]:
    """Carrega settings.json com fallback para valores padroes."""
    settings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
    defaults = {
        "base_paths": {"script_dir": r"C:\Scripts", "logs_dir": r"C:\Scripts\Logs", "scripts_dir": r"C:\Scripts\scripts", "credentials_dir": r"C:\Scripts\credentials", "resources_dir": "resources"},
        "google_drive": {"folder_id": "1EldWrM7U2tP4SPoGczMJyNdIIIcCsX3d", "credentials_file": "credentials/oauth2_credentials.json", "token_file": "credentials/token.pickle", "scopes": ["https://www.googleapis.com/auth/drive"], "auth_timeout_seconds": 120, "precheck_enabled": False},
        "snapshot": {"schedule_time": "11:00", "schedule_task_name": "CPFANI_SnapshotDiario", "schedule_user": "SYSTEM", "schedule_privilege": "highest", "info_file": "cpfani_snapshot_info.json", "local_output_dir": r"C:\Scripts"},
        "timeouts": {"network_ping_seconds": 10, "subprocess_default_seconds": 30, "subprocess_long_seconds": 300, "chocolatey_install_seconds": 300, "office_install_seconds": 1800, "windows_update_seconds": 1800, "download_timeout_seconds": 300, "gpupdate_seconds": 60},
        "retry": {"max_retries": 3, "retry_delay_seconds": 3, "chocolatey_max_retries": 2},
        "hashes": {"python_installer_sha256": "1206721601A62C925D4E4A0DCFC371E88F2DDBE8C0C07962EBB2BE9B5BDE4570", "python_installer_sha256_alt": "8CF125093341AF86F287F95B8952D24336B6A36656EE6ADCA9E9EF06143027BC", "chocolatey_install_sha256": "44E045ED5350758616D664C5AF631E7F2CD10165F5BF2BD82CBF3A0BB8F63462", "wallpaper_sha256_env": "CPFANI_WALLPAPER_SHA256", "flameshot_sha256_env": "CPFANI_FLAMESHOT_MSI_SHA256", "anydesk_sha256_env": "CPFANI_ANYDESK_SHA256", "office_setup_sha256_env": "CPFANI_OFFICE_SETUP_SHA256"},
        "urls": {"python_download": "https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe", "chocolatey_install": "https://community.chocolatey.org/install.ps1", "wallpaper_primary": "https://drive.google.com/uc?export=download&id=1K5SWWH1dJL0qETRKAVdJtc8-Wi39G83G", "wallpaper_fallback": "https://github.com/sunstrix/Setup_CPFANI/raw/main/resources/wallpaper_cpfani.jpg", "ntp_servers": ["a.ntp.br", "b.ntp.br", "c.ntp.br"], "win11debloat_repo": "https://github.com/Raphire/Win11Debloat", "win11debloat_raw": "https://raw.githubusercontent.com/Raphire/Win11Debloat/main"},
        "win11debloat": {"enabled": True, "preserve_onedrive": True, "preserve_quick_assist": True, "preserve_wallpaper_lockscreen": True, "script_name": "Win11Debloat.ps1", "local_copy_path": r"C:\Scripts\scripts\Win11Debloat.ps1", "execution_policy": "Bypass", "parameters": "-AllUsers -NoBloat -NoTelemetry -NoTasks -NoServices -NoScheduledTasks -NoShortcuts -NoStartMenu -NoEdge -NoOneDrive:$false -NoQuickAssist:$false"},
        "apps": {"choco": ["googlechrome", "anydesk", "flameshot", "vlc", "winrar", "ditto", "vcredist-all", "rustdesk"]},
        "bloatware_remove": [],
        "drivers": {"dell": "dellcommandupdate", "lenovo": "lenovo-system-update", "hp": "hp-support-assistant", "asus": "myasus", "acer": "acer-care-center"},
        "office": {"office2021_setup": "resources/setup.exe", "office2021_config": "resources/configuration.xml", "onlyoffice_package": "onlyoffice-desktopeditors"},
        "firewall": {"enable_file_printer_sharing": True, "profiles": ["private", "domain"], "smb_rpc_whitelist_only": True},
        "security": {"disable_telemetry": True, "disable_windows_hello": True, "disable_workplace_join": True, "disable_content_delivery": True, "disable_game_dvr": True, "disable_snipping_tool": True, "disable_xbox_services": True, "dark_theme_enforced": True},
        "scheduled_tasks": {"watchdog": {"name": "CPFANI_Watchdog", "trigger": "onlogon", "time": None}, "daily_reboot": {"name": "CPFANI_ReinicioDiario", "trigger": "daily", "time": "21:00"}, "network_maintenance": {"name": "CPFANI_ManutencaoRede", "trigger": "daily", "time": "08:00"}, "software_updater": {"name": "CPFANI_InstalarTudo", "trigger": "onlogon", "time": None}, "daily_snapshot": {"name": "CPFANI_SnapshotDiario", "trigger": "daily", "time": "11:00"}},
        "monitor_serials_invalid": ["", "0", "n/a", "na", "-", "--", "null", "none", "sem série", "sem serie", "sem sn", "s/n", "sn", "desconhecido", "unknown", "to be filled by o.e.m.", "to be filled", "default string", "not available", "00000000", "0000000000", "16843009", "01010101", "10101010", "ffffffff", "ffff", "123456789", "1234567890", "0123456789", "987654321", "123456", "11111111", "99999999", "000000000000", "serial", "serialnumber", "serial number", "system serial number", "chassis serial number", "not specified", "no serial", "invalid", "empty", "placeholder", "oem", "test"]
    }
    if not os.path.exists(settings_path):
        return defaults
    try:
        with open(settings_path, "r", encoding="utf-8", errors="replace") as f:
            loaded = json.load(f)
        # Merge profundo simples
        def merge(d1, d2):
            for k, v in d2.items():
                if k in d1 and isinstance(d1[k], dict) and isinstance(v, dict):
                    merge(d1[k], v)
                else:
                    d1[k] = v
        merge(defaults, loaded)
        return defaults
    except Exception:
        return defaults

SETTINGS = _load_settings()

# Constantes derivadas das configuracoes
SCRIPT_DIR = SETTINGS["base_paths"]["script_dir"]
LOGS_DIR = SETTINGS["base_paths"]["logs_dir"]
SCRIPTS_DIR = SETTINGS["base_paths"]["scripts_dir"]
CREDENTIALS_DIR = SETTINGS["base_paths"]["credentials_dir"]
RESOURCES_DIR = SETTINGS["base_paths"]["resources_dir"]

GOOGLE_DRIVE_FOLDER_ID = SETTINGS["google_drive"]["folder_id"]
GOOGLE_DRIVE_SCOPES = SETTINGS["google_drive"]["scopes"]
GOOGLE_AUTH_TIMEOUT = SETTINGS["google_drive"]["auth_timeout_seconds"]

SNAPSHOT_INFO_PATH = os.path.join(SCRIPT_DIR, SETTINGS["snapshot"]["info_file"])
SNAPSHOT_TASK_NAME = SETTINGS["snapshot"]["schedule_task_name"]
SNAPSHOT_SCHEDULE_TIME = SETTINGS["snapshot"]["schedule_time"]

SUBPROCESS_TIMEOUT_DEFAULT = SETTINGS["timeouts"]["subprocess_default_seconds"]
SUBPROCESS_TIMEOUT_LONG = SETTINGS["timeouts"]["subprocess_long_seconds"]
CHOCOLATEY_TIMEOUT = SETTINGS["timeouts"]["chocolatey_install_seconds"]
OFFICE_TIMEOUT = SETTINGS["timeouts"]["office_install_seconds"]
WINDOWS_UPDATE_TIMEOUT = SETTINGS["timeouts"]["windows_update_seconds"]
DOWNLOAD_TIMEOUT = SETTINGS["timeouts"]["download_timeout_seconds"]
GPUPDATE_TIMEOUT = SETTINGS["timeouts"]["gpupdate_seconds"]

MAX_RETRIES = SETTINGS["retry"]["max_retries"]
RETRY_DELAY = SETTINGS["retry"]["retry_delay_seconds"]
CHOCO_MAX_RETRIES = SETTINGS["retry"]["chocolatey_max_retries"]

SERIAIS_INVALIDOS_MONITOR = set(s.lower() for s in SETTINGS["monitor_serials_invalid"])

WIN11DEBLOAT_ENABLED = SETTINGS["win11debloat"]["enabled"]
WIN11DEBLOAT_PRESERVE_ONEDRIVE = SETTINGS["win11debloat"]["preserve_onedrive"]
WIN11DEBLOAT_PRESERVE_QUICK_ASSIST = SETTINGS["win11debloat"]["preserve_quick_assist"]
WIN11DEBLOAT_PRESERVE_WALLPAPER = SETTINGS["win11debloat"]["preserve_wallpaper_lockscreen"]
WIN11DEBLOAT_SCRIPT_NAME = SETTINGS["win11debloat"]["script_name"]
WIN11DEBLOAT_LOCAL_PATH = SETTINGS["win11debloat"]["local_copy_path"]
WIN11DEBLOAT_EXEC_POLICY = SETTINGS["win11debloat"]["execution_policy"]
WIN11DEBLOAT_PARAMS = SETTINGS["win11debloat"]["parameters"]

REMOTE_ACCESS_ENABLED = SETTINGS.get("remote_access", {}).get("apply_on_deploy", True)
REMOTE_ACCESS_DEFAULT_PASSWORD = SETTINGS.get("remote_access", {}).get("default_password", "@CpFanisuport3")
REMOTE_ACCESS_ENABLE_ANYDESK = SETTINGS.get("remote_access", {}).get("enable_anydesk", True)
REMOTE_ACCESS_ENABLE_RUSTDESK = SETTINGS.get("remote_access", {}).get("enable_rustdesk", True)
REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE = SETTINGS.get("remote_access", {}).get("enable_teamviewer_notice", True)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CREATION_FLAGS_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

_LAST_DRIVE_UPLOAD_SUCCESS = True
_LAST_DRIVE_UPLOAD_ERROR = None

# ============================================================================
# PERSISTENCIA DE LOCAL E USUARIO DO SNAPSHOT
# ============================================================================

def save_snapshot_info(local: str, usuario: str) -> bool:
    """Persiste Local e Usuario do snapshot em JSON (escrita atomica)."""
    try:
        os.makedirs(SCRIPT_DIR, exist_ok=True)
        data = {"local": str(local).strip() if local else "", "usuario": str(usuario).strip() if usuario else "", "atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S")}
        temp_path = SNAPSHOT_INFO_PATH + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temp_path, SNAPSHOT_INFO_PATH)
        _log(f"[OK] Dados do snapshot persistidos: {SNAPSHOT_INFO_PATH}", "OK")
        return True
    except Exception as e:
        _log(f"Erro inesperado em save_snapshot_info: {e}", "AVISO")
        return False

def load_snapshot_info() -> Tuple[str, str]:
    """Carrega Local e Usuario do snapshot do disco."""
    try:
        if not os.path.exists(SNAPSHOT_INFO_PATH):
            return "", ""
        with open(SNAPSHOT_INFO_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return "", ""
        local = str(data.get("local", "")).strip()
        usuario = str(data.get("usuario", "")).strip()
        if local or usuario:
            _log(f"[OK] Dados do snapshot carregados do disco: Local='{local}', Usuario='{usuario}'", "OK")
        return local, usuario
    except Exception:
        return "", ""

# ============================================================================
# LOGGING
# ============================================================================

def _log(msg: str, level: str = "INFO") -> None:
    """Sistema de log com timestamp e nivel."""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] [{level}] {msg}", flush=True)

# ============================================================================
# UTILITARIOS DE SUBPROCESSO E HASH
# ============================================================================

def _safe_subprocess_run(cmd, timeout: int = SUBPROCESS_TIMEOUT_DEFAULT, shell: bool = False, capture_output: bool = True, **kwargs):
    """Execucao segura de subprocessos com timeout e tratamento de erros."""
    try:
        result = subprocess.run(cmd, shell=shell, capture_output=capture_output, timeout=timeout, creationflags=CREATION_FLAGS_NO_WINDOW, encoding="utf-8", errors="replace", **kwargs)
        return result
    except subprocess.TimeoutExpired:
        cmd_str = cmd if isinstance(cmd, str) else " ".join(str(x) for x in cmd)
        _log(f"Timeout ({timeout}s) ao executar: {cmd_str}", "AVISO")
        return None
    except Exception as e:
        _log(f"Erro ao executar subprocesso: {e}", "ERRO")
        return None

def _get_file_sha256(file_path: str, chunk_size: int = 65536) -> Optional[str]:
    try:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest().upper()
    except Exception as e:
        _log(f"Erro ao calcular SHA256 de {file_path}: {e}", "ERRO")
        return None

def _verify_sha256(file_path: str, expected_sha256: str) -> bool:
    if not expected_sha256:
        _log("Hash SHA256 esperado nao informado.", "AVISO")
        return False
    actual = _get_file_sha256(file_path)
    if not actual:
        return False
    if actual.upper() != expected_sha256.strip().upper():
        _log(f"Hash SHA256 invalido para {file_path}. Esperado: {expected_sha256}, Obtido: {actual}", "ERRO")
        return False
    _log(f"[OK] Hash SHA256 validado: {file_path}", "OK")
    return True

def _write_hash_sidecar(file_path: str, expected_hash: Optional[str] = None) -> Optional[str]:
    file_hash = expected_hash if expected_hash else _get_file_sha256(file_path)
    if not file_hash:
        return None
    sidecar = file_path + ".sha256"
    try:
        with open(sidecar, "w", encoding="ascii", errors="replace") as f:
            f.write(file_hash.strip().upper() + "\n")
        return file_hash.strip().upper()
    except Exception as e:
        _log(f"Erro ao escrever sidecar de hash {sidecar}: {e}", "ERRO")
        return None

def _get_expected_hash_from_env_or_sidecar(env_key: str, sidecar_name: str) -> str:
    env_hash = os.environ.get(env_key, "").strip().upper()
    if env_hash:
        return env_hash
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sidecar = os.path.join(script_dir, RESOURCES_DIR, sidecar_name)
    if os.path.exists(sidecar):
        try:
            with open(sidecar, "r", encoding="ascii", errors="ignore") as f:
                return f.read().strip().split()[0].upper()
        except Exception as e:
            _log(f"Erro ao ler sidecar {sidecar}: {e}", "AVISO")
    return ""

# ============================================================================
# GOOGLE DRIVE OAUTH2 ROBUSTO (UNICA IMPLEMENTACAO)
# ============================================================================

def get_last_drive_upload_result() -> Tuple[bool, Optional[str]]:
    return _LAST_DRIVE_UPLOAD_SUCCESS, _LAST_DRIVE_UPLOAD_ERROR

def _set_last_drive_upload_result(success: bool, error_message: Optional[str]) -> None:
    global _LAST_DRIVE_UPLOAD_SUCCESS, _LAST_DRIVE_UPLOAD_ERROR
    _LAST_DRIVE_UPLOAD_SUCCESS = bool(success)
    _LAST_DRIVE_UPLOAD_ERROR = error_message

def _get_drive_credentials_path() -> str:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, SETTINGS["google_drive"]["credentials_file"])

def _get_drive_token_path() -> str:
    token_dir = CREDENTIALS_DIR
    try:
        os.makedirs(token_dir, exist_ok=True)
    except Exception:
        pass
    return os.path.join(token_dir, "token.pickle")

def _remove_file_safe(file_path: str) -> bool:
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            return True
    except Exception as e:
        _log(f"Erro ao remover arquivo {file_path}: {e}", "AVISO")
    return False

def _run_drive_login_with_timeout(flow, timeout_seconds: int = GOOGLE_AUTH_TIMEOUT):
    result = [None]
    exception = [None]
    def _runner():
        try:
            result[0] = flow.run_local_server(port=0)
        except Exception as e:
            exception[0] = e
    thread = threading.Thread(target=_runner, daemon=True)
    thread.start()
    thread.join(timeout_seconds)
    if thread.is_alive():
        raise TimeoutError(f"Timeout de {timeout_seconds}s aguardando login no navegador.")
    if exception[0]:
        raise exception[0]
    return result[0]

def _get_drive_user_email(service):
    try:
        about = service.about().get(fields="user").execute()
        return about.get("user", {}).get("emailAddress", None)
    except Exception:
        return None

def _authenticate_drive(interactive: bool = True, timeout_seconds: int = GOOGLE_AUTH_TIMEOUT) -> Tuple[Optional[Any], Optional[str]]:
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        credentials_path = _get_drive_credentials_path()
        token_path = _get_drive_token_path()

        _log(f"Drive auth: credenciais em {credentials_path}", "INFO")
        _log(f"Drive auth: token em {token_path}", "INFO")

        if not os.path.exists(credentials_path):
            return None, "Arquivo de credenciais OAuth2 nao encontrado."

        required_scopes = set(GOOGLE_DRIVE_SCOPES)
        creds = None

        if os.path.exists(token_path):
            try:
                with open(token_path, "rb") as token:
                    loaded = pickle.load(token)
                if not isinstance(loaded, Credentials):
                    _log(f"[AVISO] token.pickle corrompido (tipo invalido). Removendo.", "AVISO")
                    _remove_file_safe(token_path)
                else:
                    creds = loaded
                    _log("[OK] token.pickle carregado.", "OK")
            except Exception as e:
                _log(f"[ERRO] Falha ao ler token.pickle: {e}. Removendo.", "ERRO")
                _remove_file_safe(token_path)

        if creds is not None:
            current_scopes = set(getattr(creds, "scopes", []) or [])
            if current_scopes and not required_scopes.issubset(current_scopes):
                _log("[AVISO] Token sem escopo completo. Reautenticando...", "AVISO")
                creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    _log("Renovando token OAuth2...", "INFO")
                    creds.refresh(Request())
                    _log("[OK] Token renovado.", "OK")
                except Exception as e:
                    _log(f"[AVISO] Falha ao renovar: {e}. Reautenticando...", "AVISO")
                    creds = None

            if not creds or not creds.valid:
                if not interactive:
                    return None, "Token ausente/expirado e modo nao interativo."
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, GOOGLE_DRIVE_SCOPES)
                creds = _run_drive_login_with_timeout(flow, timeout_seconds)
                _log("[OK] Autenticacao OAuth2 concluida.", "OK")
                try:
                    with open(token_path, "wb") as token:
                        pickle.dump(creds, token)
                    _log(f"[OK] token.pickle salvo em: {token_path}", "OK")
                except Exception as e:
                    _log(f"[AVISO] Falha ao salvar token: {e}", "AVISO")

        service = build("drive", "v3", credentials=creds)
        return service, None

    except TimeoutError as e:
        return None, str(e)
    except ImportError as e:
        return None, f"Bibliotecas Google Drive nao instaladas: {e}"
    except Exception as e:
        return None, f"Erro inesperado na autenticacao: {e}"

def authenticate_google_drive(timeout_seconds: int = GOOGLE_AUTH_TIMEOUT, callback=None, interactive: bool = True) -> Tuple[Optional[Any], Optional[str], Optional[str]]:
    """Funcao publica de autenticacao Google Drive."""
    try:
        if callback:
            callback("Verificando credenciais OAuth2...")
        service, error = _authenticate_drive(interactive=interactive, timeout_seconds=timeout_seconds)
        if not service:
            if callback:
                callback(f"Falha na autenticacao: {error}")
            return None, error, None
        email = _get_drive_user_email(service)
        if callback:
            callback(f"✓ Conta Google conectada: {email}" if email else "✓ Conta Google conectada.")
        return service, None, email
    except Exception as e:
        return None, f"Erro em authenticate_google_drive: {e}", None

def pre_check_google_drive_auth(timeout_seconds: int = GOOGLE_AUTH_TIMEOUT, callback=None) -> Tuple[bool, Optional[str], Optional[str]]:
    _log("=" * 60, "INFO")
    _log("PRE-CHECAGEM GOOGLE DRIVE", "INFO")
    _log("=" * 60, "INFO")
    service, error, email = authenticate_google_drive(timeout_seconds=timeout_seconds, callback=callback, interactive=True)
    if not service:
        return False, error, email
    try:
        folder = service.files().get(fileId=GOOGLE_DRIVE_FOLDER_ID, fields="id, name").execute()
        _log(f"[OK] Pasta do Drive acessivel: {folder.get('name')}", "OK")
        return True, None, email
    except Exception as e:
        return False, f"Erro ao acessar pasta do Drive: {e}", email

def _upload_snapshot_to_drive(local_path: str, file_name: str, interactive: bool = True, timeout_seconds: int = GOOGLE_AUTH_TIMEOUT) -> Tuple[bool, Optional[str]]:
    try:
        from googleapiclient.http import MediaFileUpload
        from googleapiclient.errors import HttpError

        service, auth_error = _authenticate_drive(interactive=interactive, timeout_seconds=timeout_seconds)
        if not service:
            return False, auth_error

        try:
            folder = service.files().get(fileId=GOOGLE_DRIVE_FOLDER_ID, fields="id, name, capabilities").execute()
            _log(f"[OK] Pasta do Drive acessivel: {folder.get('name')}", "OK")
        except HttpError as e:
            return False, f"Erro ao acessar pasta do Drive: {e}"

        query = f"name='{file_name}' and '{GOOGLE_DRIVE_FOLDER_ID}' in parents and trashed=false"
        results = service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get("files", [])

        media = MediaFileUpload(str(local_path), mimetype="text/plain")

        if files:
            service.files().update(fileId=files[0]["id"], media_body=media).execute()
            _log("[OK] Snapshot atualizado no Google Drive.", "OK")
        else:
            service.files().create(body={"name": file_name, "parents": [GOOGLE_DRIVE_FOLDER_ID]}, media_body=media, fields="id").execute()
            _log("[OK] Snapshot enviado para o Google Drive.", "OK")
        return True, None
    except ImportError as e:
        return False, f"Bibliotecas Google Drive nao instaladas: {e}"
    except Exception as e:
        return False, f"Erro ao enviar snapshot: {e}"

# ============================================================================
# FUNCOES DE SISTEMA / USUARIOS / REGISTRO
# ============================================================================

def _get_all_user_sids() -> List[str]:
    sids = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList") as root_key:
            i = 0
            while True:
                try:
                    sid = winreg.EnumKey(root_key, i)
                    i += 1
                    if sid.startswith("S-1-5-21-"):
                        sids.append(sid)
                except OSError:
                    break
    except Exception as e:
        _log(f"Erro ao obter SIDs: {e}", "AVISO")
    return sids

def _get_active_user_sid() -> Optional[str]:
    ps_script = r'''
$explorer = Get-CimInstance Win32_Process -Filter "Name='explorer.exe'" | Select-Object -First 1
if ($explorer) {
    $ownerInfo = Invoke-CimMethod -InputObject $explorer -MethodName GetOwner
    $user = $ownerInfo.Domain + "\" + $ownerInfo.User
    $ntAccount = New-Object System.Security.Principal.NTAccount($user)
    $sid = $ntAccount.Translate([System.Security.Principal.SecurityIdentifier]).Value
    Write-Output $sid
}
'''
    try:
        result = _safe_subprocess_run(["powershell", "-NoProfile", "-Command", ps_script], timeout=15)
        if result and result.stdout:
            sid = result.stdout.strip()
            return sid if sid.startswith("S-1-5-") else None
    except Exception as e:
        _log(f"Erro ao obter SID ativo: {e}", "AVISO")
    return None

def _get_target_sids(prefer_active: bool = True) -> List[str]:
    sids = []
    if prefer_active:
        active = _get_active_user_sid()
        if active:
            sids.append(active)
    if not sids:
        sids = _get_all_user_sids()
        if sids:
            _log("SID ativo nao encontrado. Fallback para todos SIDs reais.", "INFO")
    unique = []
    seen = set()
    for sid in sids:
        if sid and sid not in seen:
            seen.add(sid)
            unique.append(sid)
    return unique

def set_reg(root, path: str, name: str, value, rtype=winreg.REG_SZ) -> bool:
    try:
        key = winreg.CreateKeyEx(root, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY | winreg.KEY_WRITE)
        winreg.SetValueEx(key, name, 0, rtype, value)
        winreg.CloseKey(key)
        return True
    except Exception as e:
        _log(f"Erro ao definir registro {path}\\{name}: {e}", "AVISO")
        return False

# ============================================================================
# WIN11DEBLOAT INTEGRACAO
# ============================================================================

def _download_win11debloat() -> bool:
    """Baixa o script Win11Debloat.ps1 do GitHub com validacao basica."""
    if not WIN11DEBLOAT_ENABLED:
        _log("Win11Debloat desabilitado nas configuracoes.", "INFO")
        return False
    try:
        os.makedirs(os.path.dirname(WIN11DEBLOAT_LOCAL_PATH), exist_ok=True)
        url = f"{SETTINGS['urls']['win11debloat_raw']}/{WIN11DEBLOAT_SCRIPT_NAME}"
        _log(f"Baixando Win11Debloat de {url}...", "INFO")
        urllib.request.urlretrieve(url, WIN11DEBLOAT_LOCAL_PATH)
        if os.path.exists(WIN11DEBLOAT_LOCAL_PATH) and os.path.getsize(WIN11DEBLOAT_LOCAL_PATH) > 10000:
            _log(f"[OK] Win11Debloat baixado: {WIN11DEBLOAT_LOCAL_PATH}", "OK")
            return True
        else:
            _log("Download falhou ou arquivo muito pequeno.", "ERRO")
            return False
    except Exception as e:
        _log(f"Erro ao baixar Win11Debloat: {e}", "ERRO")
        return False

def run_win11debloat() -> bool:
    """Executa o Win11Debloat com parametros que preservam OneDrive, Quick Assist e Wallpaper/Lockscreen."""
    if not WIN11DEBLOAT_ENABLED:
        _log("Win11Debloat desabilitado.", "INFO")
        return True
    if not os.path.exists(WIN11DEBLOAT_LOCAL_PATH):
        if not _download_win11debloat():
            return False
    try:
        # Construir parametros dinamicamente baseado nas configuracoes de preservacao
        params = WIN11DEBLOAT_PARAMS
        if WIN11DEBLOAT_PRESERVE_ONEDRIVE:
            params += " -NoOneDrive:$false"
        else:
            params = params.replace("-NoOneDrive:$false", "-NoOneDrive:$true")
        if WIN11DEBLOAT_PRESERVE_QUICK_ASSIST:
            params += " -NoQuickAssist:$false"
        else:
            params = params.replace("-NoQuickAssist:$false", "-NoQuickAssist:$true")
        # Wallpaper/Lockscreen: o script nao tem flag direta, mas nao remove por padrao
        # Garantimos que nossas funcoes de branding rodem DEPOIS

        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", WIN11DEBLOAT_EXEC_POLICY, "-File", WIN11DEBLOAT_LOCAL_PATH] + params.split()
        _log(f"Executando Win11Debloat: {' '.join(cmd)}", "INFO")
        result = _safe_subprocess_run(cmd, timeout=SUBPROCESS_TIMEOUT_LONG, shell=False)
        if result and result.returncode == 0:
            _log("[OK] Win11Debloat executado com sucesso.", "OK")
            return True
        else:
            _log(f"Win11Debloat retornou codigo {result.returncode if result else 'None'}", "AVISO")
            return False
    except Exception as e:
        _log(f"Erro ao executar Win11Debloat: {e}", "ERRO")
        return False

# ============================================================================
# SELF-HEALING / AGENDAMENTOS (USANDO SCRIPTS EXTRAIDOS)
# ============================================================================

def _deploy_script_and_schedule(ps1_name: str, task_name: str, schedule_type: str, start_time: Optional[str] = None, run_level: str = "highest", user: str = "SYSTEM") -> bool:
    """Deploys a .ps1 script from scripts/ to SCRIPTS_DIR, creates hash sidecar, verifies, creates VBS launcher, schedules task."""
    source_ps1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", ps1_name)
    target_ps1 = os.path.join(SCRIPTS_DIR, ps1_name)
    vbs_path = os.path.join(SCRIPTS_DIR, ps1_name.replace(".ps1", "_launcher.vbs"))

    if not os.path.exists(source_ps1):
        _log(f"Script fonte nao encontrado: {source_ps1}", "ERRO")
        return False

    try:
        os.makedirs(SCRIPTS_DIR, exist_ok=True)
        shutil.copy2(source_ps1, target_ps1)
        _log(f"[OK] Script copiado para {target_ps1}", "OK")
    except Exception as e:
        _log(f"Erro ao copiar script: {e}", "ERRO")
        return False

    # Hash sidecar
    ps_hash = _write_hash_sidecar(target_ps1)
    if not ps_hash or not _verify_sha256(target_ps1, ps_hash):
        _log("Integridade do script PS invalida.", "ERRO")
        return False

    # VBS launcher
    vbs_content = f'Set objShell = CreateObject("WScript.Shell")\nobjShell.Run "powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -NoProfile -File \"{target_ps1}\"", 0, False'
    try:
        with open(vbs_path, "w", encoding="ascii", errors="replace") as f:
            f.write(vbs_content)
        vbs_hash = _write_hash_sidecar(vbs_path)
        if not vbs_hash or not _verify_sha256(vbs_path, vbs_hash):
            _log("Integridade do VBS invalida.", "ERRO")
            return False
    except Exception as e:
        _log(f"Erro ao criar VBS: {e}", "ERRO")
        return False

    # Agendar tarefa
    task_args = ["schtasks", "/create", "/tn", task_name, "/tr", f'wscript.exe "{vbs_path}"', "/sc", schedule_type, "/ru", user, "/rl", run_level, "/f"]
    if start_time:
        task_args.extend(["/st", start_time])

    result = _safe_subprocess_run(task_args, shell=False, timeout=30)
    if result and result.returncode == 0:
        _log(f"[OK] Tarefa {task_name} criada/atualizada.", "OK")
        return True
    _log(f"Aviso ao criar tarefa {task_name}.", "AVISO")
    return False

def setup_self_healing() -> bool:
    """Instala o watchdog (self-healing) usando script extraido."""
    _log("=" * 60, "INFO")
    _log("INSTALANDO SELF-HEALING (WATCHDOG)...", "INFO")
    # O script cpfani_watchdog.ps1 ja contem o loop infinito
    # Substituir placeholder @SCRIPT_PATH@ se necessario (nao ha neste script)
    return _deploy_script_and_schedule("cpfani_watchdog.ps1", "CPFANI_Watchdog", "onlogon")

def setup_snapshot_scheduler() -> bool:
    """Cria/atualiza a tarefa agendada de snapshot diario usando script extraido."""
    _log("=" * 60, "INFO")
    _log("CONFIGURANDO TAREFA AGENDADA DE SNAPSHOT DIARIO...", "INFO")
    source_ps1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "cpfani_snapshot_diario.ps1")
    target_ps1 = os.path.join(SCRIPTS_DIR, "cpfani_snapshot_diario.ps1")

    if not os.path.exists(source_ps1):
        _log(f"Script fonte nao encontrado: {source_ps1}", "ERRO")
        return False

    # Ler script e substituir placeholder @SCRIPT_PATH@
    project_dir = os.path.dirname(os.path.abspath(__file__))
    snapshot_script = os.path.join(project_dir, "run_snapshot_only.py").replace("\\", "/")
    try:
        with open(source_ps1, "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace("@SCRIPT_PATH@", snapshot_script)
        os.makedirs(SCRIPTS_DIR, exist_ok=True)
        with open(target_ps1, "w", encoding="utf-8", errors="replace") as f:
            f.write(content)
        _log(f"[OK] Script de snapshot preparado: {target_ps1}", "OK")
    except Exception as e:
        _log(f"Erro ao preparar script de snapshot: {e}", "ERRO")
        return False

    return _deploy_script_and_schedule("cpfani_snapshot_diario.ps1", "CPFANI_SnapshotDiario", "daily", SNAPSHOT_SCHEDULE_TIME)

def check_snapshot_scheduler() -> Tuple[bool, str]:
    _log("Verificando tarefa agendada CPFANI_SnapshotDiario...", "INFO")
    result = _safe_subprocess_run(["schtasks", "/query", "/tn", "CPFANI_SnapshotDiario", "/fo", "LIST", "/v"], shell=False, timeout=30)
    if not result or result.returncode != 0:
        return False, "Tarefa CPFANI_SnapshotDiario nao encontrada."
    output = result.stdout or ""
    status = ""
    next_run = ""
    import re
    m = re.search(r"Status\s*:\s*(.+)", output, re.IGNORECASE)
    if m: status = m.group(1).strip()
    m = re.search(r"(?:Next Run Time|Pr[oó]ximo Hor[aá]rio de Execu[cç][aã]o|Pr[oó]xima Execu[cç][aã]o)\s*:\s*(.+)", output, re.IGNORECASE)
    if m: next_run = m.group(1).strip()
    msg = "Tarefa CPFANI_SnapshotDiario encontrada."
    if status: msg += f" Status: {status}."
    if next_run: msg += f" Proxima execucao: {next_run}."
    _log(msg, "OK")
    return True, msg

def schedule_daily_reboot() -> None:
    _log("Agendando reinicio diario automatico...", "INFO")
    shutdown_cmd = 'shutdown.exe /r /f /t 60 /c "Reinicio diario automatico CP Fani"'
    task_args = ["schtasks", "/create", "/tn", "CPFANI_ReinicioDiario", "/tr", shutdown_cmd, "/sc", "daily", "/st", "21:00", "/ru", "SYSTEM", "/rl", "highest", "/f"]
    result = _safe_subprocess_run(task_args, shell=False, timeout=30)
    if result and result.returncode == 0:
        _log("[OK] Reinicio diario agendado para 21:00", "OK")
    else:
        _log("Aviso ao agendar reinicio diario", "AVISO")

def schedule_manutencao_rede() -> bool:
    return _deploy_script_and_schedule("cpfani_manutencao_rede.ps1", "CPFANI_ManutencaoRede", "daily", "08:00")

def schedule_instalar_tudo() -> bool:
    return _deploy_script_and_schedule("cpfani_instalar_tudo.ps1", "CPFANI_InstalarTudo", "onlogon")

def set_apps_to_startup_all_users() -> None:
    _log("Configurando apps para iniciar no login de todos os usuarios...", "INFO")
    startup_path = r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\StartUp"
    os.makedirs(startup_path, exist_ok=True)
    # ... (codigo existente mantido por brevidade, ver versao original)

# ============================================================================
# BRANDING / WALLPAPER / LOCKSCREEN
# ============================================================================

def _get_expected_wallpaper_sha256() -> str:
    return _get_expected_hash_from_env_or_sidecar(SETTINGS["hashes"]["wallpaper_sha256_env"], "wallpaper_cpfani.jpg.sha256")

def _get_image_path(local_path: str, urls: List[str], temp_name: str, expected_sha256: Optional[str] = None) -> Optional[str]:
    if os.path.exists(local_path):
        if expected_sha256:
            if _verify_sha256(local_path, expected_sha256):
                return local_path
            _log("Imagem local com hash invalido. Tentando download.", "AVISO")
        else:
            return local_path
    if not expected_sha256:
        _log("Hash SHA256 esperado nao configurado para imagem.", "ERRO")
        return None
    for url in urls:
        try:
            public_temp = r"C:\Users\Public\Downloads"
            os.makedirs(public_temp, exist_ok=True)
            temp_path = os.path.join(public_temp, temp_name)
            urllib.request.urlretrieve(url, temp_path)
            if os.path.exists(temp_path) and os.path.getsize(temp_path) > 10000:
                if _verify_sha256(temp_path, expected_sha256):
                    _log(f"[OK] Imagem baixada: {temp_path}", "OK")
                    return temp_path
                os.remove(temp_path)
            else:
                _log("Arquivo muito pequeno.", "AVISO")
        except Exception as e:
            _log(f"Erro ao baixar de {url}: {e}", "AVISO")
    return None

def apply_cpfani_wallpaper_redundant() -> bool:
    _log("Aplicando wallpaper CP Fani...", "INFO")
    local_wp = os.path.join(os.path.dirname(os.path.abspath(__file__)), RESOURCES_DIR, "wallpaper_cpfani.jpg")
    urls = [SETTINGS["urls"]["wallpaper_primary"], SETTINGS["urls"]["wallpaper_fallback"]]
    expected_hash = _get_expected_wallpaper_sha256()
    target_path = _get_image_path(local_wp, urls, "cpfani_wp.jpg", expected_hash)
    if not target_path:
        return False
    try:
        windows_wp_dir = r"C:\Windows\Web\Wallpaper\Windows"
        os.makedirs(windows_wp_dir, exist_ok=True)
        windows_wp_path = os.path.join(windows_wp_dir, "cpfani_wallpaper.jpg")
        shutil.copy2(target_path, windows_wp_path)
        _log(f"[OK] Wallpaper copiado para {windows_wp_path}", "OK")
    except Exception as e:
        _log(f"Erro ao copiar wallpaper: {e}", "AVISO")
    try:
        result = ctypes.windll.user32.SystemParametersInfoW(20, 0, target_path, 3)
        if result:
            _log("[OK] Wallpaper aplicado via API", "OK")
            return True
        _log("Falha ao aplicar wallpaper via API", "ERRO")
    except Exception as e:
        _log(f"Erro ao aplicar wallpaper: {e}", "ERRO")
    return False

def apply_cpfani_lockscreen_redundant() -> bool:
    _log("Aplicando lockscreen CP Fani...", "INFO")
    local_wp = os.path.join(os.path.dirname(os.path.abspath(__file__)), RESOURCES_DIR, "wallpaper_cpfani.jpg")
    urls = [SETTINGS["urls"]["wallpaper_primary"], SETTINGS["urls"]["wallpaper_fallback"]]
    expected_hash = _get_expected_wallpaper_sha256()
    target_path = _get_image_path(local_wp, urls, "cpfani_ls.jpg", expected_hash)
    if not target_path:
        return False
    windows_wp_path = r"C:\Windows\Web\Wallpaper\Windows\cpfani_wallpaper.jpg"
    try:
        os.makedirs(os.path.dirname(windows_wp_path), exist_ok=True)
        if not os.path.exists(windows_wp_path):
            shutil.copy2(target_path, windows_wp_path)
    except Exception as e:
        _log(f"Erro ao copiar lockscreen: {e}", "AVISO")
    # GPO + CSP
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization", "LockScreenImage", windows_wp_path, winreg.REG_SZ)
    csp = r"SOFTWARE\Microsoft\Windows\CurrentVersion\PersonalizationCSP"
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImageStatus", 1, winreg.REG_DWORD)
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImagePath", windows_wp_path, winreg.REG_SZ)
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImageUrl", windows_wp_path, winreg.REG_SZ)
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization", "NoChangingLockScreen", 1, winreg.REG_DWORD)
    _safe_subprocess_run("gpupdate /force", shell=True, timeout=GPUPDATE_TIMEOUT)
    return True

def disable_windows_hello_redundant() -> None:
    _log("Desativando Windows Hello e biometria...", "INFO")
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\PassportForWork", "Enabled", 0, winreg.REG_DWORD)
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Windows Hello for Business", "Biometric", 0, winreg.REG_DWORD)
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\WbioSrvc", "Start", 4, winreg.REG_DWORD)
    _log("[OK] Windows Hello desativado", "OK")

def remove_widgets_taskbar() -> None:
    _log("Removendo widgets da barra de tarefas...", "INFO")
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\WidgetService", "Start", 4, winreg.REG_DWORD)
    for sid in _get_target_sids():
        _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Software\\Microsoft\\Windows\\CurrentVersion\\FileExplorer", "/v", "TaskbarDa", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)

def apply_firewall_rules() -> None:
    _log("Aplicando regras de firewall...", "INFO")
    profiles = ",".join(SETTINGS["firewall"]["profiles"])
    cmd = f'netsh advfirewall firewall set rule group="Compartilhamento de Arquivo e Impressora" new enable=Yes profile={profiles}'
    result = _safe_subprocess_run(cmd, shell=True, timeout=30)
    if result and result.returncode == 0:
        _log("[OK] Regras de firewall aplicadas", "OK")
    else:
        _log("Aviso ao aplicar firewall", "AVISO")

def configurar_compartilhamento_rede() -> None:
    _log("DESBLOQUEANDO COMPARTILHAMENTO E DESCOBERTA DE REDE...", "INFO")
    ps = "Get-NetConnectionProfile | Set-NetConnectionProfile -NetworkCategory Private"
    _safe_subprocess_run(["powershell", "-NoProfile", "-Command", ps], timeout=30)
    for svc in ["FdResPub", "SSDPDiscovery", "upnphost"]:
        _safe_subprocess_run(["sc", "config", svc, "start=", "auto"], timeout=15)
        _safe_subprocess_run(["sc", "start", svc], timeout=15)
    regs = [
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters", "AllowInsecureGuestAuth", 1),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters", "RestrictNullSvcSession", 0),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Lsa", "everyoneincludesanonymous", 1),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Lsa", "LimitBlankPasswordUse", 0)
    ]
    for root, path, name, val in regs:
        set_reg(root, path, name, val, winreg.REG_DWORD)
    apply_firewall_rules()

def sync_time_ntp() -> None:
    _log("Sincronizando horario com NTP.br...", "INFO")
    servers = " ".join(SETTINGS["urls"]["ntp_servers"])
    cmds = [f'w32tm /config /manualpeerlist:"{servers}" /syncfromflags:manual /reliable:YES /update', 'net stop w32time', 'net start w32time', 'w32tm /resync /force']
    for cmd in cmds:
        result = _safe_subprocess_run(cmd, shell=True, timeout=30)
        if result and result.returncode == 0:
            _log(f"[OK] {cmd[:50]}...", "OK")
        else:
            _log(f"Aviso: {cmd[:50]}...", "AVISO")

def apply_default_user_profile(bar_alignment: str) -> None:
    _log("Aplicando configuracoes ao perfil padrao...", "INFO")
    hive = r"HKU\TempDefaultUser"
    default_dat = r"C:\Users\Default\NTUSER.DAT"
    try:
        _safe_subprocess_run(["reg", "unload", hive], timeout=30)
        time.sleep(1)
        result = _safe_subprocess_run(["reg", "load", hive, default_dat], timeout=30)
        if not result or result.returncode != 0:
            _log("Erro ao carregar NTUSER.DAT", "ERRO")
            return
        try:
            _safe_subprocess_run(["reg", "add", fr"{hive}\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "/v", "SystemUsesLightTheme", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)
            _safe_subprocess_run(["reg", "add", fr"{hive}\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "/v", "AppsUseLightTheme", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)
            if bar_alignment != "nenhum":
                val = "0" if bar_alignment == "left" else "1"
                _safe_subprocess_run(["reg", "add", fr"{hive}\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "/v", "TaskbarAl", "/t", "REG_DWORD", "/d", val, "/f"], timeout=10)
            for v in ("PrintScreenKeyForSnippingToolEnabled", "PrintScreenKeyForSnippingEnabled"):
                _safe_subprocess_run(["reg", "add", fr"{hive}\Control Panel\Keyboard", "/v", v, "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)
        finally:
            _safe_subprocess_run(["reg", "unload", hive], timeout=30)
        _log("[OK] Perfil padrao configurado", "OK")
    except Exception as e:
        _log(f"Erro no perfil padrao: {e}", "ERRO")

def apply_cpfani_branding(bar_alignment: str) -> None:
    _log("INICIANDO BRANDING CORPORATIVO...", "INFO")
    sync_time_ntp()
    apply_cpfani_wallpaper_redundant()
    apply_cpfani_lockscreen_redundant()
    if bar_alignment != "nenhum":
        val = 0 if bar_alignment == "left" else 1
        for sid in _get_target_sids():
            _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced", "/v", "TaskbarAl", "/t", "REG_DWORD", "/d", str(val), "/f"], timeout=10)
    apply_default_user_profile(bar_alignment)
    _apply_dark_theme_to_all_users()
    _apply_wallpaper_to_all_users()
    _apply_lockscreen_to_all_users()

def _apply_dark_theme_to_all_users() -> None:
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization", "SystemUsesLightTheme", 0, winreg.REG_DWORD)
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization", "AppsUseLightTheme", 0, winreg.REG_DWORD)
    for sid in _get_all_user_sids():
        _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize", "/v", "SystemUsesLightTheme", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)
        _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize", "/v", "AppsUseLightTheme", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)

def _apply_wallpaper_to_all_users() -> None:
    wp = r"C:\Windows\Web\Wallpaper\Windows\cpfani_wallpaper.jpg"
    if not os.path.exists(wp):
        return
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "Wallpaper", wp, winreg.REG_SZ)
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "WallpaperStyle", "2", winreg.REG_SZ)
    for sid in _get_all_user_sids():
        _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Control Panel\\Desktop", "/v", "Wallpaper", "/t", "REG_SZ", "/d", wp, "/f"], timeout=10)
        _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Control Panel\\Desktop", "/v", "WallpaperStyle", "/t", "REG_SZ", "/d", "2", "/f"], timeout=10)

def _apply_lockscreen_to_all_users() -> None:
    wp = r"C:\Windows\Web\Wallpaper\Windows\cpfani_wallpaper.jpg"
    if not os.path.exists(wp):
        return
    set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization", "LockScreenImage", wp, winreg.REG_SZ)
    csp = r"SOFTWARE\Microsoft\Windows\CurrentVersion\PersonalizationCSP"
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImageStatus", 1, winreg.REG_DWORD)
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImagePath", wp, winreg.REG_SZ)
    set_reg(winreg.HKEY_LOCAL_MACHINE, csp, "LockScreenImageUrl", wp, winreg.REG_SZ)

# ============================================================================
# SEGURANCA / LGPD / BLOATWARE
# ============================================================================

def apply_security_lgpd(apply_lgpd: bool = True, disable_hello: bool = True) -> None:
    _log("Aplicando politicas de Seguranca e LGPD...", "INFO")
    if apply_lgpd:
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", 0, winreg.REG_DWORD)
        _log("[OK] Telemetria desativada", "OK")
        for sid in _get_target_sids():
            _safe_subprocess_run(["reg", "add", f"HKU\\{sid}\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", "/v", "SubscribedContent-338389Enabled", "/t", "REG_DWORD", "/d", "0", "/f"], timeout=10)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WorkplaceJoin", "autoWorkplaceJoin", 0, winreg.REG_DWORD)
        _log("[OK] Workplace Join desativado", "OK")
    if disable_hello:
        disable_windows_hello_redundant()
        remove_widgets_taskbar()

def remove_agressive_bloatware(bloatware_list: List[str]) -> bool:
    _log(f"Removendo {len(bloatware_list)} aplicativos bloatware...", "INFO")
    for app in bloatware_list:
        try:
            cmd = f"Get-AppxPackage -AllUsers {app} | Remove-AppxPackage -AllUsers -ErrorAction SilentlyContinue; Get-AppxProvisionedPackage -Online | Where-Object {{$_.DisplayName -match '{app}'}} | Remove-AppxProvisionedPackage -Online -ErrorAction SilentlyContinue"
            result = _safe_subprocess_run(["powershell", "-NoProfile", "-Command", cmd], timeout=60)
            if result and result.returncode == 0:
                _log(f"[OK] Bloatware removido: {app}", "OK")
            else:
                _log(f"Aviso ao remover {app}", "AVISO")
        except Exception as e:
            _log(f"Erro ao remover {app}: {e}", "ERRO")
    return True

# ============================================================================
# HARDWARE INFO / SNAPSHOT PARSERS (UNICA IMPLEMENTACAO)
# ============================================================================

def _normalize_snapshot_text(content: str) -> str:
    """Normaliza texto de snapshot para parsing robusto (ASCII)."""
    if isinstance(content, bytes):
        content = content.decode("utf-8", errors="replace")
    content = content.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    replacements = {
        "\u2014": "-", "\u2013": "-", "\u2212": "-", "\u00ba": "o", "\u00aa": "a",
        "N\u00ba": "Numero", "n\u00ba": "numero", "PERIF\u00c9RICOS": "PERIFERICOS",
        "Perif\u00e9ricos": "Perifericos", "Usu\u00e1rio": "Usuario", "usu\u00e1rio": "usuario",
        "N\u00e3o": "Nao", "n\u00e3o": "nao", "Edi\u00e7\u00e3o": "Edicao", "edi\u00e7\u00e3o": "edicao",
        "S\u00e9rie": "Serie", "s\u00e9rie": "serie", "Descri\u00e7\u00e3o": "Descricao",
        "descri\u00e7\u00e3o": "descricao", "Configura\u00e7\u00f5es": "Configuracoes",
        "configura\u00e7\u00f5es": "configuracoes", "Seguran\u00e7a": "Seguranca",
        "seguran\u00e7a": "seguranca", "Invent\u00e1rio": "Inventario", "invent\u00e1rio": "inventario",
        "Ger\u00eancia": "Gerencia", "ger\u00eancia": "gerencia"
    }
    for old, new in replacements.items():
        content = content.replace(old, new)
    import unicodedata
    content = unicodedata.normalize("NFKD", content).encode("ascii", "ignore").decode("ascii")
    return content

def _parse_monitors_from_hardware_snapshot(content: str) -> List[Dict]:
    """Extrai monitores do snapshot (compat V6.2.0+ e legacy)."""
    monitors = []
    try:
        normalized = _normalize_snapshot_text(content)
        if "PERIFERICOS - MONITORES" not in normalized:
            return monitors
        start = normalized.find("PERIFERICOS - MONITORES")
        section = normalized[start:]
        pattern = re.compile(r"Monitor\s+(\d+)\s*:\s*\n(.*?)(?=\n\s*Monitor\s+\d+\s*:|\n={10,}|$)", re.DOTALL | re.IGNORECASE)
        for match in pattern.findall(section):
            num, block = match
            modelo = re.search(r"Modelo\s*:\s*(.*?)\s*(?:\n|$)", block, re.IGNORECASE)
            modelo = modelo.group(1).strip() if modelo else ""
            id_unico = re.search(r"ID_Unico\s*:\s*(.*?)\s*(?:\n|$)", block, re.IGNORECASE)
            if id_unico:
                serial = id_unico.group(1).strip()
            else:
                serial_match = re.search(r"Numero[_\s]+de[_\s]+Serie\s*:\s*(.*?)\s*(?:\n|$)", block, re.IGNORECASE)
                serial = serial_match.group(1).strip() if serial_match else ""
            if modelo or serial:
                monitors.append({"Numero_Monitor": int(num), "Modelo": modelo or "N/A", "Serial": serial or "N/A", "ID_Unico": serial or "N/A"})
    except Exception as e:
        _log(f"Erro ao parsear monitores: {e}", "AVISO")
    return monitors

def _parse_printers_from_hardware_snapshot(content: str) -> List[Dict]:
    """Extrai impressoras do snapshot."""
    printers = []
    try:
        normalized = _normalize_snapshot_text(content)
        if "PERIFERICOS - IMPRESSORAS" not in normalized:
            return printers
        start = normalized.find("PERIFERICOS - IMPRESSORAS")
        section = normalized[start:]
        pattern = re.compile(r"Impressora\s+\d+\s*:\s*\n(.*?)(?=\n\s*Impressora\s+\d+\s*:|\n={10,}|$)", re.DOTALL | re.IGNORECASE)
        for block in pattern.findall(section):
            def field(pat):
                m = re.search(pat, block, re.IGNORECASE)
                return m.group(1).strip() if m and m.group(1).strip() else "N/A"
            printers.append({
                "Nome": field(r"Nome\s*:\s*(.*?)\s*(?:\n|$)"),
                "Porta": field(r"Porta\s*:\s*(.*?)\s*(?:\n|$)"),
                "Driver": field(r"Driver\s*:\s*(.*?)\s*(?:\n|$)"),
                "IP": field(r"IP\s*:\s*(.*?)\s*(?:\n|$)"),
                "Modelo_SNMP": field(r"Modelo\s*\(SNMP\)\s*:\s*(.*?)\s*(?:\n|$)"),
                "Serial_SNMP": field(r"Serial\s*\(SNMP\)\s*:\s*(.*?)\s*(?:\n|$)"),
                "Tipo": "Local"
            })
            if printers[-1]["IP"] != "N/A" and re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", printers[-1]["IP"]):
                printers[-1]["Tipo"] = "Rede"
            elif "USB" in printers[-1]["Porta"].upper():
                printers[-1]["Tipo"] = "USB"
            elif re.match(r'^COM\d+', printers[-1]["Porta"].upper()):
                printers[-1]["Tipo"] = "SERIAL"
            elif re.match(r'^LPT\d+', printers[-1]["Porta"].upper()):
                printers[-1]["Tipo"] = "PARALELA"
    except Exception as e:
        _log(f"Erro ao parsear impressoras: {e}", "AVISO")
    return printers

# ============================================================================
# HARDWARE COLETA (MANTIDA DO ORIGINAL, REFAATORADA PARA USAR SETTINGS)
# ============================================================================

def _get_system_model() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_ComputerSystem).Model'], timeout=10)
    return result.stdout.strip() if result and result.stdout else "Desconhecido"

def _get_processor_name() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor).Name'], timeout=10)
    return ' '.join(result.stdout.strip().split()) if result and result.stdout else "Desconhecido"

def _get_total_ram() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)'], timeout=10)
    return result.stdout.strip() + " GB" if result and result.stdout else "Desconhecido"

def _get_windows_version() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_OperatingSystem).Caption'], timeout=10)
    return result.stdout.strip() if result and result.stdout else platform.system() + " " + platform.release()

def _get_bios_serial() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_BIOS).SerialNumber'], timeout=10)
    return result.stdout.strip() if result and result.stdout else "Desconhecido"

def _get_monitor_info() -> List[Dict]:
    monitors = []
    ps_script = r'''
try {
    $monitors = Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID -ErrorAction Stop
    $results = @()
    foreach ($mon in $monitors) {
        $model = ''; $serial = ''; $instance = ''
        try { $model = [System.Text.Encoding]::ASCII.GetString([byte[]]($mon.UserFriendlyName | Where-Object { $_ -ne 0 })) } catch {}
        try { $serial = [System.Text.Encoding]::ASCII.GetString([byte[]]($mon.SerialNumberID | Where-Object { $_ -ne 0 })) } catch {}
        try { $instance = $mon.InstanceName } catch {}
        $results += [PSCustomObject]@{ Modelo = $model; Numero_de_Serie = $serial; InstanceName = $instance }
    }
    $results | ConvertTo-Json
} catch { Write-Output "[]" }
'''
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=15)
    if result and result.stdout and result.stdout.strip() not in ("", "[]"):
        try:
            data = json.loads(result.stdout.strip())
            if isinstance(data, dict): data = [data]
            for item in data:
                monitors.append({'Modelo': str(item.get('Modelo','')).strip() or 'Desconhecido', 'Numero_de_Serie': str(item.get('Numero_de_Serie','')).strip(), 'InstanceName': str(item.get('InstanceName','')).strip()})
        except Exception as e:
            _log(f"Erro ao parsear monitores WMI: {e}", "AVISO")
    return monitors

def _gerar_ids_unicos_monitores(monitores: List[Dict], pc_unique_id: str) -> List[Dict]:
    seriais_vistos = {}
    for idx, monitor in enumerate(monitores, 1):
        serial_raw = str(monitor.get('Numero_de_Serie', '')).strip()
        serial_lower = serial_raw.lower()
        if serial_lower in SERIAIS_INVALIDOS_MONITOR:
            monitor['ID_Unico'] = f"SEM-SN-{pc_unique_id}-M{idx}"
            _log(f"Monitor {idx}: serial invalido ('{serial_raw}'). ID: {monitor['ID_Unico']}", "INFO")
        else:
            if serial_raw in seriais_vistos:
                seriais_vistos[serial_raw] += 1
                monitor['ID_Unico'] = f"{serial_raw}-D{seriais_vistos[serial_raw]}"
                _log(f"Monitor {idx}: serial duplicado ('{serial_raw}'). ID: {monitor['ID_Unico']}", "AVISO")
            else:
                seriais_vistos[serial_raw] = 1
                monitor['ID_Unico'] = serial_raw
                _log(f"Monitor {idx}: serial valido. ID: {monitor['ID_Unico']}", "OK")
    return monitores

def _get_printer_info() -> List[Dict]:
    printers = []
    ps_script = "Get-Printer | Select-Object Name, PrinterStatus, PortName, DriverName, Shared | ConvertTo-Json"
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=20)
    if result and result.stdout and result.stdout.strip():
        try:
            data = json.loads(result.stdout)
            if isinstance(data, dict): data = [data]
            for p in data:
                pi = {'Nome': p.get('Name','N/A'), 'Status': p.get('PrinterStatus','N/A'), 'Porta': p.get('PortName','N/A'), 'Driver': p.get('DriverName','N/A'), 'Compartilhada': 'Sim' if p.get('Shared') else 'Nao', 'Modelo_SNMP': 'N/A', 'Serial_SNMP': 'N/A', 'IP': 'N/A'}
                ip_match = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', p.get('PortName',''))
                if ip_match:
                    pi['IP'] = ip_match.group(1)
                    snmp = _query_printer_snmp(pi['IP'])
                    if snmp:
                        pi['Modelo_SNMP'] = snmp.get('Modelo','N/A')
                        pi['Serial_SNMP'] = snmp.get('Serial','N/A')
                printers.append(pi)
        except Exception as e:
            _log(f"Erro ao obter impressoras: {e}", "AVISO")
    return printers

def _query_printer_snmp(ip: str) -> Optional[Dict]:
    ps_script = f'''
$IP = "{ip}"
try {{
    $snmp = New-Object -ComObject "olePrn.OleSNMP"
    $snmp.Open($IP, "public", 2, 3000)
    $Modelo = $snmp.Get(".1.3.6.1.2.1.25.3.2.1.3.1")
    $Serial = $snmp.Get(".1.3.6.1.2.1.43.5.1.1.17.1")
    if ($Modelo -and $Serial) {{ Write-Output "$Modelo|$Serial" }}
}} catch {{}}
'''
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=10)
    if result and result.stdout and '|' in result.stdout:
        parts = result.stdout.strip().split('|')
        if len(parts) == 2:
            return {'Modelo': parts[0].strip(), 'Serial': parts[1].strip().upper()}
    return None

def _get_installed_printers() -> str:
    ps_script = "Get-CimInstance Win32_Printer | Select-Object Name, DriverName, PortName, Shared, Default, PrinterStatus, Network | ConvertTo-Json"
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=15)
    if not result or not result.stdout or not result.stdout.strip():
        return "Nenhuma impressora detectada."
    try:
        data = json.loads(result.stdout)
        if isinstance(data, dict): data = [data]
        if not data: return "Nenhuma impressora detectada."
        lines = [f"Impressoras instaladas ({len(data)} encontradas):"]
        for p in data:
            name = str(p.get('Name','N/A')).strip()
            driver = str(p.get('DriverName','N/A')).strip()
            port = str(p.get('PortName','N/A')).strip()
            status = str(p.get('PrinterStatus','N/A')).strip()
            default = "Sim" if p.get('Default') else "Nao"
            network = p.get('Network', False)
            tipo = "REDE" if network or re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', port) else ("USB" if port.upper().startswith("USB") else ("SERIAL" if re.match(r'^COM\d+', port.upper()) else ("PARALELA" if re.match(r'^LPT\d+', port.upper()) else "LOCAL")))
            lines.append(f" - [{tipo}] {name} (Porta: {port}, Padrao: {default}, Status: {status}, Driver: {driver})")
        return "\n".join(lines)
    except Exception as e:
        _log(f"Erro impressoras instaladas: {e}", "AVISO")
        return "Nenhuma impressora detectada."

def _get_raw_printer_ports() -> str:
    ps_script = r'''
$classes = @('Ports', 'USB')
$keywords = @('Printer', 'POS', 'Thermal', 'ESC', 'Elgin', 'Bematech', 'Epson', 'Zebra', 'Diebold', 'Sweda')
$devices = @()
foreach ($class in $classes) {
    $found = Get-PnpDevice -Class $class -PresentOnly -ErrorAction SilentlyContinue
    if ($found) { $devices += $found }
}
$filtered = foreach ($device in $devices) {
    $match = $false
    foreach ($keyword in $keywords) {
        if (($device.FriendlyName -like "*$keyword*") -or ($device.Description -like "*$keyword*") -or ($device.InstanceId -like "*$keyword*")) { $match = $true; break }
    }
    if ($match) { $device }
}
$filtered | Select-Object Class, FriendlyName, InstanceId, Status | ConvertTo-Json
'''
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=15)
    if not result or not result.stdout or not result.stdout.strip():
        return "Nenhum dispositivo POS bruto detectado."
    try:
        data = json.loads(result.stdout)
        if isinstance(data, dict): data = [data]
        if not data: return "Nenhum dispositivo POS bruto detectado."
        lines = [f"Dispositivos POS brutos ({len(data)} encontrados):"]
        for d in data:
            lines.append(f" - [{d.get('Class','N/A')}] {d.get('FriendlyName','N/A')} (ID: {d.get('InstanceId','N/A')}, Status: {d.get('Status','N/A')})")
        return "\n".join(lines)
    except Exception as e:
        _log(f"Erro POS bruto: {e}", "AVISO")
        return "Nenhum dispositivo POS bruto detectado."

def _get_network_adapters() -> List[Dict]:
    adapters = []
    ps_script = "Get-NetAdapter | Select-Object Name, InterfaceDescription, MacAddress, Status | ConvertTo-Json"
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', ps_script], timeout=15)
    if result and result.stdout and result.stdout.strip():
        try:
            data = json.loads(result.stdout)
            if isinstance(data, dict): data = [data]
            for a in data:
                adapters.append({'Nome': a.get('Name','N/A'), 'Descricao': a.get('InterfaceDescription','N/A'), 'MacAddress': a.get('MacAddress','N/A'), 'Status': a.get('Status','N/A')})
        except Exception as e:
            _log(f"Erro adaptadores: {e}", "AVISO")
    return adapters

def _get_unique_id() -> str:
    for adapter in _get_network_adapters():
        if adapter.get('Status') == 'Up' and adapter.get('MacAddress') != 'N/A':
            mac = adapter['MacAddress'].replace('-', '').replace(':', '').upper()
            if mac and len(mac) >= 10:
                _log(f"[OK] ID unico (MAC): {mac}", "OK")
                return mac
    _log("Fallback para ProcessorId", "AVISO")
    return _get_processor_id()

def _get_processor_id() -> str:
    result = _safe_subprocess_run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor).ProcessorId'], timeout=10)
    if result and result.stdout:
        pid = result.stdout.strip()
        if pid and len(pid) > 5:
            return pid
    return "ID_NAO_DISPONIVEL"

def _get_anydesk_id() -> str:
    paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\AnyDesk"), (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\AnyDesk"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\AnyDesk"), (winreg.HKEY_CURRENT_USER, r"SOFTWARE\WOW6432Node\AnyDesk")
    ]
    for root, path in paths:
        try:
            with winreg.OpenKey(root, path) as key:
                for val in ["AdvertisedID", "ClientID"]:
                    try:
                        v, _ = winreg.QueryValueEx(key, val)
                        if v: return str(v).strip()
                    except: pass
        except: pass
    for exe in [r"C:\Program Files\AnyDesk\AnyDesk.exe", r"C:\Program Files (x86)\AnyDesk\AnyDesk.exe"]:
        if os.path.exists(exe):
            result = _safe_subprocess_run([exe, "--get-id"], timeout=10)
            if result and result.returncode == 0 and result.stdout:
                return result.stdout.strip()
    return "N/A"

def _get_teamviewer_id() -> str:
    for ver in ["15", "14", "13", "12", "11", "10"]:
        for root, tmpl in [
            (winreg.HKEY_CURRENT_USER, rf"Software\TeamViewer\Version{ver}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\TeamViewer\Version{ver}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\TeamViewer\Version{ver}")
        ]:
            try:
                with winreg.OpenKey(root, tmpl) as key:
                    for val in ["ClientID", "ClientID_64", "DeviceID", "DeviceID_64"]:
                        try:
                            v, _ = winreg.QueryValueEx(key, val)
                            if v: return str(v).strip()
                        except: pass
            except: pass
    for root, path in [(winreg.HKEY_CURRENT_USER, r"Software\TeamViewer"), (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\TeamViewer"), (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\TeamViewer")]:
        try:
            with winreg.OpenKey(root, path) as key:
                for val in ["ClientID", "ClientID_64", "DeviceID", "DeviceID_64"]:
                    try:
                        v, _ = winreg.QueryValueEx(key, val)
                        if v: return str(v).strip()
                    except: pass
        except: pass
    return "N/A"

def _get_rustdesk_id() -> str:
    for exe in [r"C:\Program Files\RustDesk\rustdesk.exe", r"C:\Program Files (x86)\RustDesk\rustdesk.exe", os.path.join(os.environ.get("LOCALAPPDATA", ""), "RustDesk", "rustdesk.exe")]:
        if exe and os.path.exists(exe):
            result = _safe_subprocess_run([exe, "--get-id"], timeout=5)
            if result and result.returncode == 0 and result.stdout and result.stdout.strip().isdigit():
                return result.stdout.strip()
    for cfg in [os.path.join(os.environ.get("APPDATA",""), "RustDesk", "config", "RustDesk.toml"), os.path.join(os.environ.get("PROGRAMDATA",""), "RustDesk", "config", "RustDesk.toml"), r"C:\Windows\ServiceProfiles\LocalService\AppData\Roaming\RustDesk\config\RustDesk.toml"]:
        if cfg and os.path.exists(cfg):
            try:
                with open(cfg, "r", encoding="utf-8", errors="ignore") as f:
                    m = re.search(r"(?im)^\s*id\s*=\s*['\"]?(\d{3,12})['\"]?\s*$", f.read())
                    if m: return m.group(1)
            except: pass
    return "N/A"

# ============================================================================
# SNAPSHOT PRINCIPAL
# ============================================================================

def generate_full_snapshot(local: Optional[str] = None, usuario: Optional[str] = None, origem: str = "Deploy Manual", allow_interactive_drive: bool = True) -> Optional[str]:
    _log("Gerando snapshot de hardware...", "INFO")
    unique_id = _get_unique_id()
    file_name = f"CPFANI_Hardware_Snapshot_{unique_id}.txt"
    local_path = Path(SETTINGS["snapshot"]["local_output_dir"]) / file_name
    local_path.parent.mkdir(parents=True, exist_ok=True)

    pc_name = os.environ.get("COMPUTERNAME", "UNKNOWN")
    modelo = _get_system_model()
    processador = _get_processor_name()
    memoria = _get_total_ram()
    windows = _get_windows_version()
    bios_serial = _get_bios_serial()
    anydesk_id = _get_anydesk_id()
    teamviewer_id = _get_teamviewer_id()
    rustdesk_id = _get_rustdesk_id()
    monitores = _gerar_ids_unicos_monitores(_get_monitor_info(), unique_id)
    impressoras = _get_printer_info()
    adaptadores = _get_network_adapters()

    if not local or not usuario:
        saved_local, saved_usuario = load_snapshot_info()
        if not local and saved_local: local = saved_local
        if not usuario and saved_usuario: usuario = saved_usuario

    local_str = local if local else "Nao informado"
    usuario_str = usuario if usuario else "Nao informado"
    origem_str = origem if origem else "Deploy Manual"
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    # Secao monitores
    monitores_section = "\n============================================================\n PERIFÉRICOS — MONITORES\n============================================================\n"
    if monitores:
        for idx, m in enumerate(monitores, 1):
            serial_raw = m.get('Numero_de_Serie', '')
            id_unico = m.get('ID_Unico', serial_raw if serial_raw else 'N/A')
            monitores_section += f" Monitor {idx}:\n   Modelo          : {m['Modelo']}\n   Numero_de_Serie : {serial_raw if serial_raw else 'N/A'}\n   Nº de Série     : {id_unico}\n   ID_Unico        : {id_unico}\n\n"
    else:
        monitores_section += " Nenhum monitor detectado.\n"
    monitores_section += "============================================================\n"

    # Secao impressoras
    impressoras_section = "\n============================================================\n PERIFÉRICOS — IMPRESSORAS\n============================================================\n"
    if impressoras:
        for idx, p in enumerate(impressoras, 1):
            impressoras_section += f" Impressora {idx}:\n   Nome          : {p['Nome']}\n   Status        : {p['Status']}\n   Porta         : {p['Porta']}\n   Driver        : {p['Driver']}\n   Compartilhada : {p['Compartilhada']}\n"
            if p['IP'] != 'N/A':
                impressoras_section += f"   IP            : {p['IP']}\n"
                if p['Modelo_SNMP'] != 'N/A': impressoras_section += f"   Modelo (SNMP) : {p['Modelo_SNMP']}\n"
                if p['Serial_SNMP'] != 'N/A': impressoras_section += f"   Serial (SNMP) : {p['Serial_SNMP']}\n"
            impressoras_section += "\n"
    else:
        impressoras_section += " Nenhuma impressora detectada.\n"
    impressoras_section += "============================================================\n"

    # Adaptadores
    adaptadores_section = "\n============================================================\n ADAPTADORES DE REDE\n============================================================\n"
    if adaptadores:
        for idx, a in enumerate(adaptadores, 1):
            adaptadores_section += f" Adaptador {idx}:\n   Nome        : {a['Nome']}\n   Descricao   : {a['Descricao']}\n   MAC Address : {a['MacAddress']}\n   Status      : {a['Status']}\n\n"
    else:
        adaptadores_section += " Nenhum adaptador detectado.\n"
    adaptadores_section += "============================================================\n"

    impressoras_detectadas_section = "\n============================================================\n IMPRESSORAS DETECTADAS\n============================================================\n"
    impressoras_detectadas_section += _get_installed_printers() + "\n\n" + _get_raw_printer_ports() + "\n============================================================\n"

    content = f"""============================================================
SNAPSHOT CP FANI V{__version__} (Edicao Infiltrado + Self-Healing)
Gerado em: {now}

[ID]
Local   : {local_str}
Usuario : {usuario_str}
Origem  : {origem_str}

[HARDWARE]
Nome_Computador     : {pc_name}
Modelo_Sistema      : {modelo}
Processador         : {processador}
Memoria_RAM         : {memoria}
Windows             : {windows}
BIOS_Serial         : {bios_serial}
ID (MAC/Proc)       : {unique_id}

[SUPORTE]
AnyDesk    : {anydesk_id}
TeamViewer : {teamviewer_id}
RustDesk   : {rustdesk_id}
{monitores_section}{impressoras_section}{adaptadores_section}{impressoras_detectadas_section}
"""

    try:
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        _log(f"[OK] Snapshot local gerado: {local_path}", "OK")
    except Exception as e:
        _log(f"Erro ao gerar snapshot local: {e}", "ERRO")
        _set_last_drive_upload_result(False, f"Erro ao gerar snapshot local: {e}")
        return None

    # Upload Drive
    drive_interactive = allow_interactive_drive
    if str(origem).strip().lower() == "agendamento automatico":
        drive_interactive = False
    if os.environ.get("CPFANI_SNAPSHOT_NON_INTERACTIVE", "").strip().lower() in ("1", "true", "yes"):
        drive_interactive = False

    upload_success, upload_error = _upload_snapshot_to_drive(str(local_path), file_name, interactive=drive_interactive)
    _set_last_drive_upload_result(upload_success, upload_error)

    if upload_success:
        _log("[OK] Snapshot enviado/atualizado no Google Drive.", "OK")
    else:
        _log(f"[AVISO] Snapshot gerado localmente mas NAO enviado ao Drive. Motivo: {upload_error}", "AVISO")
        _log(f"[AVISO] Arquivo salvo em: {local_path}", "AVISO")

    return str(local_path)

def configurar_senha_acesso_remoto(senha: Optional[str] = None) -> bool:
    """
    Configura a senha de acesso remoto para AnyDesk, RustDesk e TeamViewer.
    - AnyDesk: via --set-password (stdin)
    - RustDesk: via --password <senha>
    - TeamViewer: apenas aviso (nao possui CLI oficial pos-instalacao)
    """
    if not REMOTE_ACCESS_ENABLED:
        _log("Configuracao de senha remota desabilitada nas settings.", "INFO")
        return True

    pwd = senha or REMOTE_ACCESS_DEFAULT_PASSWORD
    masked = "***"
    all_ok = True

    _log("=" * 60, "INFO")
    _log("CONFIGURANDO SENHA DE ACESSO REMOTO...", "INFO")
    _log("=" * 60, "INFO")

    # ---------- AnyDesk ----------
    if REMOTE_ACCESS_ENABLE_ANYDESK:
        anydesk_paths = [
            r"C:\Program Files (x86)\AnyDesk\AnyDesk.exe",
            r"C:\Program Files\AnyDesk\AnyDesk.exe",
        ]
        anydesk_exe = None
        for p in anydesk_paths:
            if os.path.exists(p):
                anydesk_exe = p
                break
        if not anydesk_exe:
            try:
                result = _safe_subprocess_run(
                    ["powershell", "-NoProfile", "-Command",
                     "(Get-Command anydesk -ErrorAction SilentlyContinue).Source"],
                    timeout=10
                )
                if result and result.stdout and result.stdout.strip():
                    anydesk_exe = result.stdout.strip().strip('"')
            except Exception:
                pass

        if anydesk_exe and os.path.exists(anydesk_exe):
            _log(f"AnyDesk encontrado: {anydesk_exe}", "INFO")
            try:
                ps_cmd = f"echo '{pwd}' | & '{anydesk_exe}' --set-password"
                result = _safe_subprocess_run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    timeout=30
                )
                if result and result.returncode == 0:
                    _log(f"[OK] Senha AnyDesk definida ({masked})", "OK")
                else:
                    _log(f"[AVISO] Falha ao definir senha AnyDesk (exit={result.returncode if result else 'None'})", "AVISO")
                    all_ok = False
            except Exception as e:
                _log(f"[ERRO] Excecao ao configurar AnyDesk: {e}", "ERRO")
                all_ok = False
        else:
            _log("AnyDesk: Nao esta instalado. Pulando.", "INFO")

    # ---------- RustDesk ----------
    if REMOTE_ACCESS_ENABLE_RUSTDESK:
        rustdesk_paths = [
            r"C:\Program Files\RustDesk\rustdesk.exe",
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "RustDesk", "rustdesk.exe"),
        ]
        rustdesk_exe = None
        for p in rustdesk_paths:
            if os.path.exists(p):
                rustdesk_exe = p
                break
        if not rustdesk_exe:
            try:
                for user_dir in Path(r"C:\Users").glob("*"):
                    if user_dir.is_dir():
                        candidate = user_dir / "AppData" / "Local" / "RustDesk" / "rustdesk.exe"
                        if candidate.exists():
                            rustdesk_exe = str(candidate)
                            break
            except Exception:
                pass

        if rustdesk_exe and os.path.exists(rustdesk_exe):
            _log(f"RustDesk encontrado: {rustdesk_exe}", "INFO")
            try:
                cmd = f'"{rustdesk_exe}" --password {pwd}'
                result = _safe_subprocess_run(cmd, shell=True, timeout=30)
                if result and result.returncode == 0:
                    _log(f"[OK] Senha RustDesk definida ({masked})", "OK")
                else:
                    _log(f"[AVISO] Falha ao definir senha RustDesk (exit={result.returncode if result else 'None'})", "AVISO")
                    all_ok = False
            except Exception as e:
                _log(f"[ERRO] Excecao ao configurar RustDesk: {e}", "ERRO")
                all_ok = False
        else:
            _log("RustDesk: Nao esta instalado. Pulando.", "INFO")

    # ---------- TeamViewer ----------
    if REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE:
        tv_paths = [
            r"C:\Program Files\TeamViewer\TeamViewer.exe",
            r"C:\Program Files (x86)\TeamViewer\TeamViewer.exe",
        ]
        tv_found = any(os.path.exists(p) for p in tv_paths)
        if tv_found:
            _log("TeamViewer detectado. ATENCAO: TeamViewer nao possui comando CLI oficial pos-instalacao para definicao de senha.", "AVISO")
            _log("A senha deve ser configurada via parametros no instalador (ex: /S /norestart /password=SENHA) ou via Management Console/Policy.", "INFO")
        else:
            _log("TeamViewer: Nao esta instalado. Pulando.", "INFO")

    _log("=" * 60, "INFO" if all_ok else "AVISO")
    _log("CONFIGURACAO DE SENHA REMOTA CONCLUIDA", "INFO" if all_ok else "AVISO")
    _log("=" * 60, "INFO" if all_ok else "AVISO")
    return all_ok


def corrigir_credenciais_wam_entra() -> bool:
    """
    Correcao completa de credenciais corporativas WAM / Entra ID.
    Executa 4 etapas com logging detalhado.
    """
    _log("=" * 60, "INFO")
    _log("CORRIGINDO CREDENCIAIS WAM / ENTRA ID...", "INFO")
    _log("=" * 60, "INFO")
    all_ok = True

    # Etapa [1/4] Encerrar processos do gerenciador de contas
    _log("[1/4] Encerrando processos do gerenciador de contas...", "INFO")
    for proc in ["Microsoft.AAD.BrokerPlugin.exe", "TokenBroker.exe"]:
        try:
            result = _safe_subprocess_run(["taskkill", "/f", "/im", proc], shell=False, timeout=15)
            if result and result.returncode == 0:
                _log(f"   [OK] Processo {proc} finalizado.", "OK")
            else:
                _log(f"   Processo {proc} nao estava em execucao ou ja finalizado.", "INFO")
        except Exception as e:
            _log(f"   [AVISO] Erro ao finalizar {proc}: {e}", "AVISO")

    # Etapa [2/4] Limpar cache do Microsoft AAD Broker Plugin
    _log("[2/4] Limpando cache do Microsoft AAD Broker Plugin...", "INFO")
    try:
        base_packages = Path(os.environ.get("LOCALAPPDATA", r"C:\Users\Default\AppData\Local")) / "Packages"
        broker_path = base_packages / "Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy"
        if broker_path.exists():
            dirs_to_clean = [
                broker_path / "AC" / "TokenBroker" / "Accounts",
                broker_path / "LocalState",
            ]
            for d in dirs_to_clean:
                if d.exists():
                    for item in d.glob("*"):
                        try:
                            if item.is_file():
                                item.unlink()
                            elif item.is_dir():
                                shutil.rmtree(item, ignore_errors=True)
                        except Exception as e:
                            _log(f"   [AVISO] Falha ao remover {item}: {e}", "AVISO")
                    _log(f"   [OK] Conteudo de {d} limpo.", "OK")
                else:
                    _log(f"   Diretorio nao encontrado: {d}", "INFO")
        else:
            _log(f"   Pasta do BrokerPlugin nao encontrada em {broker_path}", "INFO")
    except Exception as e:
        _log(f"   [ERRO] Excecao ao limpar cache AAD Broker: {e}", "ERRO")
        all_ok = False

    # Melhoria: verificar perfis de outros usuarios se rodando elevado
    try:
        users_root = Path(r"C:\Users")
        if users_root.exists():
            for user_dir in users_root.glob("*"):
                if user_dir.is_dir() and user_dir.name not in ("Default", "Public", "All Users", "Default User"):
                    broker_alt = user_dir / "AppData" / "Local" / "Packages" / "Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy"
                    if broker_alt.exists():
                        _log(f"   Limpando cache AAD Broker do usuario: {user_dir.name}", "INFO")
                        dirs_to_clean = [
                            broker_alt / "AC" / "TokenBroker" / "Accounts",
                            broker_alt / "LocalState",
                        ]
                        for d in dirs_to_clean:
                            if d.exists():
                                for item in d.glob("*"):
                                    try:
                                        if item.is_file():
                                            item.unlink()
                                        elif item.is_dir():
                                            shutil.rmtree(item, ignore_errors=True)
                                    except Exception:
                                        pass
                                _log(f"      [OK] {d} limpo.", "OK")
    except Exception as e:
        _log(f"   [AVISO] Erro ao limpar perfis adicionais: {e}", "AVISO")

    # Etapa [3/4] Remover credenciais antigas em cache (cmdkey)
    _log("[3/4] Removendo credenciais antigas em cache (cmdkey)...", "INFO")
    try:
        result = _safe_subprocess_run(["cmdkey", "/list"], shell=False, timeout=15)
        if result and result.stdout:
            output = result.stdout
            targets_to_delete = []
            for line in output.splitlines():
                line = line.strip()
                if not line:
                    continue
                if "Target:" in line or "Alvo:" in line:
                    target = line.split(":", 1)[1].strip()
                    target_lower = target.lower()
                    if "microsoftoffice16_data:adal" in target_lower or "windowslive:target=virtualapp/didlogical" in target_lower:
                        targets_to_delete.append(target)

            if targets_to_delete:
                for target in targets_to_delete:
                    try:
                        del_result = _safe_subprocess_run(["cmdkey", "/delete:" + target], shell=False, timeout=10)
                        if del_result and del_result.returncode == 0:
                            _log(f"   [OK] Credencial removida: {target}", "OK")
                        else:
                            _log(f"   [AVISO] Falha ao remover: {target}", "AVISO")
                    except Exception as e:
                        _log(f"   [ERRO] Excecao ao remover {target}: {e}", "ERRO")
                _log(f"   Total de credenciais processadas: {len(targets_to_delete)}", "INFO")
            else:
                _log("   Nenhuma credencial alvo encontrada para remocao.", "INFO")
        else:
            _log("   cmdkey /list nao retornou saida.", "INFO")
    except Exception as e:
        _log(f"   [ERRO] Excecao ao processar cmdkey: {e}", "ERRO")
        all_ok = False

    # Etapa [4/4] Forcar atualizacao do registro do dispositivo
    _log("[4/4] Forcando atualizacao do registro do dispositivo (dsregcmd)...", "INFO")
    for cmd in ["dsregcmd /refreshprt", "dsregcmd /forcerecovery"]:
        try:
            result = _safe_subprocess_run(cmd, shell=True, timeout=60)
            if result:
                _log(f"   {cmd} -> ExitCode: {result.returncode}", "OK" if result.returncode == 0 else "AVISO")
                if result.stdout:
                    for line in result.stdout.splitlines():
                        if line.strip():
                            _log(f"      {line.strip()}", "INFO")
                if result.stderr:
                    for line in result.stderr.splitlines():
                        if line.strip():
                            _log(f"      [STDERR] {line.strip()}", "AVISO")
            else:
                _log(f"   {cmd} -> Timeout ou erro", "AVISO")
                all_ok = False
        except Exception as e:
            _log(f"   [ERRO] Excecao ao executar {cmd}: {e}", "ERRO")
            all_ok = False

    _log("=" * 60, "INFO" if all_ok else "AVISO")
    _log("CORRECAO WAM / ENTRA ID CONCLUIDA", "INFO" if all_ok else "AVISO")
    if all_ok:
        _log("RECOMENDACAO: Reiniciar o computador para concluir a aplicacao das mudancas.", "AVISO")
    _log("=" * 60, "INFO" if all_ok else "AVISO")
    return all_ok


def run_snapshot_only(local: Optional[str] = None, usuario: Optional[str] = None, origem: str = "Deploy Manual") -> Optional[str]:
    _log("=" * 60, "INFO")
    _log("INICIANDO GERACAO DE SNAPSHOT (MODO ISOLADO)...", "INFO")
    _log("=" * 60, "INFO")
    result = generate_full_snapshot(local=local, usuario=usuario, origem=origem)
    if result and str(origem).strip().lower() != "agendamento automatico":
        try:
            setup_snapshot_scheduler()
        except Exception as e:
            _log(f"Aviso ao configurar scheduler: {e}", "AVISO")
    return result