# -*- coding: utf-8 -*-
"""gui.py - V6.5.0 (CP Fani: Enterprise Dark UI, Sidebar Navigation, Modern Layout)"""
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
import queue
import time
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

# ============================================================================
# PALETA ENTERPRISE DARK - CORES CORPORATIVAS REFINADAS
# ============================================================================
COLORS = {
    "bg_primary": "#0F1115",        # Fundo principal - grafite profundo
    "bg_panel": "#161920",          # Painéis / Sidebar
    "bg_card": "#1C2029",           # Inputs e cards internos
    "bg_hover": "#262B36",          # Hover botões secundários
    "border_subtle": "#252A34",     # Bordas sutis 1px
    "text_primary": "#E6EDF3",      # Texto principal
    "text_secondary": "#8B949E",    # Labels, subtítulos
    "text_muted": "#6A737D",        # Texto desabilitado/placeholder
    "accent_blue": "#2563EB",       # Botão primário - azul corporativo
    "accent_blue_hover": "#1D4ED8",
    "accent_green": "#10B981",      # Sucesso
    "accent_amber": "#F59E0B",      # Alerta
    "accent_red": "#EF4444",        # Erro
    "accent_blue_bg": "#1E3A5F",    # Background para cards de ação primária
    "console_bg": "#0D1117",        # Console/logs
    "console_text": "#E6EDF3",
    "sidebar_active": "#1E3A5F",    # Item ativo na sidebar
}

# ============================================================================
# CONSTANTES E LISTAS OFICIAIS
# ============================================================================
UNIDADES_CPFANI = [
    "BPCS – LOJA", "4830 – MATRIZ", "4842 – METRÓPOLE", "5152 – CORAÇÃO",
    "6105 – ASSAI", "6106 – DIREITA", "6110 – AROUCHE", "8001 – DOM JOSÉ",
    "12055 – SÃO BENTO", "11576 – D'AVÓ", "12605 – COOP", "12645 – LIGHT",
    "20371 – METRÔ LUZ", "21502 – BB_SBC", "23000 – OUTLET", "12056 – MARECHAL",
    "14120 – ARPEL SBC", "14353 – ARPEL SP", "23379 – Piraporinha",
    "25341 – Dom Pedro",
]

OFFICE_OPTIONS = [
    ("nenhum", "Nenhum", "Pular instalação de suíte Office"),
    ("office2021", "Office 2021 LTSC", "Instalação via ODT (setup.exe + configuration.xml)"),
    ("onlyoffice", "OnlyOffice", "Alternativa open source via Chocolatey"),
    ("artcraft", "ArtCraft Office", "Migração ArtCraft via office-migration.bat (4 etapas)"),
]

DRIVER_OPTIONS = [
    ("nenhum", "Ignorar", "Não instalar drivers automaticamente"),
    ("fabricante", "Fabricante (Dell/HP/Lenovo/ASUS/Acer)", "Assistente oficial do fabricante via Chocolatey"),
    ("wu", "Windows Update (Forçar)", "Buscar e instalar drivers via Windows Update"),
]

# ============================================================================
# CALLBACK GOOGLE DRIVE (COMPARTILHADO)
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
            print(f"[AVISO] Falha no callback Drive: {e}", flush=True)

