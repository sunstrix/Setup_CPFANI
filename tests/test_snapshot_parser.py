# -*- coding: utf-8 -*-
"""
Testes unitários e de regressão para parsing de snapshots CP Fani.
Garante compatibilidade com Dashboard-TI (parser.py).

Cobertura:
- Monitores com serial válido (V6.2.0+ com ID_Unico)
- Monitores sem serial (SEM-SN-<PC_ID>-M<n>)
- Monitores com serial duplicado na mesma máquina (-D2, -D3)
- Rótulo duplo: Numero_de_Serie + Nº de Série
- Impressoras instaladas (Win32_Printer)
- Dispositivos POS brutos (PnP/USB - ESC/POS, térmicas)
- Normalização de texto (acentos, caracteres especiais)
- Snapshots legados (sem ID_Unico, apenas Numero_de_Serie)
"""

import sys
import os
import pytest

# Adiciona o diretório raiz ao path para importar mod_config
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import mod_config


# ============================================================================
# FIXTURES - Snapshots simulados
# ============================================================================

@pytest.fixture
def snapshot_v630_full():
    """Snapshot completo V6.3.0+ com monitores (ID_Unico), impressoras, POS."""
    return r"""============================================================
SNAPSHOT CP FANI V6.3.0 (Edicao Infiltrado + Self-Healing)
Gerado em: 14/12/2026 11:00:00

[ID]
Local   : 14120 - ARPEL SBC
Usuario : Alex
Origem  : Deploy Manual

[HARDWARE]
Nome_Computador     : PDV-001
Modelo_Sistema      : OptiPlex 7090
Processador         : Intel Core i5-10500
Memoria_RAM         : 16.0 GB
Windows             : Windows 10 Pro
BIOS_Serial         : ABC123456
ID (MAC/Proc)       : A1B2C3D4E5F6

[SUPORTE]
AnyDesk    : 123456789
TeamViewer : 987654321
RustDesk   : 555666777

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

 Monitor 3:
   Modelo          : Dell P2419H
   Numero_de_Serie : 105NTMX2A775
   Nº de Série     : 105NTMX2A775-D2
   ID_Unico        : 105NTMX2A775-D2

============================================================

============================================================
 PERIFÉRICOS — IMPRESSORAS
============================================================
 Impressora 1:
   Nome          : EPSON TM-T20II
   Status        : Idle
   Porta         : USB001
   Driver        : EPSON TM-T20II
   Compartilhada : Nao
   IP            : N/A

 Impressora 2:
   Nome          : HP LaserJet Pro M404
   Status        : Idle
   Porta         : IP_192.168.1.50
   Driver        : HP LaserJet Pro M404
   Compartilhada : Sim
   IP            : 192.168.1.50
   Modelo (SNMP) : HP LaserJet Pro M404
   Serial (SNMP) : CN12345678

============================================================

============================================================
 ADAPTADORES DE REDE
============================================================
 Adaptador 1:
   Nome        : Ethernet0
   Descricao   : Intel(R) Ethernet Connection
   MAC Address : A1-B2-C3-D4-E5-F6
   Status      : Up

============================================================

============================================================
 IMPRESSORAS DETECTADAS
============================================================
Impressoras instaladas (2 encontradas):
 - [USB] EPSON TM-T20II (Porta: USB001, Padrao: Sim, Status: Idle, Driver: EPSON TM-T20II)
 - [REDE] HP LaserJet Pro M404 (Porta: IP_192.168.1.50, Padrao: Nao, Status: Idle, Driver: HP LaserJet Pro M404)

Dispositivos POS brutos (1 encontrados):
 - [USB] EPSON TM-T20II (ID: USB\VID_04B8&PID_0E15, Status: OK)

============================================================
"""


@pytest.fixture
def snapshot_v620_monitores_only():
    """Snapshot V6.2.0 apenas com seção de monitores (rótulo duplo)."""
    return """============================================================
 PERIFÉRICOS — MONITORES
============================================================
 Monitor 1:
   Modelo          : Samsung S24F350
   Numero_de_Serie : H123456
   Nº de Série     : H123456
   ID_Unico        : H123456

 Monitor 2:
   Modelo          : Monitor Genérico
   Numero_de_Serie : N/A
   Nº de Série     : SEM-SN-A1B2C3D4E5F6-M2
   ID_Unico        : SEM-SN-A1B2C3D4E5F6-M2

============================================================
"""


@pytest.fixture
def snapshot_legacy_no_id_unico():
    """Snapshot antigo (legacy) sem ID_Unico, apenas Numero_de_Serie."""
    return """============================================================
 PERIFERICOS - MONITORES
============================================================
 Monitor 1:
   Modelo          : LG 24MK430
   Numero_de_Serie : 105NTMX2A775

 Monitor 2:
   Modelo          : Monitor Generico
   Numero_de_Serie : N/A

============================================================
"""


