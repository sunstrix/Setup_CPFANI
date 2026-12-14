# -*- coding: ascii -*-
"""mod_instalar.py - V6.4.0 (CP Fani) - Usa configuracao centralizada de mod_config"""
import subprocess
import os
import shutil
import sys
import platform
import time
import hashlib
import urllib.request
import urllib.error
from datetime import datetime

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CREATION_FLAGS_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# Importar configuracoes centralizadas
try:
    import mod_config
    SETTINGS = mod_config.SETTINGS
    SUBPROCESS_TIMEOUT_DEFAULT = mod_config.SUBPROCESS_TIMEOUT_DEFAULT
    SUBPROCESS_TIMEOUT_LONG = mod_config.SUBPROCESS_TIMEOUT_LONG
    CHOCOLATEY_TIMEOUT = mod_config.CHOCOLATEY_TIMEOUT
    OFFICE_TIMEOUT = mod_config.OFFICE_TIMEOUT
    WINDOWS_UPDATE_TIMEOUT = mod_config.WINDOWS_UPDATE_TIMEOUT
    DOWNLOAD_TIMEOUT = mod_config.DOWNLOAD_TIMEOUT
    MAX_RETRIES = mod_config.MAX_RETRIES
    RETRY_DELAY = mod_config.RETRY_DELAY
    CHOCO_MAX_RETRIES = mod_config.CHOCO_MAX_RETRIES
except ImportError:
    # Fallback se mod_config nao estiver disponivel
    SETTINGS = {}
    SUBPROCESS_TIMEOUT_DEFAULT = 30
    SUBPROCESS_TIMEOUT_LONG = 300
    CHOCOLATEY_TIMEOUT = 300
    OFFICE_TIMEOUT = 1800
    WINDOWS_UPDATE_TIMEOUT = 1800
    DOWNLOAD_TIMEOUT = 300
    MAX_RETRIES = 3
    RETRY_DELAY = 3
    CHOCO_MAX_RETRIES = 2

def _log(msg, level="INFO"):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] [{level}] {msg}", flush=True)

def _get_install_dir():
    base = os.environ.get("SCRIPT_DIR", "").strip()
    if not base:
        base = os.getcwd()
    candidates = [os.path.join(base, "Installers"), os.path.join(os.environ.get("TEMP", r"C:\Windows\Temp"), "Setup_CPFANI_Installers")]
    for candidate in candidates:
        try:
            os.makedirs(candidate, exist_ok=True)
            return candidate
        except Exception:
            continue
    return os.environ.get("TEMP", r"C:\Windows\Temp")

INSTALL_DIR = _get_install_dir()

def _get_file_sha256(file_path, chunk_size=65536):
    try:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest().upper()
    except Exception as e:
        _log(f"Erro ao calcular SHA256 de {file_path}: {e}", "ERRO")
        return None

def _verify_sha256(file_path, expected_sha256):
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

def _get_expected_installer_sha256(file_name, env_key=None):
    if env_key:
        env_value = os.environ.get(f"CPFANI_{env_key}_SHA256", "").strip().upper()
        if env_value:
            return env_value
    base_env = os.path.basename(file_name).upper().replace(".", "_").replace("-", "_")
    env_value = os.environ.get(f"CPFANI_{base_env}_SHA256", "").strip().upper()
    if env_value:
        return env_value
    script_dir = os.path.dirname(os.path.abspath(__file__))
    resources_dir = os.path.join(script_dir, "resources")
    sidecar = os.path.join(resources_dir, f"{os.path.basename(file_name)}.sha256")
    if os.path.exists(sidecar):
        try:
            with open(sidecar, "r", encoding="ascii", errors="ignore") as f:
                return f.read().strip().split()[0].upper()
        except Exception as e:
            _log(f"Erro ao ler sidecar {sidecar}: {e}", "AVISO")
    return ""

