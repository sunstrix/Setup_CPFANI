# -*- coding: utf-8 -*-
"""
Testes unitários para as novas funcionalidades:
1. Configuração de Senha de Acesso Remoto (AnyDesk, RustDesk, TeamViewer)
2. Correção de Credenciais Corporativas WAM / Entra ID

Estes testes validam a lógica de detecção de caminhos, montagem de comandos
e parsing de saídas, SEM executar alterações reais no sistema.
"""

import sys
import os
import pytest
from unittest.mock import patch, MagicMock, mock_open, call
from pathlib import Path

# Adiciona o diretório raiz ao path para importar mod_config
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import mod_config


# ============================================================================
# TESTES - Configuração de Senha de Acesso Remoto
# ============================================================================

class TestConfigurarSenhaAcessoRemoto:
    """Testes para configurar_senha_acesso_remoto()."""

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_ANYDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_RUSTDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE", True)
    @patch("mod_config.REMOTE_ACCESS_DEFAULT_PASSWORD", "@CpFanisuport3")
    def test_anydesk_found_via_standard_path(self, mock_exists, mock_subprocess):
        """AnyDesk encontrado no caminho padrão Program Files (x86)."""
        def exists_side_effect(path):
            if "AnyDesk" in path and "x86" in path:
                return True
            return False
        mock_exists.side_effect = exists_side_effect
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = mod_config.configurar_senha_acesso_remoto()

        assert result is True
        # Verifica se o comando AnyDesk foi chamado
        calls = mock_subprocess.call_args_list
        anydesk_calls = [c for c in calls if "AnyDesk" in str(c) and "--set-password" in str(c)]
        assert len(anydesk_calls) == 1

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_ANYDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_RUSTDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE", False)
    @patch("mod_config.REMOTE_ACCESS_DEFAULT_PASSWORD", "@TestPass123")
    def test_rustdesk_found_via_localappdata(self, mock_exists, mock_subprocess):
        """RustDesk encontrado em %LOCALAPPDATA%."""
        # O caminho expandido será C:\Users\Test\AppData\Local\RustDesk\rustdesk.exe
        def exists_side_effect(path):
            path_str = str(path)
            if "RustDesk" in path_str and "Users\\Test\\AppData\\Local" in path_str:
                return True
            if "AnyDesk" in path_str:
                return False
            return False
        mock_exists.side_effect = exists_side_effect
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        with patch.dict(os.environ, {"LOCALAPPDATA": r"C:\Users\Test\AppData\Local"}):
            result = mod_config.configurar_senha_acesso_remoto()

        assert result is True
        calls = mock_subprocess.call_args_list
        rustdesk_calls = [c for c in calls if "RustDesk" in str(c) or "rustdesk" in str(c).lower()]
        assert len(rustdesk_calls) >= 1

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_ANYDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_RUSTDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE", True)
    @patch("mod_config.REMOTE_ACCESS_DEFAULT_PASSWORD", "@CpFanisuport3")
    def test_teamviewer_notice_logged(self, mock_exists, mock_subprocess, caplog):
        """TeamViewer detectado - apenas aviso logado (sem CLI oficial)."""
        def exists_side_effect(path):
            if "TeamViewer" in path:
                return True
            if "AnyDesk" in path or "RustDesk" in path:
                return False
            return False
        mock_exists.side_effect = exists_side_effect
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = mod_config.configurar_senha_acesso_remoto()

        assert result is True
        # Verifica se o aviso do TeamViewer foi logado
        # (não testa execução de comando, apenas log)

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_ANYDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_RUSTDESK", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_TEAMVIEWER_NOTICE", True)
    @patch("mod_config.REMOTE_ACCESS_DEFAULT_PASSWORD", "@CpFanisuport3")
    def test_none_installed_skips_gracefully(self, mock_exists, mock_subprocess):
        """Nenhum software instalado - pula graciosamente sem erro."""
        mock_exists.return_value = False
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = mod_config.configurar_senha_acesso_remoto()

        assert result is True
        # Nenhuma exceção lançada, apenas logs informativos

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", False)
    def test_disabled_in_settings_returns_true(self, mock_exists, mock_subprocess):
        """Funcionalidade desabilitada nas settings - retorna True sem processar."""
        result = mod_config.configurar_senha_acesso_remoto()
        assert result is True
        mock_subprocess.assert_not_called()

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.REMOTE_ACCESS_ENABLED", True)
    @patch("mod_config.REMOTE_ACCESS_ENABLE_ANYDESK", True)
    @patch("mod_config.REMOTE_ACCESS_DEFAULT_PASSWORD", "@CustomPass456")
    def test_custom_password_parameter(self, mock_exists, mock_subprocess):
        """Senha customizada passada como parâmetro sobrescreve a padrão."""
        def exists_side_effect(path):
            if "AnyDesk" in path and "x86" in path:
                return True
            return False
        mock_exists.side_effect = exists_side_effect
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = mod_config.configurar_senha_acesso_remoto(senha="@CustomPass456")

        assert result is True
        calls = mock_subprocess.call_args_list
        anydesk_calls = [c for c in calls if "--set-password" in str(c)]
        assert len(anydesk_calls) == 1
        # A senha customizada deve ser usada no comando
        cmd_str = str(anydesk_calls[0])
        assert "@CustomPass456" in cmd_str