@pytest.fixture
def snapshot_with_pos_printers():
    """Snapshot com dispositivos POS/ESC-POS brutos."""
    return r"""============================================================
 IMPRESSORAS DETECTADAS
============================================================
Impressoras instaladas (1 encontradas):
 - [USB] Bematech MP-4200 (Porta: USB001, Padrao: Sim, Status: Idle, Driver: Bematech MP-4200)

Dispositivos POS brutos (2 encontrados):
 - [USB] EPSON TM-T20II (ID: USB\VID_04B8&PID_0E15, Status: OK)
 - [Ports] Elgin i9 (ID: FTDI\VID_0403+PID_6001, Status: OK)

============================================================
"""


@pytest.fixture
def snapshot_special_chars():
    """Snapshot com acentos e caracteres especiais para testar normalização."""
    return """============================================================
 PERIFÉRICOS — MONITORES
============================================================
 Monitor 1:
   Modelo          : LG 24MK430
   Numero_de_Série : 105NTMX2A775
   Nº de Série     : 105NTMX2A775
   ID_Unico        : 105NTMX2A775

============================================================
"""


# ============================================================================
# TESTES - Normalização de texto
# ============================================================================

def test_normalize_snapshot_text_basic():
    text = "PERIFÉRICOS — MONITORES\nNúmero de Série: 123"
    normalized = mod_config._normalize_snapshot_text(text)
    assert "PERIFERICOS" in normalized
    assert "MONITORES" in normalized
    assert "Numero de Serie" in normalized
    assert "123" in normalized


def test_normalize_snapshot_text_removes_accents():
    text = "Configuração: São Paulo"
    normalized = mod_config._normalize_snapshot_text(text)
    assert "Configuracao" in normalized
    assert "Sao Paulo" in normalized


def test_normalize_snapshot_text_handles_bytes():
    text = b"Monitor 1:\n  Modelo: LG"
    normalized = mod_config._normalize_snapshot_text(text)
    assert isinstance(normalized, str)
    assert "Monitor" in normalized


# ============================================================================
# TESTES - Parsing de Monitores
# ============================================================================

def test_parse_monitors_v630_full(snapshot_v630_full):
    monitors = mod_config._parse_monitors_from_hardware_snapshot(snapshot_v630_full)
    assert len(monitors) == 3

    # Monitor 1: serial válido único
    m1 = monitors[0]
    assert m1["Numero_Monitor"] == 1
    assert m1["Modelo"] == "LG 24MK430"
    assert m1["Serial"] == "105NTMX2A775"
    assert m1["ID_Unico"] == "105NTMX2A775"

    # Monitor 2: serial inválido → SEM-SN (acentos normalizados para ASCII)
    m2 = monitors[1]
    assert m2["Numero_Monitor"] == 2
    assert m2["Modelo"] == "Monitor Generico"
    assert m2["Serial"] == "SEM-SN-A1B2C3D4E5F6-M2"
    assert m2["ID_Unico"] == "SEM-SN-A1B2C3D4E5F6-M2"

    # Monitor 3: serial duplicado → -D2
    m3 = monitors[2]
    assert m3["Numero_Monitor"] == 3
    assert m3["Modelo"] == "Dell P2419H"
    assert m3["Serial"] == "105NTMX2A775-D2"
    assert m3["ID_Unico"] == "105NTMX2A775-D2"


def test_parse_monitors_v620_dual_label(snapshot_v620_monitores_only):
    monitors = mod_config._parse_monitors_from_hardware_snapshot(snapshot_v620_monitores_only)
    assert len(monitors) == 2
    # Prioridade: ID_Unico > Numero_de_Serie
    assert monitors[0]["ID_Unico"] == "H123456"
    assert monitors[1]["ID_Unico"] == "SEM-SN-A1B2C3D4E5F6-M2"


def test_parse_monitors_legacy_fallback(snapshot_legacy_no_id_unico):
    """Legacy: sem ID_Unico, usa Numero_de_Serie (com fallback para N/A)."""
    monitors = mod_config._parse_monitors_from_hardware_snapshot(snapshot_legacy_no_id_unico)
    assert len(monitors) == 2
    assert monitors[0]["ID_Unico"] == "105NTMX2A775"
    assert monitors[1]["ID_Unico"] == "N/A"  # serial inválido vira N/A no legacy


def test_parse_monitors_special_chars_normalized(snapshot_special_chars):
    """Acentos em 'Número_de_Série' são normalizados para 'Numero_de_Serie'."""
    monitors = mod_config._parse_monitors_from_hardware_snapshot(snapshot_special_chars)
    assert len(monitors) == 1
    assert monitors[0]["ID_Unico"] == "105NTMX2A775"