def _download_installer_with_hash(url, dest_path, min_size_mb=1, max_retries=MAX_RETRIES, timeout=DOWNLOAD_TIMEOUT, expected_sha256=None):
    if not expected_sha256:
        _log("Hash SHA256 esperado nao informado. Download bloqueado.", "ERRO")
        return False
    for attempt in range(1, max_retries + 1):
        try:
            _log(f"Tentativa {attempt}/{max_retries}: Baixando {os.path.basename(dest_path)}...")
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            start = time.time()
            urllib.request.urlretrieve(url, dest_path)
            elapsed = time.time() - start
            file_size = os.path.getsize(dest_path)
            min_size = min_size_mb * 1024 * 1024
            if file_size < min_size:
                _log(f"Arquivo muito pequeno ({file_size} < {min_size}).", "AVISO")
                try: os.remove(dest_path)
                except: pass
                if attempt < max_retries: time.sleep(RETRY_DELAY); continue
                return False
            if not _verify_sha256(dest_path, expected_sha256):
                try: os.remove(dest_path)
                except: pass
                if attempt < max_retries: time.sleep(RETRY_DELAY); continue
                return False
            _log(f"[OK] Download: {file_size / (1024*1024):.2f} MB em {elapsed:.1f}s", "OK")
            return True
        except Exception as e:
            _log(f"Falha tentativa {attempt}: {e}", "ERRO")
            if os.path.exists(dest_path):
                try: os.remove(dest_path)
                except: pass
            if attempt < max_retries: time.sleep(RETRY_DELAY)
    return False

def _safe_subprocess_run(cmd, timeout=SUBPROCESS_TIMEOUT_LONG, shell=False, capture_output=True, **kwargs):
    try:
        result = subprocess.run(cmd, shell=shell, capture_output=capture_output, timeout=timeout, creationflags=CREATION_FLAGS_NO_WINDOW, encoding="utf-8", errors="replace", **kwargs)
        return result
    except subprocess.TimeoutExpired:
        cmd_str = cmd if isinstance(cmd, str) else " ".join(str(x) for x in cmd)
        _log(f"Timeout ({timeout}s): {cmd_str}", "AVISO")
        return None
    except Exception as e:
        _log(f"Erro subprocesso: {e}", "ERRO")
        return None

def check_chocolatey():
    _log("Verificando Chocolatey...", "INFO")
    if shutil.which("choco") is None:
        _log("Chocolatey nao encontrado no PATH", "ERRO")
        raise RuntimeError("Chocolatey nao encontrado.")
    result = _safe_subprocess_run(["choco", "--version"], timeout=15)
    if not result or result.returncode != 0:
        _log(f"Chocolatey falhou: {result.stderr if result else 'None'}", "ERRO")
        raise RuntimeError("Erro no Chocolatey.")
    _log(f"Chocolatey OK: {result.stdout.strip()}", "OK")
    return True

def _winget_install(app, timeout=CHOCOLATEY_TIMEOUT):
    app = app.strip()
    _log(f"Tentando {app} via winget (fallback)...", "INFO")
    winget_map = {
        "googlechrome": "Google.Chrome", "anydesk": "AnyDeskSoftwareGmbH.AnyDesk", "rustdesk": "RustDesk.RustDesk",
        "7zip": "7zip.7zip", "flameshot": "Flameshot.Flameshot", "teamviewer": "TeamViewer.TeamViewer",
        "vlc": "VideoLAN.VLC", "winrar": "RARLab.WinRAR", "vcredist-all": "Microsoft.VCRedist.2015+.x64",
        "ditto": "Ditto.Ditto", "sharex": "ShareX.ShareX", "notepadplusplus": "Notepad++.Notepad++",
        "powertoys": "Microsoft.PowerToys", "firefox": "Mozilla.Firefox", "adobereader": "Adobe.Acrobat.Reader.64-bit",
        "paint.net": "dotPDN.Paint.NET", "dellcommandupdate": "Dell.CommandUpdate", "lenovo-system-update": "Lenovo.SystemUpdate",
        "hp-support-assistant": "HP.SupportAssistant", "onlyoffice-desktopeditors": "ONLYOFFICE.DesktopEditors",
    }
    winget_id = winget_map.get(app, app)
    check = _safe_subprocess_run(["winget", "--version"], timeout=10)
    if not check or check.returncode != 0:
        _log("winget indisponivel.", "AVISO")
        return False
    result = _safe_subprocess_run(["winget", "install", "--id", winget_id, "--silent", "--accept-package-agreements", "--accept-source-agreements"], timeout=timeout)
    if result and result.returncode == 0:
        _log(f"[OK] {app} via winget", "OK")
        return True
    _log(f"winget falhou para {app}: {result.returncode if result else 'None'}", "AVISO")
    return False

