# 🚀 Setup Automatizado de Endpoints (CP Fani / Universal) — **v6.6.0**

![OS](https://img.shields.io/badge/OS-Windows_10_%7C_11-blue?style=flat&logo=windows)
![Python](https://img.shields.io/badge/Python-3.12+-yellow?style=flat&logo=python)
![PowerShell](https://img.shields.io/badge/PowerShell-Automated-5391FE?style=flat&logo=powershell)
![Status](https://img.shields.io/badge/Status-Produ%C3%A7%C3%A3o-success)
![Tests](https://img.shields.io/badge/Tests-pytest-green?style=flat)
![Version](https://img.shields.io/badge/Version-6.6.0-blueviolet?style=flat)

Ferramenta de provisionamento **zero-touch** e otimização extrema para transformar instalações limpas do Windows em estações corporativas blindadas (PDVs/Balcões) ou otimizar computadores pessoais em minutos.

O projeto automatiza instalação de softwares, aplica políticas de segurança, remove bloatware, configura tarefas de resiliência e gera inventário de hardware com envio opcional ao Google Drive.

---

## 🆕 **Novidades da v6.6.0**

| Área | Mudança |
|------|---------|
| **🔐 Acesso Remoto** | **Configuração unificada de senha** para AnyDesk, RustDesk e TeamViewer via `settings.json` (`remote_access.default_password`). Checkbox "Aplicar Senha de Acesso Remoto" no provisionamento (marcado por padrão) + botão ação rápida **"Definir Senha Remota (AnyDesk/RustDesk)"** na GUI. AnyDesk via `--set-password` (stdin), RustDesk via `--password`, TeamViewer: aviso informativo (sem CLI oficial pós-instalação). |
| **🔧 Correção WAM / Entra ID** | Nova função `corrigir_credenciais_wam_entra()` com 4 etapas completas: (1) `taskkill` processos AAD Broker/TokenBroker, (2) limpeza cache `%LOCALAPPDATA%\Packages\Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy` (+ perfis elevados), (3) `cmdkey /delete` para `MicrosoftOffice16_Data:ADAL` e `WindowsLive:target=virtualapp/didlogical` (suporta PT-BR e EN-US), (4) `dsregcmd /refreshprt` + `/forcerecovery`. Checkbox opcional no deploy + botão **"Corrigir Credenciais WAM / Entra ID"** na aba Inventário/Manutenção. Recomenda reinício ao final. |
| **🧪 Testes** | Novo arquivo `tests/test_remote_access_wam.py` com cobertura unitária para ambas funcionalidades (detecção de caminhos, montagem comandos, parsing `cmdkey` PT-BR/EN-US, fluxo 4 etapas). |

## 🆕 **Novidades da v6.5.0**

| Área | Mudança |
|------|---------|
| **🎨 UI/UX** | **Rebranding visual completo**: Interface Enterprise Dark (`#0F1115`), Sidebar fixa 260px com navegação por abas (Provisionamento, Inventário & Drive, Console), identificação da estação integrada na sidebar (ComboBox 20 unidades + Técnico), Mini-Console tempo real, Barra de ação fixa. |
| **🏢 ArtCraft Office** | Nova opção **"ArtCraft Office"** no seletor de suíte Office. Executa `office-migration.bat` (4 etapas: Backup → Uninstall → Cleanup → Install Office 2021 LTSC via ODT) como ferramenta autônoma na raiz do projeto. |
| **🔧 Office Migration Script** | Adicionado `office-migration.bat` na raiz: migração completa Office legado → 2021 LTSC (Backup chaves/registro, Scrubber + WMI + C2R uninstall, Limpeza registro/pastas/tasks/serviços, ODT download/install/activate). |
| **⚡ Performance UI** | Log queue com flush batch (100ms), Mini-Console não bloqueia main thread, otimizado `_log_safe` para downloads/instalações pesadas. |
| **🏷️ Versionamento** | `version.py` atualizado para `__version__ = "6.5.0"` (consumido por GUI, CLI, BAT, docs). |

*Mantidas todas as melhorias da v6.4.0: Win11Debloat, config centralizada, scripts extraídos, DRY, testes pytest, segurança, modernização.*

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

### 🔐 Senha de Acesso Remoto Unificada (v6.6.0+)
- **Configuração centralizada** em `settings.json` → `remote_access`:
  ```json
  "remote_access": {
    "default_password": "@CpFanisuport3",
    "apply_on_deploy": true,
    "enable_anydesk": true,
    "enable_rustdesk": true,
    "enable_teamviewer_notice": true
  }
  ```
- **No Deploy**: Checkbox **"Aplicar Senha de Acesso Remoto (AnyDesk/RustDesk)"** (marcado por padrão) executa automaticamente após instalação dos softwares.
- **Ação Rápida**: Botão **"Definir Senha Remota (AnyDesk/RustDesk)"** na aba Provisionamento para aplicar sob demanda.
- **AnyDesk**: Detecta em `C:\Program Files (x86)\AnyDesk\AnyDesk.exe`, `C:\Program Files\AnyDesk\AnyDesk.exe` ou via PATH/Registro. Define senha silenciosamente: `echo '<senha>' | AnyDesk.exe --set-password`.
- **RustDesk**: Detecta em `C:\Program Files\RustDesk\rustdesk.exe`, `%LOCALAPPDATA%\RustDesk\rustdesk.exe` e perfis de usuários. Executa: `rustdesk.exe --password <senha>`.
- **TeamViewer**: Apenas aviso informativo (não possui CLI oficial pós-instalação). Senha deve ser configurada no instalador (`/password=SENHA`) ou via Management Console/Policy.
- **Segurança**: Senha mascarada como `***` nos logs. Fallback seguro para `@CpFanisuport3` se não configurada.

### 🔧 Correção de Credenciais WAM / Entra ID (v6.6.0+)
- **Função**: `corrigir_credenciais_wam_entra()` — resolve falhas de autenticação no Office/OneDrive/Teams causadas por cache corrompido do WAM (Web Account Manager).
- **4 Etapas Completas**:
  1. **Encerrar processos**: `taskkill /f /im Microsoft.AAD.BrokerPlugin.exe` + `TokenBroker.exe` (ignora erro se não rodando).
  2. **Limpar cache AAD Broker**: Remove conteúdo de `%LOCALAPPDATA%\Packages\Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy\AC\TokenBroker\Accounts\*.*` e `LocalState\*.*`. **Melhoria**: também varre perfis ativos em `C:\Users\*` se executando elevado.
  3. **Remover credenciais `cmdkey`**: `cmdkey /list` → filtra `MicrosoftOffice16_Data:ADAL` e `WindowsLive:target=virtualapp/didlogical` (suporta saídas **PT-BR** "Alvo:" e **EN-US** "Target:") → `cmdkey /delete:<target>` para cada.
  4. **Forçar registro do dispositivo**: `dsregcmd /refreshprt` + `dsregcmd /forcerecovery` (registra exit codes no log).
- **Integração GUI**:
  - Checkbox opcional **"Limpar Cache Credenciais WAM / Entra ID"** (desmarcado por padrão) na seção de tarefas do deploy.
  - Botão dedicado **"Corrigir Credenciais WAM / Entra ID"** na aba **Inventário & Drive** → card "Manutenção: Credenciais WAM / Entra ID".
- **Recomendação**: Reiniciar o computador após execução para concluir a aplicação.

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

## 🏗️ Arquitetura do Projeto (v6.5.0)

| Arquivo | Descrição |
|---------|-----------|
| `EXECUTAR.bat` | Launcher principal. Valida admin, prepara ambiente, instala Python/Choco/PIP, inicia GUI. |
| `gui.py` | **Interface Enterprise Dark v6.5.0**: Sidebar 260px fixa com navegação (Provisionamento, Inventário & Drive, Console), identificação da estação integrada (ComboBox 20 unidades + Técnico), Mini-Console tempo real, Barra de ação fixa. Orquestra deploy, snapshot, tasks. **Importa tudo de `mod_config`**. |
| `mod_config.py` | **Núcleo único**: políticas, branding, firewall, Win11Debloat, snapshot, scheduler, Google Drive OAuth2, parsers de hardware, IDs únicos de monitores, **ArtCraft Office migration hook**. |
| `mod_instalar.py` | Motor de instalação (Chocolatey/WinGet/direto). Usa `mod_config.SETTINGS` e timeouts centralizados. |
| `run_snapshot_only.py` | Script independente para snapshot (manual/agendado). Importa de `mod_config`. |
| `settings.json` | **Configuração centralizada**: paths, timeouts, URLs, hashes, Win11Debloat, apps, bloatware, drivers, office (inclui `artcraft`), firewall, security, tasks, seriais inválidos. |
| `version.py` | `__version__ = "6.5.0"` — fonte única de verdade (consumido por GUI, CLI, BAT, docs). |
| `scripts/` | Scripts PowerShell extraídos (copiados para `C:\Scripts\scripts\`): `cpfani_watchdog.ps1`, `cpfani_snapshot_diario.ps1`, `cpfani_manutencao_rede.ps1`, `cpfani_instalar_tudo.ps1`. |
| `manutencao_rede.bat` | Script auxiliar DHCP/DNS (gerado pelo Python). |
| `instalar_tudo.ps1` | Atualizador de software (logon). |
| `update_checker.ps1` | Verificador de atualizações do projeto (opcional/legado). |
| `patch_drive.py` | Script legado de patch — **manter apenas se usado em fluxos externos**. |
| `office-migration.bat` | **NOVO v6.5.0**: Migração ArtCraft Office (4 etapas: Backup → Uninstall → Cleanup → Install Office 2021 LTSC via ODT). Ferramenta autônoma na raiz + opção na GUI. |
| `credentials/oauth2_credentials.json` | Credenciais OAuth2 Desktop Google. |
| `credentials/oauth2_credentials.example.json` | Template para documentação (não sensível). |
| `resources/logo_cpfani.png` | Logo opcional na GUI (exibido no cabeçalho da Sidebar). |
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

## 🚀 Como Usar (v6.5.0)

### 1. Deploy Completo — Nova Interface Enterprise
1. Coloque o projeto em disco local, ex: `C:\Scripts\Setup_CPFANI`.
2. Clique com botão direito em `EXECUTAR.bat` → **Executar como Administrador**.
3. Aguarde preparação do ambiente (Python, Chocolatey, dependências).
4. Na **Sidebar esquerda** (fixa 260px), preencha **Identificação da Estação**:
   - **Unidade**: Selecione no `ComboBox` (20 unidades oficiais, inclui `25341 – Dom Pedro`).
   - **Técnico / Usuário**: Digite o nome do técnico.
   > *Valores persistem entre execuções via `C:\Scripts\cpfani_snapshot_info.json`.*
5. Navegue pelas **3 Abas** da área principal:
   - **Provisionamento**: Configure Sistema & Segurança, Suíte Office (Nenhum / Office 2021 / OnlyOffice / **ArtCraft Office**), Drivers, Automação, Aplicativos Corporativos.
   - **Inventário & Drive**: Gere snapshot manual, verifique status Google Drive, consulte task agendada.
   - **Console de Execução**: Logs expandidos em tempo real, botões Copiar/Limpar.
6. Clique no botão principal **Iniciar Provisionamento** (barra inferior fixa).
7. Acompanhe progresso na **Barra de Ação** (etapa, %, Mini-Console) e na aba **Console de Execução**.
8. Ao final, revise alerta de upload Drive se houver.

### 2. Opção ArtCraft Office Migration (NOVO v6.5.0)
No seletor **Suíte Office** (aba Provisionamento), escolha **"ArtCraft Office"**.
- Executa `office-migration.bat` (raiz do projeto) em 4 etapas silenciosas:
  1. **BACKUP** — Chaves de produto, registro Office, templates usuário.
  2. **UNINSTALL** — Office Scrubber + WMI (2010/2013/2016/2019/365) + Click-to-Run.
  3. **CLEANUP** — Registro (HKLM/HKCU), pastas residuais, tasks agendadas, serviços Office.
  4. **INSTALL** — Baixa ODT, gera `configuration.xml` (ProPlus2021Volume, pt-BR/en-US, exclui Groove/OneDrive/Teams/Publisher/Access), baixa pacotes, instala, ativa.
- Log completo em `C:\Scripts\Logs\office_migration_*.log`, artefatos em `C:\Scripts\OfficeMigration\`.
- Também executável standalone: clique com botão direito em `office-migration.bat` → **Executar como Administrador**.

### 3. Gerar Apenas Snapshot (GUI)
Aba **Inventário & Drive** → clique **Gerar Snapshot Completo** → usa Unidade/Técnico da Sidebar → gera snapshot → tenta enviar ao Drive → cria/atualiza task `CPFANI_SnapshotDiario`.

### 4. Gerar Snapshot Manual (CLI)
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

### 5. Verificar Tarefa de Snapshot
GUI: Aba **Inventário & Drive** → botão **Verificar Task Agendada**. Ou manual:
```powershell
schtasks /query /tn "CPFANI_SnapshotDiario" /fo LIST /v
```

---

## 📅 Tarefas Agendadas (v6.5.0)

| Tarefa | Horário/Gatilho | Criada Quando |
|--------|-----------------|---------------|
| `CPFANI_Watchdog` | Logon | Deploy com Self-Healing |
| `CPFANI_ReinicioDiario` | Diário 21:00 | Deploy com reinício |
| `CPFANI_ManutencaoRede` | Diário 08:00 | Deploy com manutenção rede |
| `CPFANI_InstalarTudo` | Logon | Deploy com atualizador |
| `CPFANI_SnapshotDiario` | Diário 11:00 | Deploy, snapshot manual, `run_snapshot_only.py` |

Todas rodam como `SYSTEM` com privilégio `highest`. Scripts PowerShell em `C:\Scripts\scripts\` com hash SHA256 validado (sidecar `.sha256`).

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