def test_parse_monitors_empty_section():
    """Seção inexistente retorna lista vazia."""
    text = "Nada aqui"
    monitors = mod_config._parse_monitors_from_hardware_snapshot(text)
    assert monitors == []


def test_parse_monitors_malformed_no_crash():
    """Snapshot malformado não deve lançar exceção."""
    text = "PERIFERICOS - MONITORES\nMonitor 1:\n  Modelo: Test"
    monitors = mod_config._parse_monitors_from_hardware_snapshot(text)
    # Deve parsear o que conseguir
    assert isinstance(monitors, list)


# ============================================================================
# TESTES - Parsing de Impressoras
# ============================================================================

def test_parse_printers_v630_full(snapshot_v630_full):
    printers = mod_config._parse_printers_from_hardware_snapshot(snapshot_v630_full)
    assert len(printers) == 2

    p1 = printers[0]
    assert p1["Nome"] == "EPSON TM-T20II"
    assert p1["Tipo"] == "USB"
    assert p1["Porta"] == "USB001"

    p2 = printers[1]
    assert p2["Nome"] == "HP LaserJet Pro M404"
    assert p2["Tipo"] == "Rede"
    assert p2["IP"] == "192.168.1.50"
    assert p2["Modelo_SNMP"] == "HP LaserJet Pro M404"
    assert p2["Serial_SNMP"] == "CN12345678"


def test_parse_printers_pos_raw(snapshot_with_pos_printers):
    """Impressoras POS brutas não estão na seção PERIFERICOS - IMPRESSORAS,
    mas o parser não deve falhar."""
    printers = mod_config._parse_printers_from_hardware_snapshot(snapshot_with_pos_printers)
    # A seção IMPRESSORAS DETECTADAS não é parseada por _parse_printers_from_hardware_snapshot
    # (ela é apenas texto livre no snapshot). O parser busca PERIFERICOS - IMPRESSORAS.
    assert isinstance(printers, list)


def test_parse_printers_determines_type():
    """Verifica determinação de tipo (REDE, USB, LOCAL)."""
    text = """============================================================
 PERIFERICOS - IMPRESSORAS
============================================================
 Impressora 1:
   Nome          : Rede Printer
   Porta         : IP_10.0.0.1
   Driver        : Driver
   IP            : 10.0.0.1

 Impressora 2:
   Nome          : USB Printer
   Porta         : USB002
   Driver        : Driver

 Impressora 3:
   Nome          : Serial Printer
   Porta         : COM1
   Driver        : Driver

 Impressora 4:
   Nome          : Paralela Printer
   Porta         : LPT1
   Driver        : Driver

 Impressora 5:
   Nome          : Local Printer
   Porta         : PORTPROMPT:
   Driver        : Driver

============================================================
"""
    printers = mod_config._parse_printers_from_hardware_snapshot(text)
    assert len(printers) == 5
    assert printers[0]["Tipo"] == "Rede"
    assert printers[1]["Tipo"] == "USB"
    assert printers[2]["Tipo"] == "SERIAL"
    assert printers[3]["Tipo"] == "PARALELA"
    assert printers[4]["Tipo"] == "Local"


def test_parse_printers_empty():
    printers = mod_config._parse_printers_from_hardware_snapshot("Sem impressoras")
    assert printers == []


# ============================================================================
# TESTES - Geração de IDs Únicos (integração)
# ============================================================================

def test_gerar_ids_unicos_monitores_valid_unique():
    monitores = [
        {"Numero_de_Serie": "ABC123", "Modelo": "Monitor 1"},
        {"Numero_de_Serie": "DEF456", "Modelo": "Monitor 2"},
    ]
    result = mod_config._gerar_ids_unicos_monitores(monitores, "PC123")
    assert result[0]["ID_Unico"] == "ABC123"
    assert result[1]["ID_Unico"] == "DEF456"


def test_gerar_ids_unicos_monitores_invalid_serial():
    monitores = [
        {"Numero_de_Serie": "N/A", "Modelo": "Genérico"},
        {"Numero_de_Serie": "", "Modelo": "Desconhecido"},
        {"Numero_de_Serie": "0", "Modelo": "Zero"},
        {"Numero_de_Serie": "to be filled by o.e.m.", "Modelo": "OEM"},
    ]
    result = mod_config._gerar_ids_unicos_monitores(monitores, "MAC123")
    assert result[0]["ID_Unico"] == "SEM-SN-MAC123-M1"
    assert result[1]["ID_Unico"] == "SEM-SN-MAC123-M2"
    assert result[2]["ID_Unico"] == "SEM-SN-MAC123-M3"
    assert result[3]["ID_Unico"] == "SEM-SN-MAC123-M4"