def _install_anydesk(timeout=CHOCOLATEY_TIMEOUT):
    _log("Instalando AnyDesk com redundancia...", "INFO")
    for attempt, method in enumerate([("choco", ["choco", "install", "anydesk", "-y", "--no-progress"]), ("winget", ["winget", "install", "--id", "AnyDeskSoftwareGmbH.AnyDesk", "--silent", "--accept-package-agreements", "--accept-source-agreements"])], 1):
        _log(f"Tentativa {attempt}/3: {method[0]}...", "INFO")
        result = _safe_subprocess_run(method[1], timeout=timeout)
        if result and result.returncode in (0, 1641, 3010, 1638):
            _log(f"[OK] AnyDesk via {method[0]}", "OK")
            return True
        _log(f"{method[0]} codigo: {result.returncode if result else 'None'}", "AVISO")
    # Download direto
    _log("Tentativa 3/3: Download direto...", "INFO")
    try:
        url = "https://download.anydesk.com/AnyDesk.exe"
        temp = os.path.join(INSTALL_DIR, "AnyDesk_Install.exe")
        expected = _get_expected_installer_sha256("AnyDesk.exe", "ANYDESK")
        if not expected:
            _log("Hash AnyDesk nao configurado.", "AVISO")
        elif _download_installer_with_hash(url, temp, expected_sha256=expected):
            result = _safe_subprocess_run([temp, "--install", "--silent", "--start-with-win"], timeout=timeout)
            if result and result.returncode == 0:
                _log("[OK] AnyDesk via download direto", "OK")
                try: os.remove(temp)
                except: pass
                return True
            try: os.remove(temp)
            except: pass
    except Exception as e:
        _log(f"Erro download direto: {e}", "AVISO")
    _log("[ERRO] Falha absoluta AnyDesk", "ERRO")
    return False

def _install_rustdesk(timeout=CHOCOLATEY_TIMEOUT):
    _log("Instalando RustDesk com redundancia...", "INFO")
    for attempt, method in enumerate([("choco", ["choco", "install", "rustdesk", "-y", "--no-progress"]), ("winget", ["winget", "install", "--id", "RustDesk.RustDesk", "--silent", "--accept-package-agreements", "--accept-source-agreements"])], 1):
        _log(f"Tentativa {attempt}/3: {method[0]}...", "INFO")
        result = _safe_subprocess_run(method[1], timeout=timeout)
        if result and result.returncode in (0, 1641, 3010, 1638):
            _log(f"[OK] RustDesk via {method[0]}", "OK")
            return True
        _log(f"{method[0]} codigo: {result.returncode if result else 'None'}", "AVISO")
    _log("[AVISO] Download direto RustDesk nao implementado.", "AVISO")
    _log("[ERRO] Falha absoluta RustDesk", "ERRO")
    return False

def _choco_install(app, timeout=CHOCOLATEY_TIMEOUT, max_retries=CHOCO_MAX_RETRIES):
    app = app.strip()
    if not app: return False
    _log(f"Instalando via Choco: {app}...", "INFO")
    for attempt in range(1, max_retries + 1):
        _log(f"Tentativa {attempt}/{max_retries} para {app}", "INFO")
        try:
            r = _safe_subprocess_run(["choco", "install", app, "-y", "--no-progress", "--limit-output"], timeout=timeout)
            if r and r.returncode in (0, 1641, 3010, 1638):
                _log(f"[OK] {app} instalado", "OK")
                return True
            _log(f"Erro Choco {app}: {r.returncode if r else 'None'}", "AVISO")
            if attempt < max_retries: time.sleep(5)
        except Exception as e:
            _log(f"Excecao Choco {app}: {e}", "AVISO")
            if attempt < max_retries: time.sleep(5)
    _log(f"Chocolatey falhou para {app}. Tentando winget...", "AVISO")
    return _winget_install(app, timeout=timeout)