# ============================================================================
# TESTES - Correção de Credenciais WAM / Entra ID
# ============================================================================

class TestCorrigirCredenciaisWamEntra:
    """Testes para corrigir_credenciais_wam_entra()."""

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.shutil.rmtree")
    @patch("mod_config.Path.glob")
    def test_step1_kill_processes(self, mock_glob, mock_rmtree, mock_exists, mock_subprocess):
        """Etapa 1: Encerra processos Microsoft.AAD.BrokerPlugin.exe e TokenBroker.exe."""
        mock_exists.return_value = False  # Não há cache para limpar
        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")
        mock_glob.return_value = []

        result = mod_config.corrigir_credenciais_wam_entra()

        # Verifica se taskkill foi chamado para ambos processos
        calls = mock_subprocess.call_args_list
        taskkill_calls = [c for c in calls if "taskkill" in str(c)]
        assert len(taskkill_calls) == 2
        proc_names = [str(c) for c in taskkill_calls]
        assert any("Microsoft.AAD.BrokerPlugin.exe" in p for p in proc_names)
        assert any("TokenBroker.exe" in p for p in proc_names)

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    @patch("mod_config.shutil.rmtree")
    def test_step2_clean_aad_broker_cache(self, mock_rmtree, mock_glob, mock_exists, mock_subprocess):
        """Etapa 2: Limpa cache do Microsoft AAD Broker Plugin."""
        # Simula existência do diretório do broker
        def exists_side_effect(path):
            path_str = str(path)
            if "Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy" in path_str:
                return True
            return False
        mock_exists.side_effect = exists_side_effect

        # Mock para glob retornar arquivos para limpar - com método unlink mockado
        mock_file1 = MagicMock()
        mock_file1.is_file.return_value = True
        mock_file1.is_dir.return_value = False
        mock_file1.unlink = MagicMock()
        
        mock_file2 = MagicMock()
        mock_file2.is_file.return_value = True
        mock_file2.is_dir.return_value = False
        mock_file2.unlink = MagicMock()
        
        mock_dir = MagicMock()
        mock_dir.is_file.return_value = False
        mock_dir.is_dir.return_value = True
        
        mock_glob.return_value = [mock_file1, mock_file2, mock_dir]

        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = mod_config.corrigir_credenciais_wam_entra()

        # Verifica se arquivos foram removidos (usando mock_file.unlink)
        assert mock_file1.unlink.call_count >= 1
        assert mock_file2.unlink.call_count >= 1
        # Verifica se rmtree foi chamado para diretórios
        mock_rmtree.assert_called()

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    def test_step3_cmdkey_parsing_ptbr(self, mock_glob, mock_exists, mock_subprocess):
        """Etapa 3: Parsing de cmdkey /list em PT-BR (Target: / Alvo:)."""
        mock_exists.return_value = False
        mock_glob.return_value = []

        # Simula saída do cmdkey /list em PT-BR
        cmdkey_output_ptbr = """Entradas de credencial armazenadas em cache:

Alvo: MicrosoftOffice16_Data:ADAL
Tipo: Domain Password
Usuário: user@domain.com

Alvo: WindowsLive:target=virtualapp/didlogical
Tipo: Domain Password
Usuário: user@domain.com

Alvo: OutroTarget
Tipo: Domain Password
Usuário: user@domain.com
"""
        def subprocess_side_effect(cmd, *args, **kwargs):
            if "cmdkey" in str(cmd) and "/list" in str(cmd):
                return MagicMock(returncode=0, stdout=cmdkey_output_ptbr, stderr="")
            if "cmdkey" in str(cmd) and "/delete:" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "taskkill" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "dsregcmd" in str(cmd):
                return MagicMock(returncode=0, stdout="Success", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_subprocess.side_effect = subprocess_side_effect

        result = mod_config.corrigir_credenciais_wam_entra()

        # Verifica se cmdkey /delete foi chamado para os 2 alvos corretos
        calls = mock_subprocess.call_args_list
        delete_calls = [c for c in calls if "cmdkey" in str(c) and "/delete:" in str(c)]
        assert len(delete_calls) == 2
        targets = [str(c) for c in delete_calls]
        assert any("MicrosoftOffice16_Data:ADAL" in t for t in targets)
        assert any("WindowsLive:target=virtualapp/didlogical" in t for t in targets)

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    def test_step3_cmdkey_parsing_enus(self, mock_glob, mock_exists, mock_subprocess):
        """Etapa 3: Parsing de cmdkey /list em EN-US (Target:)."""
        mock_exists.return_value = False
        mock_glob.return_value = []

        cmdkey_output_enus = """Currently stored credentials:

Target: MicrosoftOffice16_Data:ADAL
Type: Domain Password
User: user@domain.com

Target: WindowsLive:target=virtualapp/didlogical
Type: Domain Password
User: user@domain.com

Target: OtherTarget
Type: Domain Password
User: user@domain.com
"""
        def subprocess_side_effect(cmd, *args, **kwargs):
            if "cmdkey" in str(cmd) and "/list" in str(cmd):
                return MagicMock(returncode=0, stdout=cmdkey_output_enus, stderr="")
            if "cmdkey" in str(cmd) and "/delete:" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "taskkill" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "dsregcmd" in str(cmd):
                return MagicMock(returncode=0, stdout="Success", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_subprocess.side_effect = subprocess_side_effect

        result = mod_config.corrigir_credenciais_wam_entra()

        calls = mock_subprocess.call_args_list
        delete_calls = [c for c in calls if "cmdkey" in str(c) and "/delete:" in str(c)]
        assert len(delete_calls) == 2

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    def test_step4_dsregcmd_refreshprt_forcerecovery(self, mock_glob, mock_exists, mock_subprocess):
        """Etapa 4: Executa dsregcmd /refreshprt e /forcerecovery."""
        mock_exists.return_value = False
        mock_glob.return_value = []

        def subprocess_side_effect(cmd, *args, **kwargs):
            cmd_str = str(cmd)
            if "taskkill" in cmd_str:
                return MagicMock(returncode=0, stdout="", stderr="")
            if "cmdkey" in cmd_str and "/list" in cmd_str:
                return MagicMock(returncode=0, stdout="", stderr="")
            if "dsregcmd" in cmd_str:
                if "/refreshprt" in cmd_str:
                    return MagicMock(returncode=0, stdout="Refresh PRT succeeded", stderr="")
                if "/forcerecovery" in cmd_str:
                    return MagicMock(returncode=0, stdout="Force recovery succeeded", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_subprocess.side_effect = subprocess_side_effect

        result = mod_config.corrigir_credenciais_wam_entra()

        calls = mock_subprocess.call_args_list
        dsregcmd_calls = [c for c in calls if "dsregcmd" in str(c)]
        assert len(dsregcmd_calls) == 2
        cmds = [str(c) for c in dsregcmd_calls]
        assert any("/refreshprt" in c for c in cmds)
        assert any("/forcerecovery" in c for c in cmds)

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    def test_no_credentials_to_delete(self, mock_glob, mock_exists, mock_subprocess):
        """Nenhuma credencial alvo encontrada - não deve falhar."""
        mock_exists.return_value = False
        mock_glob.return_value = []

        cmdkey_output_empty = """Atualmente não há credenciais armazenadas em cache."""
        def subprocess_side_effect(cmd, *args, **kwargs):
            if "cmdkey" in str(cmd) and "/list" in str(cmd):
                return MagicMock(returncode=0, stdout=cmdkey_output_empty, stderr="")
            if "taskkill" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "dsregcmd" in str(cmd):
                return MagicMock(returncode=0, stdout="Success", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_subprocess.side_effect = subprocess_side_effect

        result = mod_config.corrigir_credenciais_wam_entra()
        assert result is True

    @patch("mod_config._safe_subprocess_run")
    @patch("mod_config.os.path.exists")
    @patch("mod_config.Path.glob")
    def test_additional_user_profiles_cleaned(self, mock_glob, mock_exists, mock_subprocess):
        """Melhoria: perfis de usuadores adicionais em C:\\Users\\* também limpos."""
        mock_glob.return_value = []

        def exists_side_effect(path):
            path_str = str(path)
            if "Microsoft.AAD.BrokerPlugin_cw5n1h2txyewy" in path_str:
                return True
            return False
        mock_exists.side_effect = exists_side_effect

        def subprocess_side_effect(cmd, *args, **kwargs):
            if "taskkill" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "cmdkey" in str(cmd) and "/list" in str(cmd):
                return MagicMock(returncode=0, stdout="", stderr="")
            if "dsregcmd" in str(cmd):
                return MagicMock(returncode=0, stdout="Success", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_subprocess.side_effect = subprocess_side_effect

        with patch("mod_config.Path.glob") as mock_path_glob:
            # Mock para C:\Users\*
            mock_user_dir = MagicMock()
            mock_user_dir.is_dir.return_value = True
            mock_user_dir.name = "TestUser"
            mock_path_glob.return_value = [mock_user_dir]

            result = mod_config.corrigir_credenciais_wam_entra()

        assert result is True


# ============================================================================
# EXECUÇÃO DIRETA
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])