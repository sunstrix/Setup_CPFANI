# -*- coding: utf-8 -*-
"""gui.py - V6.4.0 (Edicao CP Fani: DRY, importa de mod_config, Win11Debloat, Modal Thread-Safe)"""
from tkinter import messagebox
import customtkinter as ctk
import threading
import json
import os
import sys
import subprocess
import traceback
import hashlib
import pickle
from datetime import datetime
from pathlib import Path
import inspect

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print("[AVISO] PIL nao encontrado. Logo nao sera exibido.", flush=True)

try:
    import mod_config
    import mod_instalar
    from version import __version__
except ImportError as e:
    msg = f"[ERRO CRITICO] Falha ao importar modulos: {e}\nCertifique-se de que mod_config.py, mod_instalar.py e version.py estao no mesmo diretorio."
    print(msg, flush=True)
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Erro Critico", msg)
        root.destroy()
    except Exception:
        pass
    sys.exit(1)

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ============================================================================
# LISTA OFICIAL DE UNIDADES CP FANI (inclui nova loja 25341 - Dom Pedro)
# ============================================================================
UNIDADES_CPFANI = [
    "BPCS – LOJA",
    "4830 – MATRIZ",
    "4842 – METRÓPOLE",
    "5152 – CORAÇÃO",
    "6105 – ASSAI",
    "6106 – DIREITA",
    "6110 – AROUCHE",
    "8001 – DOM JOSÉ",
    "12055 – SÃO BENTO",
    "11576 – D'AVÓ",
    "12605 – COOP",
    "12645 – LIGHT",
    "20371 – METRÔ LUZ",
    "21502 – BB_SBC",
    "23000 – OUTLET",
    "12056 – MARECHAL",
    "14120 – ARPEL SBC",
    "14353 – ARPEL SP",
    "23379 – Piraporinha",
    "25341 – Dom Pedro",
]

# ============================================================================
# CALLBACK DE STATUS DO GOOGLE DRIVE (COMPARTILHADO)
# ============================================================================
_GOOGLE_DRIVE_STATUS_CALLBACK = None

def set_google_drive_status_callback(callback):
    global _GOOGLE_DRIVE_STATUS_CALLBACK
    _GOOGLE_DRIVE_STATUS_CALLBACK = callback

def _notify_google_drive_status(message):
    try:
        print(f"[DRIVE] {message}", flush=True)
    except Exception:
        pass
    cb = _GOOGLE_DRIVE_STATUS_CALLBACK
    if cb:
        try:
            cb(message)
        except Exception as e:
            print(f"[AVISO] Falha no callback de status do Drive: {e}", flush=True)

# ============================================================================
# CLASSE PRINCIPAL DA GUI
# ============================================================================

