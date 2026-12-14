# 🚀 Setup Automatizado de Endpoints (CP Fani / Universal) — **v6.4.0**

![OS](https://img.shields.io/badge/OS-Windows_10_%7C_11-blue?style=flat&logo=windows)
![Python](https://img.shields.io/badge/Python-3.12+-yellow?style=flat&logo=python)
![PowerShell](https://img.shields.io/badge/PowerShell-Automated-5391FE?style=flat&logo=powershell)
![Status](https://img.shields.io/badge/Status-Produ%C3%A7%C3%A3o-success)
![Tests](https://img.shields.io/badge/Tests-pytest-green?style=flat)

Ferramenta de provisionamento **zero-touch** e otimização extrema para transformar instalações limpas do Windows em estações corporativas blindadas (PDVs/Balcões) ou otimizar computadores pessoais em minutos.

O projeto automatiza instalação de softwares, aplica políticas de segurança, remove bloatware, configura tarefas de resiliência e gera inventário de hardware com envio opcional ao Google Drive.

---

## 🆕 **Novidades da v6.4.0**

| Área | Mudança |
|------|---------|
| **🗑️ Debloat** | **Removido `mod_kudu.py`** (legado). Integrado **Win11Debloat** (`Raphire/Win11Debloat`) como engine oficial de limpeza, com flags para **preservar OneDrive, Quick Assist e Wallpaper/Lockscreen**. |
| **⚙️ Config** | **Centralização total** no `settings.json`: paths, timeouts, URLs, hashes, parâmetros do Win11Debloat, agendamentos, seriais inválidos. Fallbacks seguros no código. |
| **📁 Estrutura** | Scripts PowerShell extraídos para `scripts/` → copiados para `C:\Scripts\scripts\` com **hash sidecar SHA256** validado antes de agendar. |
| **🔄 DRY** | Autenticação Google Drive, verificação SHA256, parsers de hardware (`_parse_monitors`, `_parse_printers`, `_normalize_snapshot_text`) **unificados em `mod_config.py`**. `gui.py` e `run_snapshot_only.py` importam diretamente. |
| **🧪 Testes** | Suite **pytest** em `tests/test_snapshot_parser.py` com fixtures de snapshots reais (monitores com/sem serial, duplicados, POS/ESC-POS, legacy). Garante compatibilidade com `Dashboard-TI`. |
| **🔢 Versionamento** | Arquivo único `version.py` (`__version__ = "6.4.0"`) consumido por todos os módulos (`.bat` lê dinamicamente). |
| **🔐 Segurança** | `.gitignore` atualizado: bloqueia `credentials/*.json`, `credentials/*.pickle`, `token.pickle`, `oauth2_credentials.json`. Adicionado `credentials/oauth2_credentials.example.json` como template. |
| **📦 Modernização** | `pyproject.toml` com dependências, pytest, ruff, pyright. |

---

## ✨ Recursos Principais

### 🛡️ Segurança e Privacidade
- Conformidade LGPD: desativa telemetria e reduz coleta de dados em segundo plano.
- Blindagem de logon: bloqueia Windows Hello/Biometria quando habilitado.
- Firewall inteligente: restringe SMB/RPC conforme política selecionada.
- Tela de bloqueio corporativa: aplica wallpaper/lockscreen via GPO + PersonalizationCSP.
- **Remoção de bloatware em duas camadas**: nativa (lista `settings.json`) + **Win11Debloat** (engine comunitária, flags de preservação).

### ⚡ Otimização e Instalação
- Instalação silenciosa via Chocolatey, com fallback para WinGet quando necessário.
- Gestão de drivers: fabricante (Dell/HP/Lenovo/ASUS/Acer) ou Windows Update.
- Smart install do Flameshot: compara versão do Chocolatey com a release mais recente do GitHub e valida hash SHA256 antes de instalar.

### 🤖 Automação e Resiliência
- **Self-Healing/Watchdog** (`CPFANI_Watchdog`): mantém wallpaper corporativo e serviços de suporte (AnyDesk) ativos a cada 10s.
- Tarefas agendadas opcionais: manutenção de rede (08:00), atualizador de software (logon), reinício diário (21:00).
- **Snapshot diário automático** (`CPFANI_SnapshotDiario`): execução às 11:00 como `SYSTEM`, independente do deploy completo.

---

## 📸 Snapshot de Hardware

O snapshot gera um arquivo com identificador único baseado preferencialmente no MAC ativo, com fallback para `ProcessorId`.

**Nome do arquivo:**
```
CPFANI_Hardware_Snapshot_{ID}.txt
```

**Local padrão:** `C:\Scripts\`

**Conteúdo coletado:**
- Local, usuário e origem da geração (`Deploy Manual` / `Agendamento Automatico`).
- Nome do computador, modelo do sistema, processador, memória RAM, versão do Windows, serial da BIOS.
- ID único por MAC/ProcessorId.
- AnyDesk ID, TeamViewer ID, **RustDesk ID**.
- **Monitores** com `ID_Unico` (regra: serial válido → serial; inválido → `SEM-SN-<PC_ID>-M<n>`; duplicado → `-D2`, `-D3`).
- **Rótulo duplo** para compatibilidade total: `Numero_de_Serie` (legacy) + `Nº de Série` (Dashboard-TI).
- Impressoras instaladas (Win32_Printer) + **dispositivos POS/térmicos brutos** via PnP (ESC/POS, Elgin, Bematech, Epson, Zebra, Diebold, Sweda).
- Adaptadores de rede.

---

## 🖥️ Identificação Única de Monitores (v6.2.0+)

### Problema Resolvido
O **Dashboard-TI** (`sunstrix/Dashboard-TI`) exibia **menos monitores que PCs** porque:
1. Monitores sem serial válido (WMI retorna vazio) eram **descartados** pelo filtro do Dashboard (`N/A`, `0`, `-`, `null`, `s/n`).
2. Seriais duplicados eram **colapsados** pela deduplicação global por `Serial_Monitor`.

### Regra do `ID_Unico` (`mod_config._gerar_ids_unicos_monitores`)
| Situação | `ID_Unico` |
|----------|------------|
| Serial válido e único na máquina | Serial real (ex: `105NTMX2A775`) |
| Serial inválido/vazio (em `SERIAIS_INVALIDOS_MONITOR`) | `SEM-SN-<PC_ID>-M<n>` |
| Serial duplicado na mesma máquina | Serial + sufixo `-D2`, `-D3`... |

### Formato da Seção de Monitores
```text
============================================================
 PERIFÉRICOS — MONITORES
============================================================
 Monitor 1:
   Modelo          : LG 24MK430
   Numero_de_Serie : 105NTMX2A775
   Nº de Série     : 105NTMX2A775
   ID_Unico        : 105NTMX2A775

 Monitor 2:
   Modelo          : Monitor Genérico
   Numero_de_Serie : N/A
   Nº de Série     : SEM-SN-A1B2C3D4E5F6-M2
   ID_Unico        : SEM-SN-A1B2C3D4E5F6-M2
============================================================
```

### Compatibilidade
| Consumidor | Campo Lido | Comportamento |
|------------|------------|---------------|
| **Dashboard-TI** (`parser.py`) | `Nº de Série` (regex `N[º°.]?\s*de\s*S[ée]rie`) | Recebe valor **único e válido** — nada descartado nem colapsado |
| **GUI / Planilha xlsx** (legado) | `Numero_de_Serie` | Continua lendo serial bruto do WMI |
| **Snapshots antigos** | `Numero_de_Serie` | Parsing com fallback — não quebra |

> **Nota:** A contagem de monitores no Dashboard só reflete a frota completa **após cada PC regenerar o snapshot** ao menos uma vez com v6.2.0+ (via deploy, botão "GERAR APENAS SNAPSHOT" ou tarefa diária `CPFANI_SnapshotDiario`).

---

## 🗓️ Snapshot Agendado Diário

**Tarefa:** `CPFANI_SnapshotDiario`
- **Horário:** 11:00
- **Usuário:** SYSTEM
- **Privilégio:** highest
- **Tipo:** daily

**Executa indiretamente:**
```
run_snapshot_only.py --scheduled
```

**Comportamento importante:**
- Em modo agendado, **não abre navegador**.
- Se token do Google Drive válido → tenta renovar/enviar silenciosamente.
- Se token ausente/expirado/corrompido → snapshot salvo localmente, upload ignorado, task não trava.

**Logs:**
```
C:\Scripts\Logs\cpfani_snapshot_diario.log
```

---

## 🖨️ Coleta Completa de Impressoras

### Impressoras Instaladas
Via `Get-CimInstance Win32_Printer`: nome, driver, porta, padrão, status, compartilhamento, tipo de conexão (`REDE`, `USB`, `SERIAL`, `PARALELA`, `LOCAL`).

### Dispositivos POS Brutos
Via `Get-PnpDevice -Class Ports` e `Get-PnpDevice -Class USB`, filtrando palavras-chave: `Printer`, `POS`, `Thermal`, `ESC`, `Elgin`, `Bematech`, `Epson`, `Zebra`, `Diebold`, `Sweda`. Detecta térmicas usadas diretamente pelo PDV via ESC/POS, **mesmo sem driver Windows**.

---

## ☁️ Google Drive OAuth2 Robusto

**Credenciais:** `credentials/oauth2_credentials.json` (compartilhado entre máquinas)
**Token por máquina:** `C:\Scripts\credentials\token.pickle` (**não commitado**)

**Validações:**
- Verifica se `token.pickle` é instância válida de `Credentials`.
- Remove automaticamente token corrompido.
- Renova token expirado com try/except amplo.
- Timeout no login interativo (120s).
- Logs claros quando reautenticação necessária.
- Modo não interativo para execução agendada como SYSTEM.
- Aviso visual na GUI quando snapshot fica só local.
- **Pré-checagem opcional** na GUI antes do deploy.

---

## 🏗️ Arquitetura do Projeto (v6.4.0)

| Arquivo | Descrição |
|---------|-----------|
| `EXECUTAR.bat` | Launcher principal. Valida admin, prepara ambiente, instala Python/Choco/PIP, inicia GUI. |
| `gui.py` | Interface CustomTkinter. Orquestra deploy, snapshot, tasks. **Importa tudo de `mod_config`**. |
| `mod_config.py` | **Núcleo único**: políticas, branding, firewall, Win11Debloat, snapshot, scheduler, Google Drive OAuth2, parsers de hardware, IDs únicos de monitores. |
| `mod_instalar.py` | Motor de instalação (Chocolatey/WinGet/direto). Usa `mod_config.SETTINGS` e timeouts centralizados. |
| `run_snapshot_only.py` | Script independente para snapshot (manual/agendado). Importa de `mod_config`. |
| `settings.json` | **Configuração centralizada**: paths, timeouts, URLs, hashes, Win11Debloat, apps, bloatware, drivers, office, firewall, security, tasks, seriais inválidos. |
| `version.py` | `__version__ = "6.4.0"` — fonte única de verdade. |
| `scripts/` | Scripts PowerShell extraídos (copiados para `C:\Scripts\scripts\`): `cpfani_watchdog.ps1`, `cpfani_snapshot_diario.ps1`, `cpfani_manutencao_rede.ps1`, `cpfani_instalar_tudo.ps1`. |
| `manutencao_rede.bat` | Script auxiliar DHCP/DNS (gerado pelo Python). |
| `instalar_tudo.ps1` | Atualizador de software (logon). |
| `update_checker.ps1` | Verificador de atualizações do projeto (opcional/legado). |
| `patch_drive.py` | Script legado de patch — **manter apenas se usado em fluxos externos**. |
| `credentials/oauth2_credentials.json` | Credenciais OAuth2 Desktop Google. |
| `credentials/oauth2_credentials.example.json` | Template para documentação (não sensível). |
| `resources/logo_cpfani.png` | Logo opcional na GUI. |
| `resources/wallpaper_cpfani.jpg` | Wallpaper corporativo. |
| `.gitignore` | Bloqueia tokens, logs, caches, `__pycache__`, `.pytest_cache`. |
| `tests/test_snapshot_parser.py` | Suite pytest: parsers, normalização, IDs únicos, compatibilidade Dashboard. |

### Projeto Consumidor
| Repositório | Descrição |
|-------------|-----------|
| `sunstrix/Dashboard-TI` | Dashboard Streamlit que lê snapshots do Drive e exibe KPIs. Consome `Nº de Série` dos monitores para deduplicação. |

---

## ⚙️ Pré-requisitos
- Windows 10 ou Windows 11 (x64).
- Execução como **Administrador**.
- Internet para dependências, pacotes, NTP, renovação token Drive.
- Para upload automático: projeto no Google Cloud, Drive API habilitada, OAuth Client ID Desktop, arquivo `credentials/oauth2_credentials.json`.

O `EXECUTAR.bat` prepara Python e dependências automaticamente.

---

## 🚀 Como Usar

### 1. Deploy Completo
1. Coloque o projeto em disco local, ex: `C:\Scripts\Setup_CPFANI`.
2. Clique com botão direito em `EXECUTAR.bat` → **Executar como Administrador**.
3. Aguarde preparação do ambiente.
4. Na GUI, selecione opções (branding, segurança/LGPD, firewall, bloatware nativo, **Win11Debloat**, softwares, office, drivers, tarefas agendadas, self-healing, pré-checagem Drive).
5. Clique **EXECUTAR DEPLOY**.
6. Informe Local e Usuário no modal.
7. Aguarde conclusão.

### 2. Gerar Apenas Snapshot (GUI)
Clique **GERAR APENAS SNAPSHOT** → coleta Local/Usuário → gera snapshot → tenta enviar ao Drive → cria/atualiza task `CPFANI_SnapshotDiario` → atualiza planilhas se houver snapshots no Drive.

### 3. Gerar Snapshot Manual (CLI)
```powershell
python run_snapshot_only.py
python run_snapshot_only.py --local "14120 - ARPEL SBC" --usuario "Alex"
python run_snapshot_only.py --scheduled        # modo agendado, sem navegador
python run_snapshot_only.py --no-scheduler     # não cria/atualiza task
python run_snapshot_only.py --interactive      # permite login interativo Drive
```

**Variáveis de ambiente:**
```powershell
$env:CPFANI_SNAPSHOT_LOCAL = "14120 - ARPEL SBC"
$env:CPFANI_SNAPSHOT_USUARIO = "Alex"
python run_snapshot_only.py
```

### 4. Verificar Tarefa de Snapshot
GUI: botão **VERIFICAR TASK AGENDADA DE SNAPSHOT**. Ou manual:
```powershell
schtasks /query /tn "CPFANI_SnapshotDiario" /fo LIST /v
```

---

## 📅 Tarefas Agendadas (v6.4.0)

| Tarefa | Horário/Gatilho | Criada Quando |
|--------|-----------------|---------------|
| `CPFANI_Watchdog` | Logon | Deploy com Self-Healing |
| `CPFANI_ReinicioDiario` | Diário 21:00 | Deploy com reinício |
| `CPFANI_ManutencaoRede` | Diário 08:00 | Deploy com manutenção rede |
| `CPFANI_InstalarTudo` | Logon | Deploy com atualizador |
| `CPFANI_SnapshotDiario` | Diário 11:00 | Deploy, snapshot manual, `run_snapshot_only.py` |

Todas rodam como `SYSTEM` com privilégio `highest`. Scripts PowerShell em `C:\Scripts\scripts\` com hash SHA256 validado.

---

## 🔎 Diagnóstico e Logs

### Logs Principais
```
C:\Scripts\Logs\
```
- `cpfani_snapshot_diario.log` — snapshot agendado
- `cpfani_watchdog.log` — self-healing
- `DEPLOY_YYYYMMDD_HHMMSS.log` — deploy completo
- `instalar_tudo.log` / `_erros.log` / `_debug.log` — atualizador
- `manutencao_rede.log` — manutenção de rede
- `cleanup_nativo.log` — limpeza (se usado)

### Snapshot Local
```
C:\Scripts\CPFANI_Hardware_Snapshot_*.txt
```

### Token Drive
```
C:\Scripts\credentials\token.pickle
```

### Monitores no Dashboard
Se o Dashboard-TI ainda exibir menos monitores que PCs:
1. Confirme que o snapshot foi regenerado com v6.2.0+ (verifique se a seção de monitores contém `Nº de Série` e `ID_Unico`).
2. Verifique no log do snapshot as linhas `Monitor N: serial valido/invalido/duplicado` geradas por `_gerar_ids_unicos_monitores()`.
3. Aguarde o Dashboard reprocessar os arquivos do Drive.

### Snapshot Não Enviado ao Drive
A GUI exibe aviso claro:
```
Snapshot gerado localmente mas NÃO enviado ao Drive.
Motivo: [erro].
Arquivo salvo em: [caminho].
```
Causas comuns: `oauth2_credentials.json` ausente; token expirado em execução sem sessão interativa; token corrompido; conta sem permissão na pasta; bibliotecas Google ausentes; firewall/proxy bloqueando Google APIs.

---

## 🧪 Testes Automatizados (pytest)

```bash
# Instalar dependências de desenvolvimento
python -m pip install -e .[dev]

# Rodar todos os testes
pytest

# Rodar com cobertura
pytest --cov=mod_config --cov-report=term-missing

# Rodar apenas testes de snapshot
pytest tests/test_snapshot_parser.py -v
```

**Cobertura dos testes (`tests/test_snapshot_parser.py`):**
- Normalização de texto (acentos, caracteres especiais, bytes).
- Parsing de monitores V6.3.0+ (ID_Unico, rótulo duplo, serial inválido → SEM-SN, duplicado → -D2).
- Parsing legacy (sem ID_Unico, fallback para Numero_de_Serie).
- Parsing de impressoras (tipo REDE/USB/SERIAL/PARALELA/LOCAL, SNMP).
- Geração de IDs únicos (válidos, inválidos case-insensitive, duplicados).
- **Round-trip compatibilidade Dashboard-TI**: seriais únicos, sem valores inválidos conhecidos.
- Verificação de placeholders EDID/fabricante em `SERIAIS_INVALIDOS_MONITOR`.
- Validação SHA256.

---

## 📦 Dependências

O instalador gerencia automaticamente, mas manualmente:
```powershell
python -m pip install customtkinter psutil pillow
python -m pip install google-api-python-client google-auth-oauthlib google-auth-httplib2 openpyxl
# Dev
python -m pip install pytest pytest-cov ruff pyright
```

---

## 🌍 Modo Corporativo vs. Universal

| Modo | Indicado Para | Configuração |
|------|---------------|--------------|
| **Corporativo** | PDV/Loja | Firewall restrito, branding, self-healing, snapshot diário, upload Drive, **Win11Debloat** |
| **Universal** | Pessoal/Clientes externos | Desmarque Self-Healing e firewall restrito, mantenha otimização e softwares. Snapshot opcional. |

---

## 🔐 Boas Práticas de Repositório

**Não commitar:**
```
credentials/token.pickle
credentials/*.json
credentials/*.pickle
*.log
Logs/
__pycache__/
*.bak_drive
*.bak_locais
.pytest_cache/
C:\Scripts\*
```

O arquivo `credentials/oauth2_credentials.json` pode ser distribuído conforme política interna, mas o **token autenticado deve permanecer apenas na máquina**.

Se um `token.pickle` já foi commitado anteriormente:
1. Remover do repositório.
2. Revisar histórico se repositório for público.
3. Considerar revogar/renovar o OAuth Client.
4. Garantir que `.gitignore` ignore `credentials/token.pickle` e `credentials/*.json`.

---

## 📄 Licença
MIT — Uso livre para fins corporativos e pessoais. Consulte `LICENSE` se existir.

---

## 🤝 Contribuição
1. Fork → branch → commits atômicos → PR.
2. Rode `pytest` e `ruff check .` antes de submeter.
3. Mantenha compatibilidade com formato de snapshot do Dashboard-TI.
4. Atualize `version.py` e `CHANGELOG.md` (se existir).

---

**Desenvolvido com ❤️ para a equipe CP Fani.**