def test_gerar_ids_unicos_monitores_duplicate_serial():
    monitores = [
        {"Numero_de_Serie": "SAME123", "Modelo": "Monitor 1"},
        {"Numero_de_Serie": "SAME123", "Modelo": "Monitor 2"},
        {"Numero_de_Serie": "SAME123", "Modelo": "Monitor 3"},
    ]
    result = mod_config._gerar_ids_unicos_monitores(monitores, "PC999")
    assert result[0]["ID_Unico"] == "SAME123"
    assert result[1]["ID_Unico"] == "SAME123-D2"
    assert result[2]["ID_Unico"] == "SAME123-D3"


def test_gerar_ids_unicos_case_insensitive_invalid():
    """Seriais inválidos são comparados case-insensitive."""
    monitores = [
        {"Numero_de_Serie": "N/A", "Modelo": "1"},
        {"Numero_de_Serie": "n/a", "Modelo": "2"},
        {"Numero_de_Serie": "Null", "Modelo": "3"},
        {"Numero_de_Serie": "NULL", "Modelo": "4"},
    ]
    result = mod_config._gerar_ids_unicos_monitores(monitores, "PC")
    assert all(m["ID_Unico"].startswith("SEM-SN") for m in result)


# ============================================================================
# TESTES - Integração completa (snapshot → parse → Dashboard compatível)
# ============================================================================

def test_snapshot_roundtrip_monitores_dashboard_compatible(snapshot_v630_full):
    """Simula o que o Dashboard-TI parser.py faria:
    - Lê 'Nº de Série' (regex: N[º°.]?\\s*de\\s*S[ée]rie)
    - Espera valor único e válido para cada monitor
    """
    # regex pattern for reference: r"N[º°.]?\s*de\s*S[ée]rie"
    monitors = mod_config._parse_monitors_from_hardware_snapshot(snapshot_v630_full)

    # Dashboard usa o campo "Serial" que mapeia para ID_Unico no nosso parser
    serials = [m["ID_Unico"] for m in monitors]

    # Todos devem ser únicos (sem colapso)
    assert len(serials) == len(set(serials)), f"Seriais duplicados detectados: {serials}"

    # Nenhum deve ser serial inválido conhecido pelo Dashboard
    invalid_for_dashboard = {"N/A", "0", "-", "--", "null", "none", "sem série", "sem serie", "sem sn", "s/n", "sn", "desconhecido", "unknown", "to be filled by o.e.m.", "to be filled", "default string", "not available", "00000000", "0000000000"}
    for s in serials:
        assert s not in invalid_for_dashboard, f"Serial inválido para Dashboard: {s}"

    # Contagem deve bater com número real de monitores no snapshot
    assert len(monitors) == 3


def test_snapshot_roundtrip_printers_preserves_pos_info():
    """Verifica que impressoras USB/REDE/SERIAL mantêm tipo correto."""
    text = """============================================================
 PERIFERICOS - IMPRESSORAS
============================================================
 Impressora 1:
   Nome          : Thermal POS
   Porta         : USB001
   Driver        : Generic
   IP            : N/A

 Impressora 2:
   Nome          : Network Printer
   Porta         : 192.168.1.100
   Driver        : HP Universal
   IP            : 192.168.1.100

============================================================
"""
    printers = mod_config._parse_printers_from_hardware_snapshot(text)
    assert len(printers) == 2
    assert printers[0]["Tipo"] == "USB"
    assert printers[1]["Tipo"] == "Rede"


# ============================================================================
# TESTES - Hash SHA256 (utilitário crítico)
# ============================================================================

def test_sha256_verification(tmp_path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("hello world")
    expected = "B94D27B9934D3E08A52E52D7DA7DABFAC484EFE3775377E4D6F2E7F2E8D9E6B5"  # errado
    # Hash correto de "hello world"
    correct = mod_config._get_file_sha256(str(test_file))
    assert correct is not None
    assert len(correct) == 64
    assert mod_config._verify_sha256(str(test_file), correct) is True
    assert mod_config._verify_sha256(str(test_file), expected) is False


# ============================================================================
# TESTES - Configuração SERIAIS_INVALIDOS_MONITOR
# ============================================================================

def test_seriais_invalidos_contains_known_placeholders():
    """Verifica que placeholders conhecidos de EDID/fabricante estão na lista."""
    placeholders = ["16843009", "01010101", "ffffffff", "123456789", "11111111", "serial", "oem", "test"]
    for p in placeholders:
        assert p.lower() in mod_config.SERIAIS_INVALIDOS_MONITOR, f"Placeholder '{p}' deveria estar na lista de inválidos"


# ============================================================================
# EXECUÇÃO DIRETA
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])