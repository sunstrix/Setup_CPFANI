# -*- coding: utf-8 -*-
import re
import shutil
from pathlib import Path

gui_path = Path("gui.py")

if not gui_path.exists():
    raise SystemExit("[ERRO] gui.py nao encontrado no diretorio atual.")

backup_path = gui_path.with_suffix(".py.bak_locais")
shutil.copy2(gui_path, backup_path)
print(f"[OK] Backup criado: {backup_path}")

text = gui_path.read_text(encoding="utf-8", errors="replace")

# Ajusta o encoding do arquivo para UTF-8
if "# -*- coding: ascii -*-" in text:
    text = text.replace("# -*- coding: ascii -*-", "# -*- coding: utf-8 -*-", 1)
elif "# -*- coding: utf-8 -*-" not in text:
    text = "# -*- coding: utf-8 -*-\n" + text

new_locais = '''        locais = [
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
            "23379 – Piraporinha"
        ]'''

pattern = re.compile(r"^        locais = \[.*?^        \]", re.DOTALL | re.MULTILINE)

new_text, count = pattern.subn(lambda m: new_locais, text, count=1)

if count == 0:
    print("[AVISO] Bloco 'locais' nao encontrado no gui.py.")
else:
    print("[OK] Bloco 'locais' restaurado com os nomes originais.")

# Mantem CRLF no arquivo
new_text = new_text.replace("\r\n", "\n").replace("\n", "\r\n")

gui_path.write_text(new_text, encoding="utf-8")
print("[OK] gui.py atualizado com encoding UTF-8.")