# ============================================================================
# CLASSE PRINCIPAL - CPFani_GUI
# ============================================================================
class CPFani_GUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"CP FANI · IT PROVISIONING  v{__version__}")
        self.geometry("960x680")
        self.minsize(900, 620)
        self.configure(fg_color=COLORS["bg_primary"])
        
        # Centralizar na tela
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (960 // 2)
        y = (self.winfo_screenheight() // 2) - (680 // 2)
        self.geometry(f"960x680+{x}+{y}")

        # Estado
        self.local_snapshot = "Nao informado"
        self.usuario_snapshot = "Nao informado"
        self.snapshot_local_path = None
        self.snapshot_upload_success = True
        self.snapshot_upload_error = None
        self.drive_upload_disabled = False
        self.current_view = "provisionamento"
        self.drive_precheck = ctk.BooleanVar(value=False)
        
        # Log queue para performance (buffer)
        self._log_queue = queue.Queue()
        self._log_flush_interval = 100  # ms
        self._pending_logs = []
        
        # Carregar dados persistidos
        self._load_persisted_snapshot_info()

        global _GOOGLE_DRIVE_STATUS_CALLBACK
        _GOOGLE_DRIVE_STATUS_CALLBACK = self._google_drive_status_background

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self._start_log_flusher()

    # -------------------------------------------------------------------------
    # PERSISTÊNCIA LOCAL/USUÁRIO
    # -------------------------------------------------------------------------
    def _load_persisted_snapshot_info(self):
        try:
            if hasattr(mod_config, "load_snapshot_info"):
                local, usuario = mod_config.load_snapshot_info()
                if local:
                    self.local_snapshot = local
                if usuario:
                    self.usuario_snapshot = usuario
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # CALLBACKS GOOGLE DRIVE
    # -------------------------------------------------------------------------
    def _google_drive_status_background(self, message):
        try:
            self.after(0, self._google_drive_status_ui, str(message))
        except Exception as e:
            print(f"[AVISO] Falha ao agendar status Drive: {e}", flush=True)

    def _google_drive_status_ui(self, message):
        try:
            if hasattr(self, 'drive_status_label'):
                self.drive_status_label.configure(text=message)
            if hasattr(self, 'status_drive_indicator'):
                if "OK" in message or "conectada" in message.lower():
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_green"])
                elif "Falha" in message or "Erro" in message:
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_red"])
                else:
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_amber"])
        except Exception as e:
            print(f"[AVISO] Falha ao atualizar status Drive: {e}", flush=True)

    # -------------------------------------------------------------------------
    # LOG QUEUE FLUSHER (PERFORMANCE)
    # -------------------------------------------------------------------------
    def _start_log_flusher(self):
        def flush():
            try:
                while True:
                    try:
                        item = self._log_queue.get_nowait()
                        self._pending_logs.append(item)
                    except queue.Empty:
                        break
                if self._pending_logs:
                    self.log_area.configure(state="normal")
                    for ts, level, msg in self._pending_logs:
                        if level == "ERRO":
                            tag = "err"
                            prefix = f"[{ts}] [ERRO] "
                        elif level == "OK":
                            tag = "ok"
                            prefix = f"[{ts}] [OK] "
                        elif level == "AVISO":
                            tag = "warn"
                            prefix = f"[{ts}] [AVISO] "
                        else:
                            tag = ""
                            prefix = f"[{ts}] "
                        self.log_area.insert("end", prefix + msg + "\n", tag)
                    self._pending_logs.clear()
                    self.log_area.see("end")
                    self.log_area.configure(state="disabled")
            except Exception:
                pass
            self.after(self._log_flush_interval, flush)
        self.after(self._log_flush_interval, flush)

    def log(self, msg, level="INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{ts}] [{level}] {msg}"
        print(log_msg, flush=True)
        self._log_queue.put((ts, level, msg))

    # -------------------------------------------------------------------------
    # UI BUILD
    # -------------------------------------------------------------------------
    def _build_ui(self):
        # Configurar grid principal: Sidebar (260px) + Área Principal (1fr)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ======================================================================
        # SIDEBAR ESQUERDA (260px FIXA)
        # ======================================================================
        self.sidebar = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], corner_radius=0, width=260)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(4, weight=1)  # Espaço flexível antes do rodapé

        # --- Cabeçalho Sidebar ---
        header_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_frame.pack(fill="x", padx=16, pady=(16, 8))

        if HAS_PIL:
            logo_path = os.path.join(os.path.dirname(__file__), "resources", "logo_cpfani.png")
            if os.path.exists(logo_path):
                try:
                    img = Image.open(logo_path)
                    logo_img = ctk.CTkImage(img, size=(140, 40))
                    logo_label = ctk.CTkLabel(header_frame, image=logo_img, text="")
                    logo_label.pack(anchor="w")
                except Exception:
                    pass

        title_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_frame.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(title_frame, text="CP FANI", font=("Segoe UI", 16, "bold"), text_color=COLORS["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(title_frame, text="IT PROVISIONING", font=("Segoe UI", 11), text_color=COLORS["text_secondary"]).pack(anchor="w")
        
        # Badge versão
        version_badge = ctk.CTkLabel(title_frame, text=f"v{__version__}", font=("Segoe UI", 10, "bold"),
                                     text_color=COLORS["accent_blue"], fg_color=COLORS["accent_blue_bg"],
                                     corner_radius=4, padx=8, pady=2)
        version_badge.pack(anchor="w", pady=(4, 0))

        # --- Bloco Identificação da Estação (Integrado na Sidebar) ---
        id_card = ctk.CTkFrame(self.sidebar, fg_color=COLORS["bg_card"], corner_radius=6,
                               border_width=1, border_color=COLORS["border_subtle"])
        id_card.pack(fill="x", padx=12, pady=(8, 12))

        ctk.CTkLabel(id_card, text="IDENTIFICAÇÃO DA ESTAÇÃO", font=("Segoe UI", 11, "bold"),
                     text_color=COLORS["text_secondary"]).pack(anchor="w", padx=12, pady=(10, 8))

        # Local (ComboBox)
        ctk.CTkLabel(id_card, text="Unidade", font=("Segoe UI", 11), text_color=COLORS["text_primary"]).pack(anchor="w", padx=12)
        self.local_combo = ctk.CTkComboBox(id_card, values=UNIDADES_CPFANI, width=236, height=34,
                                           font=("Segoe UI", 11), dropdown_font=("Segoe UI", 11),
                                           fg_color=COLORS["bg_primary"], border_color=COLORS["border_subtle"],
                                           button_color=COLORS["accent_blue"], button_hover_color=COLORS["accent_blue_hover"],
                                           state="readonly", corner_radius=6)
        self.local_combo.pack(padx=12, pady=(0, 8), fill="x")
        self.local_combo.set(self.local_snapshot if self.local_snapshot != "Nao informado" else UNIDADES_CPFANI[0])

        # Usuário/Técnico (Entry)
        ctk.CTkLabel(id_card, text="Técnico / Usuário", font=("Segoe UI", 11), text_color=COLORS["text_primary"]).pack(anchor="w", padx=12)
        self.usuario_entry = ctk.CTkEntry(id_card, width=236, height=34, placeholder_text="Ex: Alex",
                                          font=("Segoe UI", 11), fg_color=COLORS["bg_primary"],
                                          border_color=COLORS["border_subtle"], corner_radius=6)
        self.usuario_entry.pack(padx=12, pady=(0, 12), fill="x")
        self.usuario_entry.insert(0, self.usuario_snapshot if self.usuario_snapshot != "Nao informado" else "")

        # --- Navegação Lateral (Menu) ---
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=8, pady=8)

        self.nav_buttons = {}
        nav_items = [
            ("provisionamento", "Provisionamento", "Configuração e execução do deploy"),
            ("inventario", "Inventário & Drive", "Snapshot, status Drive, task agendada"),
            ("console", "Console de Execução", "Logs expandidos, copiar/limpar"),
        ]

        for view_id, label, tooltip in nav_items:
            btn = ctk.CTkButton(nav_frame, text=label, font=("Segoe UI", 12),
                                fg_color="transparent", text_color=COLORS["text_secondary"],
                                hover_color=COLORS["bg_card"], corner_radius=6, height=38,
                                anchor="w", command=lambda v=view_id: self._switch_view(v))
            btn.pack(fill="x", pady=2)
            self.nav_buttons[view_id] = btn

        # --- Rodapé Sidebar (Status Drive) ---
        footer_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer_frame.pack(fill="x", side="bottom", padx=12, pady=12)

        drive_status_row = ctk.CTkFrame(footer_frame, fg_color=COLORS["bg_card"], corner_radius=6,
                                        border_width=1, border_color=COLORS["border_subtle"])
        drive_status_row.pack(fill="x")
        
        self.status_drive_indicator = ctk.CTkLabel(drive_status_row, text="●", font=("Segoe UI", 12),
                                                    text_color=COLORS["text_muted"])
        self.status_drive_indicator.pack(side="left", padx=12, pady=10)
        self.drive_status_label = ctk.CTkLabel(drive_status_row, text="Google Drive: Aguardando...",
                                                font=("Segoe UI", 10), text_color=COLORS["text_secondary"])
        self.drive_status_label.pack(side="left", padx=(0, 12), pady=10)

        # ======================================================================
        # ÁREA PRINCIPAL (DIREITA) - Abas/Views
        # ======================================================================
        self.main_area = ctk.CTkFrame(self, fg_color=COLORS["bg_primary"], corner_radius=0)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_rowconfigure(0, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        # Container de views (stack)
        self.views_container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.views_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.views_container.grid_rowconfigure(0, weight=1)
        self.views_container.grid_columnconfigure(0, weight=1)

        # Criar as 3 views
        self.view_provisionamento = self._build_view_provisionamento()
        self.view_inventario = self._build_view_inventario()
        self.view_console = self._build_view_console()

        # Mostrar view inicial
        self._switch_view("provisionamento")

        # ======================================================================
        # BARRA DE AÇÃO FIXA NO RODAPÉ (Global)
        # ======================================================================
        self.action_bar = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], corner_radius=0,
                                        border_width=1, border_color=COLORS["border_subtle"], height=72)
        self.action_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.action_bar.grid_propagate(False)
        self.action_bar.grid_columnconfigure(1, weight=1)

        # Lado esquerdo: Status + Progresso
        left_status = ctk.CTkFrame(self.action_bar, fg_color="transparent")
        left_status.grid(row=0, column=0, sticky="w", padx=20, pady=10)

        self.current_stage_label = ctk.CTkLabel(left_status, text="Aguardando...", font=("Segoe UI", 12, "bold"),
                                                 text_color=COLORS["text_primary"])
        self.current_stage_label.pack(anchor="w")
        
        progress_row = ctk.CTkFrame(left_status, fg_color="transparent")
        progress_row.pack(fill="x", pady=(4, 0))
        
        self.progress_bar = ctk.CTkProgressBar(progress_row, width=280, height=6, progress_color=COLORS["accent_blue"],
                                                fg_color=COLORS["bg_card"], corner_radius=3, mode="determinate")
        self.progress_bar.pack(side="left")
        self.progress_bar.set(0)
        
        self.progress_pct_label = ctk.CTkLabel(progress_row, text="0%", font=("Segoe UI", 11, "bold"),
                                                text_color=COLORS["text_secondary"], width=40)
        self.progress_pct_label.pack(side="left", padx=(8, 0))

        # Lado direito: Botões principais
        right_actions = ctk.CTkFrame(self.action_bar, fg_color="transparent")
        right_actions.grid(row=0, column=2, sticky="e", padx=20, pady=10)

        self.btn_snapshot = ctk.CTkButton(right_actions, text="Gerar Snapshot", font=("Segoe UI", 12, "bold"),
                                           width=150, height=40, fg_color=COLORS["bg_card"],
                                           hover_color=COLORS["bg_hover"], border_width=1,
                                           border_color=COLORS["border_subtle"], text_color=COLORS["text_primary"],
                                           corner_radius=6, command=self.start_snapshot_only)
        self.btn_snapshot.pack(side="left", padx=(0, 10))

        self.btn_deploy = ctk.CTkButton(right_actions, text="Iniciar Provisionamento", font=("Segoe UI", 13, "bold"),
                                         width=220, height=44, fg_color=COLORS["accent_blue"],
                                         hover_color=COLORS["accent_blue_hover"], text_color="#FFFFFF",
                                         corner_radius=6, command=self.start_deploy)
        self.btn_deploy.pack(side="left")

    # -------------------------------------------------------------------------
    # VIEW SWITCHING
    # -------------------------------------------------------------------------
    def _switch_view(self, view_id):
        self.current_view = view_id
        # Esconder todas
        for v in [self.view_provisionamento, self.view_inventario, self.view_console]:
            v.grid_forget()
        # Mostrar selecionada
        getattr(self, f"view_{view_id}").grid(row=0, column=0, sticky="nsew")
        # Atualizar botões nav
        for vid, btn in self.nav_buttons.items():
            if vid == view_id:
                btn.configure(fg_color=COLORS["sidebar_active"], text_color=COLORS["accent_blue"])
            else:
                btn.configure(fg_color="transparent", text_color=COLORS["text_secondary"])

    # -------------------------------------------------------------------------
    # VIEW 1: PROVISIONAMENTO
    # -------------------------------------------------------------------------
    def _build_view_provisionamento(self):
        view = ctk.CTkScrollableFrame(self.views_container, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)
        view.grid_columnconfigure(1, weight=1)

        # ====== COLUNA ESQUERDA ======
        left_col = ctk.CTkFrame(view, fg_color="transparent")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)

        # --- Sistema & Segurança ---
        card = self._make_card(left_col, "Sistema & Segurança")
        card.pack(fill="x", pady=(0, 12))

        # Barra de tarefas
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text="Barra de Tarefas", font=("Segoe UI", 11), text_color=COLORS["text_secondary"]).pack(anchor="w")
        self.bar_var = ctk.StringVar(value="nenhum")
        bar_frame = ctk.CTkFrame(card, fg_color="transparent")
        bar_frame.pack(fill="x", pady=(0, 8))
        for val, label in [("nenhum", "Manter Atual"), ("left", "Esquerda"), ("center", "Centro")]:
            ctk.CTkRadioButton(bar_frame, text=label, variable=self.bar_var, value=val,
                               font=("Segoe UI", 11), text_color=COLORS["text_primary"],
                               fg_color=COLORS["accent_blue"], hover_color=COLORS["accent_blue_hover"],
                               border_color=COLORS["border_subtle"]).pack(side="left", padx=8)

        # Checkboxes segurança
        checks = [
            ("sec_lgpd", "Políticas LGPD + NTP.br"),
            ("sec_hello", "Desabilitar Windows Hello / Biometria"),
            ("sec_firewall", "Firewall SMB/RPC (Whitelist)"),
            ("sec_bloatware", "Remoção Bloatware Nativo"),
            ("sec_win11debloat", "Win11Debloat (Preserva OneDrive, Quick Assist, Wallpaper)"),
            ("sec_remote_pwd", "Aplicar Senha de Acesso Remoto (AnyDesk/RustDesk)"),
        ]
        for attr, label in checks:
            default = True
            if attr == "sec_remote_pwd":
                default = mod_config.REMOTE_ACCESS_ENABLED
            var = ctk.BooleanVar(value=default)
            setattr(self, attr, var)
            ctk.CTkCheckBox(card, text=label, variable=var, font=("Segoe UI", 11),
                            text_color=COLORS["text_primary"], fg_color=COLORS["accent_blue"],
                            hover_color=COLORS["accent_blue_hover"], border_color=COLORS["border_subtle"],
                            checkbox_width=20, checkbox_height=20).pack(anchor="w", padx=4, pady=3)

        # Botão ação rápida: Definir Senha Remota
        btn_remote = ctk.CTkButton(card, text="Definir Senha Remota (AnyDesk/RustDesk)", font=("Segoe UI", 11, "bold"),
                                    height=32, fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                    border_width=1, border_color=COLORS["border_subtle"],
                                    text_color=COLORS["text_primary"], corner_radius=6,
                                    command=self._quick_remote_password)
        btn_remote.pack(anchor="w", padx=4, pady=(8, 4), fill="x")

        # --- Suíte Office (Seleção Única) ---
        card = self._make_card(left_col, "Suíte Office")
        card.pack(fill="x", pady=(0, 12))
        self.office_var = ctk.StringVar(value="office2021")
        for val, label, tooltip in OFFICE_OPTIONS:
            rb = ctk.CTkRadioButton(card, text=label, variable=self.office_var, value=val,
                                     font=("Segoe UI", 11), text_color=COLORS["text_primary"],
                                     fg_color=COLORS["accent_blue"], hover_color=COLORS["accent_blue_hover"],
                                     border_color=COLORS["border_subtle"])
            rb.pack(anchor="w", padx=4, pady=3)
            # Tooltip simples via bind
            self._add_tooltip(rb, tooltip)

        # --- Drivers & Automação ---
        card = self._make_card(left_col, "Drivers & Automação")
        card.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(card, text="Gestão de Drivers", font=("Segoe UI", 11), text_color=COLORS["text_secondary"]).pack(anchor="w", pady=(0, 4))
        self.driver_var = ctk.StringVar(value="fabricante")
        for val, label, tooltip in DRIVER_OPTIONS:
            rb = ctk.CTkRadioButton(card, text=label, variable=self.driver_var, value=val,
                                     font=("Segoe UI", 11), text_color=COLORS["text_primary"],
                                     fg_color=COLORS["accent_blue"], hover_color=COLORS["accent_blue_hover"],
                                     border_color=COLORS["border_subtle"])
            rb.pack(anchor="w", padx=4, pady=2)
            self._add_tooltip(rb, tooltip)

        ctk.CTkLabel(card, text="Tarefas Agendadas", font=("Segoe UI", 11), text_color=COLORS["text_secondary"]).pack(anchor="w", pady=(10, 4))
        tasks = [
            ("task_watchdog", "Self-Healing Watchdog (Wallpaper + AnyDesk)", True),
            ("task_manutencao", "Manutenção de Rede (DHCP/DNS 08:00)", False),
            ("task_instalar", "Atualizador de Software (Logon)", False),
            ("task_reinicio", "Reinício Diário Automático (21:00)", False),
        ]
        for attr, label, default in tasks:
            var = ctk.BooleanVar(value=default)
            setattr(self, attr, var)
            ctk.CTkCheckBox(card, text=label, variable=var, font=("Segoe UI", 11),
                            text_color=COLORS["text_primary"], fg_color=COLORS["accent_blue"],
                            hover_color=COLORS["accent_blue_hover"], border_color=COLORS["border_subtle"],
                            checkbox_width=20, checkbox_height=20).pack(anchor="w", padx=4, pady=3)

        # ====== COLUNA DIREITA ======
        right_col = ctk.CTkFrame(view, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=0)

        # --- Aplicativos Corporativos ---
        card = self._make_card(right_col, "Aplicativos Corporativos")
        card.pack(fill="x", pady=(0, 12))

        apps_header = ctk.CTkFrame(card, fg_color="transparent")
        apps_header.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(apps_header, text="Seleção", font=("Segoe UI", 11), text_color=COLORS["text_secondary"]).pack(side="left")
        
        btn_frame = ctk.CTkFrame(apps_header, fg_color="transparent")
        btn_frame.pack(side="right")
        self.btn_select_all = ctk.CTkButton(btn_frame, text="Todos", width=70, height=26, font=("Segoe UI", 10),
                                             fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                             border_width=1, border_color=COLORS["border_subtle"],
                                             text_color=COLORS["text_primary"], corner_radius=4,
                                             command=lambda: self._toggle_all_apps(True))
        self.btn_select_all.pack(side="left", padx=4)
        self.btn_clear_all = ctk.CTkButton(btn_frame, text="Nenhum", width=70, height=26, font=("Segoe UI", 10),
                                            fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                            border_width=1, border_color=COLORS["border_subtle"],
                                            text_color=COLORS["text_primary"], corner_radius=4,
                                            command=lambda: self._toggle_all_apps(False))
        self.btn_clear_all.pack(side="left", padx=4)

        # Grid de apps (3 colunas)
        self.apps_to_install = mod_config.SETTINGS.get("apps", {}).get("choco", [])
        self.app_vars = {}
        apps_grid = ctk.CTkFrame(card, fg_color="transparent")
        apps_grid.pack(fill="x")
        for i, app in enumerate(self.apps_to_install):
            var = ctk.BooleanVar(value=True)
            self.app_vars[app] = var
            row, col = divmod(i, 3)
            cb = ctk.CTkCheckBox(apps_grid, text=app.capitalize(), variable=var, font=("Segoe UI", 11),
                                 text_color=COLORS["text_primary"], fg_color=COLORS["accent_blue"],
                                 hover_color=COLORS["accent_blue_hover"], border_color=COLORS["border_subtle"],
                                 checkbox_width=20, checkbox_height=20)
            cb.grid(row=row, column=col, padx=8, pady=6, sticky="w")
        # Ajustar colunas
        for c in range(3):
            apps_grid.grid_columnconfigure(c, weight=1)

        # --- Mini Console (Tempo Real) ---
        card = self._make_card(right_col, "Console em Tempo Real")
        card.pack(fill="both", expand=True, pady=(0, 0))
        
        self.mini_console = ctk.CTkTextbox(card, fg_color=COLORS["console_bg"], text_color=COLORS["console_text"],
                                            font=("Cascadia Code", 10), height=180, corner_radius=6,
                                            border_width=1, border_color=COLORS["border_subtle"])
        self.mini_console.pack(fill="both", expand=True, padx=8, pady=8)
        self.mini_console.configure(state="disabled")
        self.mini_console.tag_config("err", foreground=COLORS["accent_red"])
        self.mini_console.tag_config("ok", foreground=COLORS["accent_green"])
        self.mini_console.tag_config("warn", foreground=COLORS["accent_amber"])

        return view

    # -------------------------------------------------------------------------
    # VIEW 2: INVENTÁRIO & DRIVE
    # -------------------------------------------------------------------------
    def _build_view_inventario(self):
        view = ctk.CTkFrame(self.views_container, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        # --- Card Ações ---
        actions_card = self._make_card(view, "Ações de Inventário")
        actions_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        btn_row = ctk.CTkFrame(actions_card, fg_color="transparent")
        btn_row.pack(fill="x", padx=4, pady=4)

        self.btn_gen_snapshot = ctk.CTkButton(btn_row, text="Gerar Snapshot Completo", font=("Segoe UI", 12, "bold"),
                                               height=40, fg_color=COLORS["accent_blue"], hover_color=COLORS["accent_blue_hover"],
                                               corner_radius=6, command=self.start_snapshot_only)
        self.btn_gen_snapshot.pack(side="left", padx=4, fill="x", expand=True)

        self.btn_check_drive = ctk.CTkButton(btn_row, text="Verificar Google Drive", font=("Segoe UI", 12),
                                              height=40, fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                              border_width=1, border_color=COLORS["border_subtle"],
                                              corner_radius=6, command=self._check_drive_status)
        self.btn_check_drive.pack(side="left", padx=4, fill="x", expand=True)

        self.btn_check_task = ctk.CTkButton(btn_row, text="Verificar Task Agendada", font=("Segoe UI", 12),
                                             height=40, fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                             border_width=1, border_color=COLORS["border_subtle"],
                                             corner_radius=6, command=self.check_snapshot_task)
        self.btn_check_task.pack(side="left", padx=4, fill="x", expand=True)

        # --- Opção Pre-checagem Drive ---
        precheck_row = ctk.CTkFrame(actions_card, fg_color="transparent")
        precheck_row.pack(fill="x", padx=4, pady=(0, 4))
        ctk.CTkCheckBox(precheck_row, text="Verificar Google Drive antes de iniciar deploy",
                        variable=self.drive_precheck, font=("Segoe UI", 11),
                        text_color=COLORS["text_primary"], fg_color=COLORS["accent_blue"],
                        hover_color=COLORS["accent_blue_hover"], border_color=COLORS["border_subtle"],
                        checkbox_width=20, checkbox_height=20).pack(side="left", padx=4)

        # --- Card Status Drive ---
        drive_card = self._make_card(view, "Status Google Drive OAuth2")
        drive_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        drive_card.grid_columnconfigure(0, weight=1)

        self.drive_status_text = ctk.CTkTextbox(drive_card, fg_color=COLORS["bg_card"], text_color=COLORS["text_primary"],
                                                 font=("Cascadia Code", 11), height=160, corner_radius=6,
                                                 border_width=1, border_color=COLORS["border_subtle"])
        self.drive_status_text.pack(fill="both", expand=True, padx=8, pady=8)
        self.drive_status_text.configure(state="disabled")
        self.drive_status_text.tag_config("ok", foreground=COLORS["accent_green"])
        self.drive_status_text.tag_config("err", foreground=COLORS["accent_red"])
        self.drive_status_text.tag_config("warn", foreground=COLORS["accent_amber"])
        self.drive_status_text.tag_config("info", foreground=COLORS["text_secondary"])

        # --- Card Último Snapshot ---
        snap_card = self._make_card(view, "Último Snapshot Gerado")
        snap_card.grid(row=2, column=0, sticky="ew")

        self.last_snap_label = ctk.CTkLabel(snap_card, text="Nenhum snapshot gerado nesta sessão.",
                                             font=("Segoe UI", 11), text_color=COLORS["text_secondary"])
        self.last_snap_label.pack(padx=12, pady=12)

        # --- Card Manutenção: Credenciais WAM / Entra ID ---
        wam_card = self._make_card(view, "Manutenção: Credenciais WAM / Entra ID")
        wam_card.grid(row=3, column=0, sticky="ew", pady=(12, 0))

        wam_row = ctk.CTkFrame(wam_card, fg_color="transparent")
        wam_row.pack(fill="x", padx=4, pady=4)

        self.wam_fix_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(wam_row, text="Limpar Cache Credenciais WAM / Entra ID (no deploy)",
                        variable=self.wam_fix_var, font=("Segoe UI", 11),
                        text_color=COLORS["text_primary"], fg_color=COLORS["accent_blue"],
                        hover_color=COLORS["accent_blue_hover"], border_color=COLORS["border_subtle"],
                        checkbox_width=20, checkbox_height=20).pack(side="left", padx=4)

        self.btn_wam_fix = ctk.CTkButton(wam_row, text="Corrigir Credenciais WAM / Entra ID", font=("Segoe UI", 11, "bold"),
                                          height=32, fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                          border_width=1, border_color=COLORS["border_subtle"],
                                          text_color=COLORS["text_primary"], corner_radius=6,
                                          command=self._quick_wam_fix)
        self.btn_wam_fix.pack(side="right", padx=4)

        return view

    # -------------------------------------------------------------------------
    # VIEW 3: CONSOLE DE EXECUÇÃO
    # -------------------------------------------------------------------------
    def _build_view_console(self):
        view = ctk.CTkFrame(self.views_container, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(0, weight=1)

        # Header com controles
        header = ctk.CTkFrame(view, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(header, text="Console de Execução", font=("Segoe UI", 14, "bold"),
                     text_color=COLORS["text_primary"]).pack(side="left")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")
        
        self.btn_copy_log = ctk.CTkButton(controls, text="Copiar Log", width=100, height=32,
                                           fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                           border_width=1, border_color=COLORS["border_subtle"],
                                           corner_radius=6, command=self._copy_console_log)
        self.btn_copy_log.pack(side="left", padx=4)
        
        self.btn_clear_log = ctk.CTkButton(controls, text="Limpar Log", width=100, height=32,
                                            fg_color=COLORS["bg_card"], hover_color=COLORS["bg_hover"],
                                            border_width=1, border_color=COLORS["border_subtle"],
                                            corner_radius=6, command=self._clear_console_log)
        self.btn_clear_log.pack(side="left", padx=4)

        # Console expandido
        self.console_area = ctk.CTkTextbox(view, fg_color=COLORS["console_bg"], text_color=COLORS["console_text"],
                                            font=("Cascadia Code", 11), corner_radius=6,
                                            border_width=1, border_color=COLORS["border_subtle"])
        self.console_area.grid(row=1, column=0, sticky="nsew")
        self.console_area.configure(state="disabled")
        self.console_area.tag_config("err", foreground=COLORS["accent_red"])
        self.console_area.tag_config("ok", foreground=COLORS["accent_green"])
        self.console_area.tag_config("warn", foreground=COLORS["accent_amber"])
        self.console_area.tag_config("info", foreground=COLORS["text_secondary"])
        self.console_area.tag_config("cmd", foreground=COLORS["accent_blue"])

        return view

    # -------------------------------------------------------------------------
    # HELPERS UI
    # -------------------------------------------------------------------------
    def _make_card(self, parent, title):
        """Cria um card padronizado com título."""
        card = ctk.CTkFrame(parent, fg_color=COLORS["bg_panel"], corner_radius=8,
                            border_width=1, border_color=COLORS["border_subtle"])
        if title:
            header = ctk.CTkFrame(card, fg_color="transparent")
            header.pack(fill="x", padx=16, pady=(12, 8))
            ctk.CTkLabel(header, text=title, font=("Segoe UI", 13, "bold"),
                         text_color=COLORS["text_primary"]).pack(anchor="w")
        return card

    def _add_tooltip(self, widget, text):
        """Tooltip simples via bind enter/leave."""
        tooltip = None
        def enter(e):
            nonlocal tooltip
            x, y = widget.winfo_rootx() + 20, widget.winfo_rooty() + 30
            tooltip = ctk.CTkToplevel(widget)
            tooltip.overrideredirect(True)
            tooltip.geometry(f"+{x}+{y}")
            tooltip.attributes("-topmost", True)
            label = ctk.CTkLabel(tooltip, text=text, font=("Segoe UI", 10),
                                 fg_color=COLORS["bg_card"], text_color=COLORS["text_secondary"],
                                 corner_radius=4, padx=8, pady=4)
            label.pack()
        def leave(e):
            nonlocal tooltip
            if tooltip:
                tooltip.destroy()
                tooltip = None
        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave)

    def _toggle_all_apps(self, select_all):
        for var in self.app_vars.values():
            var.set(select_all)

    # -------------------------------------------------------------------------
    # EVENTOS / CALLBACKS
    # -------------------------------------------------------------------------
    def _on_closing(self):
        if messagebox.askokcancel("Sair", "Deseja realmente sair do provisionamento?"):
            self.log("Interface fechada pelo usuário.", "INFO")
            self.destroy()

    def _google_drive_status_ui(self, message):
        try:
            if hasattr(self, 'drive_status_label'):
                self.drive_status_label.configure(text=message)
            if hasattr(self, 'status_drive_indicator'):
                if "OK" in message or "conectada" in message.lower():
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_green"])
                elif "Falha" in message or "Erro" in message:
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_red"])
                else:
                    self.status_drive_indicator.configure(text="●", text_color=COLORS["accent_amber"])
            # Também escrever no textbox da view Inventário
            if hasattr(self, 'drive_status_text'):
                self.drive_status_text.configure(state="normal")
                ts = datetime.now().strftime("%H:%M:%S")
                if "OK" in message or "conectada" in message.lower():
                    tag = "ok"
                elif "Falha" in message or "Erro" in message:
                    tag = "err"
                else:
                    tag = "warn"
                self.drive_status_text.insert("end", f"[{ts}] {message}\n", tag)
                self.drive_status_text.see("end")
                self.drive_status_text.configure(state="disabled")
        except Exception as e:
            print(f"[AVISO] Falha ao atualizar status Drive: {e}", flush=True)

    def _check_drive_status(self):
        self.log("Verificando status Google Drive...", "INFO")
        self.drive_status_text.configure(state="normal")
        self.drive_status_text.delete("1.0", "end")
        self.drive_status_text.configure(state="disabled")
        threading.Thread(target=self._check_drive_worker, daemon=True).start()

    def _check_drive_worker(self):
        try:
            success, error, email = mod_config.pre_check_google_drive_auth(callback=self._google_drive_status_background)
            if success:
                self._google_drive_status_ui(f"✓ Conectado: {email}")
            else:
                self._google_drive_status_ui(f"✗ Falha: {error}")
        except Exception as e:
            self._google_drive_status_ui(f"✗ Erro: {e}")

    # -------------------------------------------------------------------------
    # DEPLOY / SNAPSHOT WORKERS
    # -------------------------------------------------------------------------
    def start_deploy(self):
        self.btn_deploy.configure(state="disabled", text="PROVISIONANDO...")
        self.btn_snapshot.configure(state="disabled")
        self.btn_gen_snapshot.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_pct_label.configure(text="0%")
        self.current_stage_label.configure(text="Iniciando provisionamento...")
        self._switch_view("provisionamento")
        threading.Thread(target=self._deploy_worker, daemon=True).start()

    def _deploy_worker(self):
        try:
            self.log("=" * 60, "INFO")
            self.log(f"INICIANDO PROVISIONAMENTO v{__version__}", "INFO")
            self.log("=" * 60, "INFO")

            # Pre-checagem Drive
            if self.drive_precheck.get():
                self._update_status("Pre-checagem Google Drive...", 5)
                self.log("Executando pre-checagem de autenticação Google Drive...", "INFO")
                success, error, email = mod_config.pre_check_google_drive_auth(callback=self._google_drive_status_background)
                if not success:
                    self.drive_upload_disabled = True
                    self.snapshot_upload_error = error
                    self.log(f"Pre-checagem Drive falhou: {error}", "AVISO")
                    if not messagebox.askyesno("Pre-checagem Drive falhou", f"Não foi possível autenticar no Google Drive:\n{error}\n\nDeseja continuar o deploy SEM upload de snapshot?"):
                        self.log("Deploy cancelado pelo usuário.", "AVISO")
                        self._update_status("Cancelado", 0)
                        self.after(0, self._reset_buttons)
                        return
                    self.log("Usuário optou por continuar sem upload.", "AVISO")
                else:
                    self.log(f"Pre-checagem OK. Conta: {email}", "OK")

            # Validar Local/Usuário da sidebar
            local = self.local_combo.get().strip()
            usuario = self.usuario_entry.get().strip()
            if not local or not usuario:
                self.log("Local e Técnico são obrigatórios.", "ERRO")
                messagebox.showerror("Campos obrigatórios", "Preencha Unidade e Técnico na sidebar antes de iniciar.")
                self._update_status("Erro: campos obrigatórios", 0)
                self.after(0, self._reset_buttons)
                return

            self.local_snapshot = local
            self.usuario_snapshot = usuario
            mod_config.save_snapshot_info(local, usuario)

            # 1. Branding
            self._update_status("Aplicando branding corporativo...", 10)
            self.log("Aplicando branding...", "INFO")
            mod_config.apply_cpfani_branding(self.bar_var.get())

            # 2. Segurança/LGPD
            self._update_status("Aplicando políticas de segurança...", 20)
            self.log("Aplicando segurança/LGPD...", "INFO")
            mod_config.apply_security_lgpd(apply_lgpd=self.sec_lgpd.get(), disable_hello=self.sec_hello.get())

            # 3. Firewall
            if self.sec_firewall.get():
                self._update_status("Configurando firewall...", 25)
                mod_config.configurar_compartilhamento_rede()

            # 4. Bloatware nativo
            if self.sec_bloatware.get():
                self._update_status("Removendo bloatware nativo...", 30)
                bloatware_list = mod_config.SETTINGS.get("bloatware_remove", [])
                mod_config.remove_agressive_bloatware(bloatware_list)

            # 5. Win11Debloat
            if self.sec_win11debloat.get():
                self._update_status("Executando Win11Debloat...", 35)
                self.log("Executando Win11Debloat (preserva OneDrive, Quick Assist, Wallpaper)...", "INFO")
                mod_config.run_win11debloat()

            # 6. Softwares
            selected_apps = [app for app, var in self.app_vars.items() if var.get()]
            if selected_apps:
                self._update_status("Instalando aplicativos...", 45)
                self.log(f"Instalando {len(selected_apps)} aplicativos...", "INFO")
                for i, app in enumerate(selected_apps):
                    pct = 45 + int((i / len(selected_apps)) * 30)
                    self._update_status(f"Instalando {app}...", pct, f"{app} ({i+1}/{len(selected_apps)})")
                    mod_instalar._choco_install(app, timeout=mod_config.CHOCOLATEY_TIMEOUT, max_retries=mod_config.CHOCO_MAX_RETRIES)

            # 6b. Senha de Acesso Remoto (após instalar AnyDesk/RustDesk)
            if self.sec_remote_pwd.get():
                self._update_status("Configurando senha de acesso remoto...", 52)
                self.log("Configurando senha de acesso remoto (AnyDesk/RustDesk)...", "INFO")
                mod_config.configurar_senha_acesso_remoto()

            # 7. Office
            office_choice = self.office_var.get()
            if office_choice == "artcraft":
                self._update_status("Executando migração ArtCraft Office...", 75)
                self.log("Executando ArtCraft Office Migration (office-migration.bat)...", "INFO")
                self._run_artcraft_migration()
            elif office_choice != "nenhum":
                self._update_status(f"Instalando {office_choice}...", 75)
                mod_instalar.install_office_suite(office_choice)

            # 8. Drivers
            driver_choice = self.driver_var.get()
            if driver_choice == "fabricante":
                self._update_status("Instalando drivers do fabricante...", 82)
                mod_instalar.install_manufacturer_drivers(mod_config.SETTINGS)
            elif driver_choice == "wu":
                self._update_status("Forçando Windows Update para drivers...", 82)
                mod_instalar.force_windows_update_drivers()

            # 9. Tarefas Agendadas
            if self.task_manutencao.get():
                self._update_status("Agendando manutenção de rede...", 87)
                mod_config.schedule_manutencao_rede()
            if self.task_instalar.get():
                self._update_status("Agendando atualizador de software...", 88)
                mod_config.schedule_instalar_tudo()
            if self.task_reinicio.get():
                self._update_status("Agendando reinício diário...", 89)
                mod_config.schedule_daily_reboot()
            if self.task_watchdog.get():
                self._update_status("Instalando Self-Healing...", 91)
                mod_config.setup_self_healing()

            # 9b. Correção Credenciais WAM / Entra ID (opcional)
            if self.wam_fix_var.get():
                self._update_status("Corrigindo credenciais WAM / Entra ID...", 93)
                self.log("Executando correção de credenciais WAM / Entra ID...", "INFO")
                mod_config.corrigir_credenciais_wam_entra()

            # 10. Snapshot Final
            self._update_status("Gerando snapshot final...", 95)
            self.log("Gerando snapshot final do provisionamento...", "INFO")
            raw_result = self._call_snapshot_with_origem(mod_config.generate_full_snapshot, "Deploy Manual",
                                                          local=self.local_snapshot, usuario=self.usuario_snapshot)
            snapshot_path, upload_success, upload_error = self._interpret_snapshot_result(raw_result)

            self.snapshot_local_path = snapshot_path
            self.snapshot_upload_success = upload_success
            self.snapshot_upload_error = upload_error

            if snapshot_path:
                self.log(f"[OK] Snapshot gerado: {snapshot_path}", "OK")
                self.last_snap_label.configure(text=f"Último: {os.path.basename(snapshot_path)} - {'Enviado ao Drive' if upload_success else 'Apenas local'}")
                if upload_success:
                    self.log("[OK] Snapshot enviado ao Google Drive.", "OK")
                else:
                    self.log(f"[AVISO] Snapshot local apenas. Motivo: {upload_error}", "AVISO")
            else:
                self.log("[ERRO] Falha ao gerar snapshot.", "ERRO")

            # Scheduler de snapshot
            self._setup_snapshot_scheduler_safe()

            self._update_status("Provisionamento concluído!", 100)
            self.log("=" * 60, "OK")
            self.log("PROVISIONAMENTO CONCLUÍDO COM SUCESSO", "OK")
            self.log("=" * 60, "OK")
            self._alert_snapshot_upload_if_needed()
            messagebox.showinfo("Sucesso", f"Provisionamento concluído!\n\nSnapshot: {snapshot_path or 'Falha'}\nUpload Drive: {'OK' if upload_success else 'Falha (apenas local)'}")

        except Exception as e:
            self.log(f"[ERRO CRÍTICO] {e}", "ERRO")
            traceback.print_exc()
            messagebox.showerror("Erro Crítico", f"Falha no provisionamento:\n{e}")
        finally:
            self.after(0, self._reset_buttons)

    def _run_artcraft_migration(self):
        """Executa office-migration.bat na raiz do projeto."""
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "office-migration.bat")
        if not os.path.exists(script_path):
            self.log(f"[ERRO] office-migration.bat não encontrado em {script_path}", "ERRO")
            return False
        try:
            self.log(f"Executando: {script_path}", "INFO")
            # Rodar como admin já garantido pelo EXECUTAR.bat
            result = subprocess.run([script_path], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
            if result.returncode == 0:
                self.log("[OK] ArtCraft Office Migration concluído com sucesso.", "OK")
                return True
            else:
                self.log(f"[ERRO] ArtCraft falhou (ExitCode: {result.returncode})", "ERRO")
                if result.stdout:
                    self.log(f"STDOUT: {result.stdout[-2000:]}", "AVISO")
                if result.stderr:
                    self.log(f"STDERR: {result.stderr[-2000:]}", "ERRO")
                return False
        except subprocess.TimeoutExpired:
            self.log("[ERRO] Timeout na migração ArtCraft (1h)", "ERRO")
            return False
        except Exception as e:
            self.log(f"[ERRO] Exceção ao executar ArtCraft: {e}", "ERRO")
            return False

    def start_snapshot_only(self):
        self.btn_snapshot.configure(state="disabled", text="GERANDO...")
        self.btn_deploy.configure(state="disabled")
        self.btn_gen_snapshot.configure(state="disabled")
        self._switch_view("inventario")
        threading.Thread(target=self._snapshot_worker, daemon=True).start()

    def _snapshot_worker(self):
        try:
            self.log("=" * 60, "INFO")
            self.log("GERANDO SNAPSHOT COMPLETO", "INFO")
            self.log("=" * 60, "INFO")

            local = self.local_combo.get().strip()
            usuario = self.usuario_entry.get().strip()
            if not local or not usuario:
                self.log("Local e Técnico obrigatórios.", "ERRO")
                messagebox.showerror("Campos obrigatórios", "Preencha Unidade e Técnico na sidebar.")
                return

            self.local_snapshot = local
            self.usuario_snapshot = usuario
            mod_config.save_snapshot_info(local, usuario)

            raw_result = self._call_snapshot_with_origem(mod_config.generate_full_snapshot, "Deploy Manual",
                                                          local=local, usuario=usuario, allow_interactive_drive=True)
            snapshot_path, upload_success, upload_error = self._interpret_snapshot_result(raw_result)

            self.snapshot_local_path = snapshot_path
            self.snapshot_upload_success = upload_success
            self.snapshot_upload_error = upload_error

            if snapshot_path:
                self.log(f"[OK] Snapshot: {snapshot_path}", "OK")
                self.last_snap_label.configure(text=f"Último: {os.path.basename(snapshot_path)} - {'Enviado ao Drive' if upload_success else 'Apenas local'}")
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
            self.after(0, lambda: self.btn_snapshot.configure(state="normal", text="Gerar Snapshot"))
            self.after(0, lambda: self.btn_deploy.configure(state="normal"))
            self.after(0, lambda: self.btn_gen_snapshot.configure(state="normal"))

    def check_snapshot_task(self):
        self.log("Verificando tarefa agendada de snapshot...", "INFO")
        exists, msg = mod_config.check_snapshot_scheduler()
        if exists:
            messagebox.showinfo("Task Encontrada", msg)
        else:
            messagebox.showwarning("Task Não Encontrada", msg)

    # -------------------------------------------------------------------------
    # UTILITÁRIOS COMUNS
    # -------------------------------------------------------------------------
    def _update_status(self, text, progress=None, stage=None):
        try:
            if stage:
                self.current_stage_label.configure(text=stage)
            if text:
                self.current_stage_label.configure(text=text)
            if progress is not None:
                pv = max(0, min(100, progress)) / 100
                self.progress_bar.set(pv)
                self.progress_pct_label.configure(text=f"{int(progress)}%")
            self.update_idletasks()
        except Exception as e:
            self.log(f"Erro ao atualizar status: {e}", "ERRO")

    def _reset_buttons(self):
        self.btn_deploy.configure(state="normal", text="Iniciar Provisionamento")
        self.btn_snapshot.configure(state="normal", text="Gerar Snapshot")
        self.btn_gen_snapshot.configure(state="normal")
        self.btn_check_drive.configure(state="normal")
        self.btn_check_task.configure(state="normal")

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
                    error = self.snapshot_upload_error or "Upload para o Drive desabilitado após pre-checagem."
            if path is None:
                success = False
                if not error:
                    error = "Falha ao gerar snapshot local."
        except Exception as e:
            success = False
            error = f"Erro ao interpretar resultado do snapshot: {e}"
        return path, bool(success), error

    def _call_snapshot_function(self, func, *args, **kwargs):
        if hasattr(mod_config, "authenticate_google_drive"):
            original_auth = mod_config.authenticate_google_drive
            if self.drive_upload_disabled:
                reason = self.snapshot_upload_error or "Upload desabilitado após pre-checagem."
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
            self.log("setup_snapshot_scheduler() não disponível.", "AVISO")
            return False
        try:
            ok = mod_config.setup_snapshot_scheduler()
            if ok:
                self.log("[OK] Task CPFANI_SnapshotDiario criada/atualizada.", "OK")
            else:
                self.log("Falha ao criar task CPFANI_SnapshotDiario.", "AVISO")
            return bool(ok)
        except Exception as e:
            self.log(f"Erro ao configurar task: {e}", "ERRO")
            return False

    def _alert_snapshot_upload_if_needed(self):
        try:
            if getattr(self, "snapshot_upload_success", True) is False:
                path = getattr(self, "snapshot_local_path", None) or "Caminho não informado"
                reason = getattr(self, "snapshot_upload_error", None) or "Erro desconhecido"
                messagebox.showwarning(
                    "Snapshot salvo apenas localmente",
                    f"O snapshot foi gerado mas NÃO foi enviado ao Google Drive.\n\n"
                    f"Motivo: {reason}\n\n"
                    f"Arquivo local: {path}\n\n"
                    f"Verifique:\n"
                    f"- Credenciais OAuth2 (credentials/oauth2_credentials.json)\n"
                    f"- Token válido (C:\\Scripts\\credentials\\token.pickle)\n"
                    f"- Permissão da conta na pasta do Drive\n"
                    f"- Firewall/proxy não bloqueando Google APIs"
                )
        except Exception as e:
            self.log(f"Erro ao exibir alerta: {e}", "ERRO")

    # -------------------------------------------------------------------------
    # LOG / CONSOLE
    # -------------------------------------------------------------------------
    def log(self, msg, level="INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{ts}] [{level}] {msg}"
        print(log_msg, flush=True)
        self._log_queue.put((ts, level, msg))
        # Também escrever no console expandido
        try:
            if hasattr(self, 'console_area'):
                self.console_area.configure(state="normal")
                if level == "ERRO":
                    tag = "err"
                elif level == "OK":
                    tag = "ok"
                elif level == "AVISO":
                    tag = "warn"
                else:
                    tag = "info"
                self.console_area.insert("end", f"[{ts}] {msg}\n", tag)
                self.console_area.see("end")
                self.console_area.configure(state="disabled")
        except Exception:
            pass

    def _copy_console_log(self):
        try:
            content = self.console_area.get("1.0", "end-1c")
            self.clipboard_clear()
            self.clipboard_append(content)
            self.log("Log copiado para área de transferência.", "OK")
        except Exception as e:
            self.log(f"Erro ao copiar: {e}", "ERRO")

    def _clear_console_log(self):
        try:
            self.console_area.configure(state="normal")
            self.console_area.delete("1.0", "end")
            self.console_area.configure(state="disabled")
            self.log("Console limpo.", "INFO")
        except Exception as e:
            self.log(f"Erro ao limpar: {e}", "ERRO")

    def _quick_remote_password(self):
        """Ação rápida: Definir senha de acesso remoto (AnyDesk/RustDesk) sob demanda."""
        self.log("Ação rápida: Configurando senha de acesso remoto...", "INFO")
        self.btn_deploy.configure(state="disabled")
        self.btn_snapshot.configure(state="disabled")
        threading.Thread(target=self._quick_remote_password_worker, daemon=True).start()

    def _quick_remote_password_worker(self):
        try:
            ok = mod_config.configurar_senha_acesso_remoto()
            if ok:
                self.log("[OK] Senha de acesso remoto aplicada com sucesso.", "OK")
                messagebox.showinfo("Sucesso", "Senha de acesso remoto configurada!\n\nAnyDesk e RustDesk atualizados (se instalados).\nTeamViewer: configure via instalador ou Management Console.")
            else:
                self.log("[AVISO] Algumas configurações falharam. Verifique o log.", "AVISO")
                messagebox.showwarning("Atenção", "Algumas configurações falharam.\nVerifique o log para detalhes.")
        except Exception as e:
            self.log(f"[ERRO] Falha ao configurar senha remota: {e}", "ERRO")
            messagebox.showerror("Erro", f"Falha ao configurar senha remota:\n{e}")
        finally:
            self.after(0, lambda: self.btn_deploy.configure(state="normal"))
            self.after(0, lambda: self.btn_snapshot.configure(state="normal"))

    def _quick_wam_fix(self):
        """Ação rápida: Corrigir credenciais WAM / Entra ID sob demanda."""
        self.log("Ação rápida: Corrigindo credenciais WAM / Entra ID...", "INFO")
        self.btn_wam_fix.configure(state="disabled")
        threading.Thread(target=self._quick_wam_fix_worker, daemon=True).start()

    def _quick_wam_fix_worker(self):
        try:
            ok = mod_config.corrigir_credenciais_wam_entra()
            if ok:
                self.log("[OK] Correção WAM / Entra ID concluída.", "OK")
                messagebox.showinfo("Sucesso", "Credenciais WAM / Entra ID corrigidas!\n\nRECOMENDADO: Reiniciar o computador para concluir.")
            else:
                self.log("[AVISO] Correção concluída com avisos. Verifique o log.", "AVISO")
                messagebox.showwarning("Atenção", "Correção concluída com avisos.\nVerifique o log para detalhes.\n\nRECOMENDADO: Reiniciar o computador.")
        except Exception as e:
            self.log(f"[ERRO] Falha ao corrigir WAM/Entra ID: {e}", "ERRO")
            messagebox.showerror("Erro", f"Falha ao corrigir credenciais:\n{e}")
        finally:
            self.after(0, lambda: self.btn_wam_fix.configure(state="normal"))

if __name__ == "__main__":
    app = CPFani_GUI()
    app.mainloop()