def install_office_suite(choice):
    _log(f"Instalando Office: {choice}", "INFO")
    if choice == "office2021":
        _log("Instalando Office 2021 via ODT...", "INFO")
        d = os.path.dirname(os.path.abspath(__file__))
        exe = os.path.join(d, SETTINGS.get("office", {}).get("office2021_setup", "resources/setup.exe"))
        xml = os.path.join(d, SETTINGS.get("office", {}).get("office2021_config", "resources/configuration.xml"))
        if not os.path.exists(exe) or os.path.getsize(exe) < 1048576:
            _log(f"setup.exe invalido: {exe}", "ERRO")
            return False
        if not os.path.exists(xml):
            _log(f"configuration.xml nao encontrado: {xml}", "ERRO")
            return False
        expected = _get_expected_installer_sha256("setup.exe", "OFFICE_SETUP")
        if expected and not _verify_sha256(exe, expected):
            _log("Hash setup.exe invalido.", "ERRO")
            return False
        _log("Executando setup.exe /configure...", "INFO")
        try:
            res = _safe_subprocess_run([exe, "/configure", xml], timeout=OFFICE_TIMEOUT)
            if res and res.returncode == 0:
                _log("[OK] Office 2021 instalado", "OK")
                return True
            _log(f"Office falhou: {res.returncode if res else 'None'}", "ERRO")
        except Exception as e:
            _log(f"Excecao Office: {e}", "ERRO")
        return False
    elif choice == "onlyoffice":
        _log("Instalando OnlyOffice...", "INFO")
        pkg = SETTINGS.get("office", {}).get("onlyoffice_package", "onlyoffice-desktopeditors")
        return _choco_install(pkg, timeout=600)
    return True

def _get_motherboard_manufacturer():
    _log("Detectando fabricante...", "INFO")
    result = _safe_subprocess_run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).Manufacturer"], timeout=15)
    if result and result.stdout:
        return result.stdout.strip().lower()
    return "desconhecido"

def install_manufacturer_drivers(settings_dict):
    _log("Instalando assistente de drivers do fabricante...", "INFO")
    manuf = _get_motherboard_manufacturer()
    _log(f"Fabricante: {manuf}", "INFO")
    driver_pkgs = settings_dict.get("drivers", {})
    target = None
    if "dell" in manuf: target = driver_pkgs.get("dell")
    elif "lenovo" in manuf: target = driver_pkgs.get("lenovo")
    elif "hp" in manuf or "hewlett" in manuf: target = driver_pkgs.get("hp")
    elif "asus" in manuf: target = driver_pkgs.get("asus")
    elif "acer" in manuf: target = driver_pkgs.get("acer")
    else:
        _log(f"Fabricante nao suportado: {manuf}", "AVISO")
        return False
    if not target:
        _log("Pacote nao configurado.", "ERRO")
        return False
    _log(f"Instalando: {target}...", "INFO")
    return _choco_install(target, timeout=600)

def force_windows_update_drivers():
    _log("=" * 60, "INFO")
    _log("WINDOWS UPDATE PARA DRIVERS...", "INFO")
    _log("=" * 60, "INFO")
    ps = """
$ErrorActionPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Install-PackageProvider -Name NuGet -MinimumVersion 2.8.5.201 -Force -Scope AllUsers | Out-Null
Set-PSRepository -Name 'PSGallery' -InstallationPolicy Trusted -ErrorAction SilentlyContinue
Install-Module -Name PSWindowsUpdate -Force -Confirm:$false -Scope AllUsers -ErrorAction SilentlyContinue
Import-Module PSWindowsUpdate -Force
Get-WindowsUpdate -Install -AcceptAll -IgnoreReboot | Out-Null
"""
    try:
        _log("Executando PSWindowsUpdate (pode demorar)...", "INFO")
        res = _safe_subprocess_run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=WINDOWS_UPDATE_TIMEOUT)
        if res and res.returncode == 0:
            _log("[OK] Windows Update concluido", "OK")
            return True
        _log(f"Windows Update codigo: {res.returncode if res else 'None'}", "AVISO")
        return True
    except Exception as e:
        _log(f"Erro Windows Update: {e}", "ERRO")
        return False