class CPFani_GUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"Setup Automatizado CP Fani - V{__version__}")
        self.geometry("740x860")
        self.resizable(True, True)
        self.configure(fg_color="#121212")

        self.local_snapshot = "Nao informado"
        self.usuario_snapshot = "Nao informado"

        self.snapshot_local_path = None
        self.snapshot_upload_success = True
        self.snapshot_upload_error = None
        self.drive_upload_disabled = False

        global _GOOGLE_DRIVE_STATUS_CALLBACK
        _GOOGLE_DRIVE_STATUS_CALLBACK = self._google_drive_status_background

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _on_closing(self):
        if messagebox.askokcancel("Sair", "Deseja realmente sair do setup?"):
            self.log("Interface fechada pelo usuario.", "INFO")
            self.destroy()

    def _google_drive_status_background(self, message):
        try:
            self.after(0, self._google_drive_status_ui, str(message))
        except Exception as e:
            print(f"[AVISO] Falha ao agendar status do Drive: {e}", flush=True)

    def _google_drive_status_ui(self, message):
        try:
            self.status_label.configure(text=message)
            self._log_safe(f"[{datetime.now().strftime('%H:%M:%S')}] [DRIVE] {message}\n")
            self.update_idletasks()
        except Exception as e:
            print(f"[AVISO] Falha ao atualizar status do Drive: {e}", flush=True)

    def _build_ui(self):
        self.main_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.main_scroll.pack(fill="both", expand=True)

        header_frame = ctk.CTkFrame(self.main_scroll, fg_color="transparent")
        header_frame.pack(pady=10, fill="x")

        if HAS_PIL:
            logo_path = os.path.join(os.path.dirname(__file__), "resources", "logo_cpfani.png")
            if os.path.exists(logo_path):
                try:
                    img = Image.open(logo_path)
                    logo_img = ctk.CTkImage(img, size=(160, 50))
                    logo_label = ctk.CTkLabel(header_frame, image=logo_img, text="")
                    logo_label.pack(pady=(0, 10))
                except Exception as e:
                    self.log(f"Aviso: Falha ao carregar logo: {e}", "AVISO")

        ctk.CTkLabel(header_frame, text="SETUP AUTOMATIZADO CP FANI", font=("Segoe UI", 20, "bold"), text_color="#3a86ff").pack()
        ctk.CTkLabel(header_frame, text=f"v{__version__}  |  Win11Debloat + ID Unico por Monitor", font=("Segoe UI", 11), text_color="#666666").pack()

        # 1. Interface e Estetica
        ui_frame = ctk.CTkFrame(self.main_scroll, fg_color="#1e1e1e", corner_radius=8)
        ui_frame.pack(padx=20, pady=5, fill="x")
        ctk.CTkLabel(ui_frame, text="1. Interface e Estetica", font=("", 12, "bold")).grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self.bar_var = ctk.StringVar(value="nenhum")
        ctk.CTkRadioButton(ui_frame, text="Manter Atual", variable=self.bar_var, value="nenhum").grid(row=1, column=0, padx=20, pady=5, sticky="w")
        ctk.CTkRadioButton(ui_frame, text="Esquerda", variable=self.bar_var, value="left").grid(row=1, column=1, padx=20, pady=5, sticky="w")
        ctk.CTkRadioButton(ui_frame, text="Centro", variable=self.bar_var, value="center").grid(row=1, column=2, padx=20, pady=5, sticky="w")

        # 2. Seguranca e Privacidade
        sec_frame = ctk.CTkFrame(self.main_scroll, fg_color="#1e1e1e", corner_radius=8)
        sec_frame.pack(padx=20, pady=5, fill="x")
        ctk.CTkLabel(sec_frame, text="2. Seguranca e Privacidade", font=("", 12, "bold")).pack(anchor="w", padx=10)
        self.sec_lgpd = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(sec_frame, text="Politicas de Privacidade/LGPD + Sincronizar NTP.br", variable=self.sec_lgpd).pack(anchor="w", padx=10, pady=4)
        self.sec_hello = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(sec_frame, text="Desabilitar Windows Hello, Biometria e Tela de Boas-Vindas", variable=self.sec_hello).pack(anchor="w", padx=10, pady=4)
        self.sec_firewall = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(sec_frame, text="Firewall: Restringir SMB/RPC apenas a Rede Local (Whitelist)", variable=self.sec_firewall).pack(anchor="w", padx=10, pady=4)
        self.sec_bloatware = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(sec_frame, text="Remocao Agressiva de Bloatware (AllUsers)", variable=self.sec_bloatware).pack(anchor="w", padx=10, pady=4)
        self.sec_win11debloat = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(sec_frame, text="Executar Win11Debloat (remove bloatware avancado, preserva OneDrive/Quick Assist/Wallpaper)", variable=self.sec_win11debloat).pack(anchor="w", padx=10, pady=4)

        # 3. Automacao no Logon e Resiliencia
        tasks_frame = ctk.CTkFrame(self.main_scroll, fg_color="#1e1e1e", corner_radius=8)
        tasks_frame.pack(padx=20, pady=5, fill="x")
        ctk.CTkLabel(tasks_frame, text="3. Automacao no Logon e Resiliencia", font=("", 12, "bold")).pack(anchor="w", padx=10)
        self.task_manutencao = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(tasks_frame, text="Agendar manutencao de rede (DHCP)", variable=self.task_manutencao).pack(anchor="w", padx=10, pady=2)
        self.task_instalar = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(tasks_frame, text="Agendar atualizador de software", variable=self.task_instalar).pack(anchor="w", padx=10, pady=2)
        self.task_reinicio = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(tasks_frame, text="Agendar Reinicio Diario automatico (21:00)", variable=self.task_reinicio).pack(anchor="w", padx=10, pady=2)
        self.task_watchdog = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tasks_frame, text='Ativar "Self-Healing" (Auto-Cura / Vigilancia de Fundo)', variable=self.task_watchdog).pack(anchor="w", padx=10, pady=2)
        self.drive_precheck = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(tasks_frame, text="Verificar Google Drive antes de iniciar", variable=self.drive_precheck).pack(anchor="w", padx=10, pady=2)

        # 4. Softwares e Office
        sw_frame = ctk.CTkFrame(self.main_scroll, fg_color="#1e1e1e", corner_radius=8)
        sw_frame.pack(padx=20, pady=5, fill="x")
        sw_header = ctk.CTkFrame(sw_frame, fg_color="transparent")
        sw_header.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(sw_header, text="4. Softwares e Office", font=("", 12, "bold")).pack(side="left")
        btn_none = ctk.CTkButton(sw_header, text="Limpar Todos", font=("", 10), width=80, height=22, fg_color="#2b2b2b", hover_color="#3a3a3a", command=self.select_none_apps)
        btn_none.pack(side="right", padx=2)
        btn_all = ctk.CTkButton(sw_header, text="Selecionar Todos", font=("", 10), width=95, height=22, fg_color="#2b2b2b", hover_color="#3a3a3a", command=self.select_all_apps)
        btn_all.pack(side="right", padx=2)

        grid_frame = ctk.CTkFrame(sw_frame, fg_color="transparent")
        grid_frame.pack(fill="x", padx=10, pady=5)

        self.apps_to_install = mod_config.SETTINGS.get("apps", {}).get("choco", [])
        self.app_vars = {}
        for i, app in enumerate(self.apps_to_install):
            v = ctk.BooleanVar(value=True)
            self.app_vars[app] = v
            ctk.CTkCheckBox(grid_frame, text=app.capitalize(), variable=v).grid(row=i//3, column=i%3, padx=10, pady=4, sticky="w")

        office_frame = ctk.CTkFrame(sw_frame, fg_color="transparent")
        office_frame.pack(fill="x", padx=10, pady=(10, 5))
        self.office_var = ctk.StringVar(value="nenhum")
        ctk.CTkRadioButton(office_frame, text="Nenhum Office", variable=self.office_var, value="nenhum").grid(row=0, column=0, padx=10, sticky="w")
        ctk.CTkRadioButton(office_frame, text="Office 2021", variable=self.office_var, value="office2021").grid(row=0, column=1, padx=10, sticky="w")
        ctk.CTkRadioButton(office_frame, text="OnlyOffice", variable=self.office_var, value="onlyoffice").grid(row=0, column=2, padx=10, sticky="w")

        # 5. Gestao de Drivers
        driver_frame = ctk.CTkFrame(self.main_scroll, fg_color="#1e1e1e", corner_radius=8)
        driver_frame.pack(padx=20, pady=5, fill="x")
        ctk.CTkLabel(driver_frame, text="5. Gestao de Drivers", font=("", 12, "bold")).pack(anchor="w", padx=10)
        self.driver_var = ctk.StringVar(value="nenhum")
        ctk.CTkRadioButton(driver_frame, text="Ignorar", variable=self.driver_var, value="nenhum").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(driver_frame, text="Fabricante (Dell/HP/Lenovo)", variable=self.driver_var, value="fabricante").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(driver_frame, text="Windows Update (Forcar Instalacao)", variable=self.driver_var, value="wu").pack(anchor="w", padx=10, pady=2)

        # Status e Progresso
        status_frame = ctk.CTkFrame(self.main_scroll, fg_color="transparent")
        status_frame.pack(padx=20, pady=(10, 0), fill="x")
        self.status_label = ctk.CTkLabel(status_frame, text="A aguardar...", text_color="#00dd77", font=("", 12, "bold"))
        self.status_label.pack(side="left")
        self.progress_text = ctk.CTkLabel(status_frame, text="0%", font=("", 12, "bold"))
        self.progress_text.pack(side="right")
        self.progress = ctk.CTkProgressBar(self.main_scroll, mode="determinate", height=10, progress_color="#3a86ff")
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.set(0)
        self.current_app_label = ctk.CTkLabel(self.main_scroll, text="", font=("", 11), text_color="#aaaaaa")
        self.current_app_label.pack(anchor="w", padx=20)

        # Log Area
        self.log_area = ctk.CTkTextbox(self.main_scroll, fg_color="#0a0a0a", text_color="#00ff88", font=("Consolas", 11), height=120)
        self.log_area.pack(padx=20, pady=10, fill="both", expand=True)
        self.log_area.configure(state="disabled")

        # Botoes
        self.btn_run = ctk.CTkButton(self.main_scroll, text="EXECUTAR DEPLOY", font=("", 14, "bold"), height=40, fg_color="#3a86ff", hover_color="#2a76ef", command=self.start_deploy)
        self.btn_run.pack(pady=(10, 5), padx=20, fill="x")
        self.btn_snapshot = ctk.CTkButton(self.main_scroll, text="GERAR APENAS SNAPSHOT", font=("", 13, "bold"), height=38, fg_color="#2b8a3e", hover_color="#1b7a2e", command=self.start_snapshot_only)
        self.btn_snapshot.pack(pady=(0, 5), padx=20, fill="x")
        self.btn_check_task = ctk.CTkButton(self.main_scroll, text="VERIFICAR TASK AGENDADA DE SNAPSHOT", font=("", 12, "bold"), height=34, fg_color="#555555", hover_color="#444444", command=self.check_snapshot_task)
        self.btn_check_task.pack(pady=(0, 10), padx=20, fill="x")

    def select_all_apps(self):
        for var in self.app_vars.values():
            var.set(True)
        self.log("Todos os softwares foram marcados.")

    def select_none_apps(self):
        for var in self.app_vars.values():
            var.set(False)
        self.log("Todos os softwares foram desmarcados.")

    def log(self, msg, level="INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{ts}] [{level}] {msg}"
        print(log_msg, flush=True)
        if level == "ERRO":
            formatted = f"[{ts}] [ERRO] {msg}\n"
        elif level == "OK":
            formatted = f"[{ts}] [OK] {msg}\n"
        elif level == "AVISO":
            formatted = f"[{ts}] [AVISO] {msg}\n"
        else:
            formatted = f"[{ts}] {msg}\n"
        self.after(0, self._log_safe, formatted)

    def _log_safe(self, linha):
        try:
            self.log_area.configure(state="normal")
            self.log_area.insert("end", linha)
            self.log_area.see("end")
            self.log_area.configure(state="disabled")
        except Exception as e:
            print(f"[ERRO] Falha ao inserir log na UI: {e}", flush=True)

    def update_status(self, text, progress_value=None, current_app_text=None):
        try:
            self.status_label.configure(text=text)
            if progress_value is not None:
                pv = max(0, min(100, progress_value)) / 100
                self.progress.set(pv)
                self.progress_text.configure(text=f"{int(progress_value)}%")
            if current_app_text is not None:
                self.current_app_label.configure(text=current_app_text)
            self.update_idletasks()
        except Exception as e:
            self.log(f"Erro ao atualizar status: {e}", "ERRO")

    def _interpret_snapshot_result(self, raw_result):
        path = None
        success = True
        error = None
        try:
            if isinstance(raw_result, tuple):
                if len(raw_result) >= 3:
                    path, success, error = raw_result[0], raw_result[1], raw_result[2]
                elif len(raw_result) == 2:
                    path, success = raw_result[0], raw_result[1]
                elif len(raw_result) == 1:
                    path = raw_result[0]
            else:
                path = raw_result
                if hasattr(mod_config, "get_last_drive_upload_result"):
                    try:
                        last = mod_config.get_last_drive_upload_result()
                        if isinstance(last, tuple) and len(last) >= 2:
                            success, error = last[0], last[1]
                    except Exception:
                        pass
            if self.drive_upload_disabled:
                success = False
                if not error:
                    error = self.snapshot_upload_error or "Upload para o Drive desabilitado apos pre-checagem."
            if path is None:
                success = False
                if not error:
                    error = "Falha ao gerar snapshot local."
        except Exception as e:
            success = False
            error = f"Erro ao interpretar resultado do snapshot: {e}"
        return path, bool(success), error

    def _call_snapshot_function(self, func, *args, **kwargs):
        """Chama funcao de snapshot injetando callback do Drive ou bloqueando upload."""
        if hasattr(mod_config, "authenticate_google_drive"):
            original_auth = mod_config.authenticate_google_drive
            if self.drive_upload_disabled:
                reason = self.snapshot_upload_error or "Upload desabilitado apos pre-checagem."
                def disabled_auth(*a, **k):
                    return (None, reason, None)
                replacement = disabled_auth
            else:
                def callback_auth(*a, **k):
                    if "callback" not in k or k.get("callback") is None:
                        k["callback"] = self._google_drive_status_background
                    try:
                        return original_auth(*a, **k)
                    except TypeError:
                        k.pop("callback", None)
                        return original_auth(*a, **k)
                replacement = callback_auth
            try:
                mod_config.authenticate_google_drive = replacement
                return func(*args, **kwargs)
            finally:
                mod_config.authenticate_google_drive = original_auth
        return func(*args, **kwargs)

    def _call_snapshot_with_origem(self, func, origem, *args, **kwargs):
        try:
            params = inspect.signature(func).parameters
        except Exception:
            params = {}
        if "origem" in params:
            kwargs["origem"] = origem
        return self._call_snapshot_function(func, *args, **kwargs)

    def _setup_snapshot_scheduler_safe(self):
        if not hasattr(mod_config, "setup_snapshot_scheduler"):
            self.log("setup_snapshot_scheduler() nao disponivel no mod_config.", "AVISO")
            return False
        try:
            ok = mod_config.setup_snapshot_scheduler()
            if ok:
                self.log("[OK] Task CPFANI_SnapshotDiario criada/atualizada.", "OK")
            else:
                self.log("Falha ao criar/atualizar task CPFANI_SnapshotDiario.", "AVISO")
            return bool(ok)
        except Exception as e:
            self.log(f"Erro ao configurar task de snapshot: {e}", "ERRO")
            return False

    def _alert_snapshot_upload_if_needed(self):
        try:
            if getattr(self, "snapshot_upload_success", True) is False:
                path = getattr(self, "snapshot_local_path", None) or "Caminho nao informado"
                reason = getattr(self, "snapshot_upload_error", None) or "Erro desconhecido"
                messagebox.showwarning(
                    "Snapshot salvo apenas localmente",
                    f"O snapshot foi gerado mas NAO foi enviado ao Google Drive.\n\n"
                    f"Motivo: {reason}\n\n"
                    f"Arquivo local: {path}\n\n"
                    f"Verifique:\n"
                    f"- Credenciais OAuth2 (credentials/oauth2_credentials.json)\n"
                    f"- Token valido (C:\\Scripts\\credentials\\token.pickle)\n"
                    f"- Permissao da conta na pasta do Drive\n"
                    f"- Firewall/proxy nao bloqueando Google APIs"
                )
        except Exception as e:
            self.log(f"Erro ao exibir alerta de upload: {e}", "ERRO")

    # ============================================================================
    # MODAL LOCAL/USUARIO - THREAD-SAFE, COMBOBOX DE UNIDADES, LAYOUT CORRIGIDO
    # ============================================================================
    def _show_local_usuario_modal(self, title="Informacoes do Snapshot"):
        """
        Modal thread-safe para coletar Local e Usuario.
        - Agenda criacao na main thread via self.after(0, ...)
        - Aguarda conclusao com threading.Event()
        - ComboBox com lista oficial de unidades CP Fani (inclui 25341 - Dom Pedro)
        - Layout: botoes no bottom (pack side='bottom') ANTES dos campos
        - Atalhos: Enter=OK, Escape=Cancelar
        """
        # Se ja estivermos na main thread, executa diretamente
        if threading.current_thread() is threading.main_thread():
            return self._show_local_usuario_modal_impl(title)

        # Caso contrario, agenda na main thread e aguarda
        event = threading.Event()
        result_container = {"local": None, "usuario": None, "cancelled": True}

        def _run_on_main():
            try:
                local, usuario = self._show_local_usuario_modal_impl(title)
                result_container["local"] = local
                result_container["usuario"] = usuario
                result_container["cancelled"] = (local is None)
            finally:
                event.set()

        self.after(0, _run_on_main)
        event.wait()
        if result_container["cancelled"]:
            return None, None
        return result_container["local"], result_container["usuario"]

    def _show_local_usuario_modal_impl(self, title="Informacoes do Snapshot"):
        """Implementacao real do modal (deve rodar na main thread)."""
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("440x330")
        dialog.minsize(420, 320)
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color="#1e1e1e")

        # Centralizar em relacao a janela principal
        self.update_idletasks()
        px = self.winfo_rootx()
        py = self.winfo_rooty()
        pw = self.winfo_width()
        ph = self.winfo_height()
        dw = 440
        dh = 330
        x = px + (pw - dw) // 2
        y = py + (ph - dh) // 2
        dialog.geometry(f"{dw}x{dh}+{x}+{y}")

        # Frame principal que preenche tudo
        main_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # ---------- BOTOES NO BOTTOM (pack side='bottom' PRIMEIRO) ----------
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x", pady=(10, 0))

        result = {"local": None, "usuario": None, "cancelled": True}

        def on_ok():
            result["local"] = local_combo.get().strip()
            result["usuario"] = usuario_entry.get().strip()
            result["cancelled"] = False
            dialog.destroy()

        def on_cancel():
            result["cancelled"] = True
            dialog.destroy()

        btn_ok = ctk.CTkButton(btn_frame, text="OK", width=100, command=on_ok)
        btn_ok.pack(side="left", padx=10, expand=True)
        btn_cancel = ctk.CTkButton(btn_frame, text="Cancelar", width=100, fg_color="#555555", hover_color="#444444", command=on_cancel)
        btn_cancel.pack(side="right", padx=10, expand=True)

        # ---------- TITULO ----------
        ctk.CTkLabel(main_frame, text=title, font=("", 14, "bold")).pack(pady=(0, 15))

        # ---------- CAMPO LOCAL (COMBOBOX COM UNIDADES OFICIAIS) ----------
        ctk.CTkLabel(main_frame, text="Local (codigo - nome):", font=("", 11)).pack(anchor="w", pady=(0, 5))

        # Pre-selecionar valor salvo se existir
        saved_local = self.local_snapshot if self.local_snapshot != "Nao informado" else ""
        initial_index = 0
        if saved_local:
            try:
                initial_index = UNIDADES_CPFANI.index(saved_local)
            except ValueError:
                # Se valor salvo nao esta na lista, usa o primeiro
                pass

        local_combo = ctk.CTkComboBox(
            main_frame,
            values=UNIDADES_CPFANI,
            width=400,
            height=32,
            font=("", 11),
            dropdown_font=("", 11),
            state="readonly"
        )
        local_combo.pack(fill="x", pady=(0, 10))
        local_combo.set(UNIDADES_CPFANI[initial_index])

        # ---------- CAMPO USUARIO ----------
        ctk.CTkLabel(main_frame, text="Usuario:", font=("", 11)).pack(anchor="w", pady=(0, 5))
        usuario_entry = ctk.CTkEntry(main_frame, width=400, height=32, placeholder_text="Ex: Alex", font=("", 11))
        usuario_entry.pack(fill="x", pady=(0, 0))
        usuario_entry.insert(0, self.usuario_snapshot if self.usuario_snapshot != "Nao informado" else "")

        # ---------- ATALHOS DE TECLADO ----------
        def on_return(event=None):
            on_ok()

        def on_escape(event=None):
            on_cancel()

        dialog.bind("<Return>", on_return)
        dialog.bind("<Escape>", on_escape)
        usuario_entry.bind("<Return>", on_return)
        local_combo.bind("<Return>", on_return)

        # Fechar via X da janela = Cancelar
        dialog.protocol("WM_DELETE_WINDOW", on_cancel)

        # Foco inicial no ComboBox
        local_combo.focus_set()

        # Modal blocking
        self.wait_window(dialog)

        if result["cancelled"]:
            return None, None
        return result["local"], result["usuario"]

    # ============================================================================
    # DEPLOY PRINCIPAL
    # ============================================================================

    def start_deploy(self):
        self.btn_run.configure(state="disabled", text="EXECUTANDO...")
        self.btn_snapshot.configure(state="disabled")
        self.btn_check_task.configure(state="disabled")
        self.progress.set(0)
        self.progress_text.configure(text="0%")
        self.current_app_label.configure(text="")
        threading.Thread(target=self._deploy_worker, daemon=True).start()

    def _deploy_worker(self):
        try:
            self.log("=" * 60, "INFO")
            self.log(f"INICIANDO DEPLOY COMPLETO V{__version__}", "INFO")
            self.log("=" * 60, "INFO")

            # Pre-checagem Drive
            if self.drive_precheck.get():
                self.update_status("Pre-checagem Google Drive...", 5)
                self.log("Executando pre-checagem de autenticacao Google Drive...", "INFO")
                success, error, email = mod_config.pre_check_google_drive_auth(callback=self._google_drive_status_background)
                if not success:
                    self.drive_upload_disabled = True
                    self.snapshot_upload_error = error
                    self.log(f"Pre-checagem Drive falhou: {error}", "AVISO")
                    if not messagebox.askyesno("Pre-checagem Drive falhou", f"Nao foi possivel autenticar no Google Drive:\n{error}\n\nDeseja continuar o deploy SEM upload de snapshot?"):
                        self.log("Deploy cancelado pelo usuario.", "AVISO")
                        self.update_status("Cancelado", 0)
                        self.after(0, self._reset_buttons)
                        return
                    self.log("Usuario optou por continuar sem upload.", "AVISO")
                else:
                    self.log(f"Pre-checagem OK. Conta: {email}", "OK")

            # Modal Local/Usuario
            self.update_status("Aguardando informacoes...", 10)
            local, usuario = self._show_local_usuario_modal("Deploy Completo - Informacoes do Snapshot")
            if local is None:
                self.log("Deploy cancelado (modal fechado).", "AVISO")
                self.update_status("Cancelado", 0)
                self.after(0, self._reset_buttons)
                return
            self.local_snapshot = local
            self.usuario_snapshot = usuario
            mod_config.save_snapshot_info(local, usuario)

            # 1. Branding
            self.update_status("Aplicando branding corporativo...", 15)
            self.log("Aplicando branding...", "INFO")
            mod_config.apply_cpfani_branding(self.bar_var.get())

            # 2. Seguranca/LGPD
            self.update_status("Aplicando politicas de seguranca...", 25)
            self.log("Aplicando seguranca/LGPD...", "INFO")
            mod_config.apply_security_lgpd(apply_lgpd=self.sec_lgpd.get(), disable_hello=self.sec_hello.get())

            # 3. Firewall
            if self.sec_firewall.get():
                self.update_status("Configurando firewall...", 30)
                mod_config.configurar_compartilhamento_rede()

            # 4. Bloatware (remocao nativa)
            if self.sec_bloatware.get():
                self.update_status("Removendo bloatware nativo...", 35)
                bloatware_list = mod_config.SETTINGS.get("bloatware_remove", [])
                mod_config.remove_agressive_bloatware(bloatware_list)

            # 5. Win11Debloat (novo)
            if self.sec_win11debloat.get():
                self.update_status("Executando Win11Debloat...", 40)
                self.log("Executando Win11Debloat (preserva OneDrive, Quick Assist, Wallpaper)...", "INFO")
                mod_config.run_win11debloat()

            # 6. Softwares
            selected_apps = [app for app, var in self.app_vars.items() if var.get()]
            if selected_apps:
                self.update_status("Instalando softwares...", 50)
                self.log(f"Instalando {len(selected_apps)} softwares via mod_instalar...", "INFO")
                for i, app in enumerate(selected_apps):
                    self.update_status(f"Instalando {app}...", 50 + int((i / len(selected_apps)) * 20), f"{app} ({i+1}/{len(selected_apps)})")
                    mod_instalar._choco_install(app, timeout=mod_config.CHOCOLATEY_TIMEOUT, max_retries=mod_config.CHOCO_MAX_RETRIES)

            # 7. Office
            office_choice = self.office_var.get()
            if office_choice != "nenhum":
                self.update_status(f"Instalando {office_choice}...", 70)
                mod_instalar.install_office_suite(office_choice)

            # 8. Drivers
            driver_choice = self.driver_var.get()
            if driver_choice == "fabricante":
                self.update_status("Instalando drivers do fabricante...", 80)
                mod_instalar.install_manufacturer_drivers(mod_config.SETTINGS)
            elif driver_choice == "wu":
                self.update_status("Forcando Windows Update para drivers...", 80)
                mod_instalar.force_windows_update_drivers()

            # 9. Tarefas Agendadas
            if self.task_manutencao.get():
                self.update_status("Agendando manutencao de rede...", 85)
                mod_config.schedule_manutencao_rede()
            if self.task_instalar.get():
                self.update_status("Agendando atualizador de software...", 87)
                mod_config.schedule_instalar_tudo()
            if self.task_reinicio.get():
                self.update_status("Agendando reinicio diario...", 89)
                mod_config.schedule_daily_reboot()
            if self.task_watchdog.get():
                self.update_status("Instalando Self-Healing...", 91)
                mod_config.setup_self_healing()

            # 10. Snapshot Final
            self.update_status("Gerando snapshot final...", 95)
            self.log("Gerando snapshot final do deploy...", "INFO")
            raw_result = self._call_snapshot_with_origem(mod_config.generate_full_snapshot, "Deploy Manual", local=self.local_snapshot, usuario=self.usuario_snapshot)
            snapshot_path, upload_success, upload_error = self._interpret_snapshot_result(raw_result)

            self.snapshot_local_path = snapshot_path
            self.snapshot_upload_success = upload_success
            self.snapshot_upload_error = upload_error

            if snapshot_path:
                self.log(f"[OK] Snapshot gerado: {snapshot_path}", "OK")
                if upload_success:
                    self.log("[OK] Snapshot enviado ao Google Drive.", "OK")
                else:
                    self.log(f"[AVISO] Snapshot local apenas. Motivo: {upload_error}", "AVISO")
            else:
                self.log("[ERRO] Falha ao gerar snapshot.", "ERRO")

            # Scheduler de snapshot
            self._setup_snapshot_scheduler_safe()

            self.update_status("Deploy concluido!", 100)
            self.log("=" * 60, "OK")
            self.log("DEPLOY CONCLUIDO COM SUCESSO", "OK")
            self.log("=" * 60, "OK")
            self._alert_snapshot_upload_if_needed()
            messagebox.showinfo("Sucesso", f"Deploy concluido!\n\nSnapshot: {snapshot_path or 'Falha'}\nUpload Drive: {'OK' if upload_success else 'Falha (apenas local)'}")

        except Exception as e:
            self.log(f"[ERRO CRITICO] {e}", "ERRO")
            traceback.print_exc()
            messagebox.showerror("Erro Critico", f"Falha no deploy:\n{e}")
        finally:
            self.after(0, self._reset_buttons)

    def _reset_buttons(self):
        self.btn_run.configure(state="normal", text="EXECUTAR DEPLOY")
        self.btn_snapshot.configure(state="normal")
        self.btn_check_task.configure(state="normal")

    # ============================================================================
    # SNAPSHOT ONLY
    # ============================================================================

    def start_snapshot_only(self):
        self.btn_snapshot.configure(state="disabled", text="GERANDO...")
        self.btn_run.configure(state="disabled")
        self.btn_check_task.configure(state="disabled")
        threading.Thread(target=self._snapshot_worker, daemon=True).start()

    def _snapshot_worker(self):
        try:
            self.log("=" * 60, "INFO")
            self.log("GERANDO APENAS SNAPSHOT", "INFO")
            self.log("=" * 60, "INFO")
            local, usuario = self._show_local_usuario_modal("Gerar Snapshot - Informacoes")
            if local is None:
                self.log("Snapshot cancelado.", "AVISO")
                return
            self.local_snapshot = local
            self.usuario_snapshot = usuario
            mod_config.save_snapshot_info(local, usuario)

            raw_result = self._call_snapshot_with_origem(mod_config.generate_full_snapshot, "Deploy Manual", local=local, usuario=usuario, allow_interactive_drive=True)
            snapshot_path, upload_success, upload_error = self._interpret_snapshot_result(raw_result)

            self.snapshot_local_path = snapshot_path
            self.snapshot_upload_success = upload_success
            self.snapshot_upload_error = upload_error

            if snapshot_path:
                self.log(f"[OK] Snapshot: {snapshot_path}", "OK")
                if upload_success:
                    self.log("[OK] Enviado ao Drive.", "OK")
                else:
                    self.log(f"[AVISO] Apenas local: {upload_error}", "AVISO")
            else:
                self.log("[ERRO] Falha no snapshot.", "ERRO")

            self._setup_snapshot_scheduler_safe()
            self._alert_snapshot_upload_if_needed()
            messagebox.showinfo("Snapshot", f"Snapshot gerado!\n\nArquivo: {snapshot_path}\nDrive: {'OK' if upload_success else 'Falha (local)'}")
        except Exception as e:
            self.log(f"[ERRO] {e}", "ERRO")
            traceback.print_exc()
            messagebox.showerror("Erro", f"Falha ao gerar snapshot:\n{e}")
        finally:
            self.after(0, lambda: self.btn_snapshot.configure(state="normal", text="GERAR APENAS SNAPSHOT"))
            self.after(0, lambda: self.btn_run.configure(state="normal"))
            self.after(0, lambda: self.btn_check_task.configure(state="normal"))

    # ============================================================================
    # VERIFICAR TASK
    # ============================================================================

    def check_snapshot_task(self):
        self.log("Verificando tarefa agendada de snapshot...", "INFO")
        exists, msg = mod_config.check_snapshot_scheduler()
        if exists:
            messagebox.showinfo("Task Encontrada", msg)
        else:
            messagebox.showwarning("Task Nao Encontrada", msg)

if __name__ == "__main__":
    app = CPFani_GUI()
    app.mainloop()