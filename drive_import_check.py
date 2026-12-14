$py = @'
# -*- coding: ascii -*-
import os
import sys
import pickle
import traceback
from pathlib import Path

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
except ImportError as e:
    print("[ERRO] Falha ao importar bibliotecas Google: " + str(e))
    traceback.print_exc()
    sys.exit(1)

SCOPES = ["https://www.googleapis.com/auth/drive"]
FOLDER_ID = "1EldWrM7U2tP4SPoGczMJyNdIIIcCsX3d"

BASE = Path(__file__).parent
CREDS = BASE / "credentials" / "oauth2_credentials.json"
TOKEN = BASE / "credentials" / "token.pickle"
TEST_FILE = BASE / "drive_upload_test.txt"


def main():
    print("[INFO] Python executavel: " + sys.executable)

    if not CREDS.exists():
        print("[ERRO] Credenciais nao encontradas: " + str(CREDS))
        return 1

    print("[OK] Credenciais encontradas: " + str(CREDS))

    creds = None

    if TOKEN.exists():
        print("[OK] Token encontrado: " + str(TOKEN))
        try:
            with open(TOKEN, "rb") as f:
                creds = pickle.load(f)
        except Exception as e:
            print("[ERRO] Falha ao ler token.pickle: " + str(e))
            return 1
    else:
        print("[AVISO] token.pickle ausente. Navegador sera aberto para autenticacao.")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                print("[OK] Token renovado com sucesso.")
            except Exception as e:
                print("[ERRO] Falha ao renovar token: " + str(e))
                print("[INFO] Apague token.pickle e execute novamente para reautenticar.")
                return 1
        else:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(str(CREDS), SCOPES)
                creds = flow.run_local_server(port=0)

                with open(TOKEN, "wb") as f:
                    pickle.dump(creds, f)

                print("[OK] Token criado com sucesso.")
            except Exception as e:
                print("[ERRO] Falha no fluxo OAuth: " + str(e))
                traceback.print_exc()
                return 1

    try:
        service = build("drive", "v3", credentials=creds)
    except Exception as e:
        print("[ERRO] Falha ao criar cliente Drive: " + str(e))
        traceback.print_exc()
        return 1

    print("[INFO] Testando acesso a pasta do Drive...")

    try:
        folder = service.files().get(
            fileId=FOLDER_ID,
            fields="id, name, capabilities"
        ).execute()

        print("[OK] Pasta acessivel: " + str(folder.get("name")))
    except HttpError as e:
        print("[ERRO] Falha ao acessar pasta do Drive.")
        print("[ERRO] Detalhes: " + str(e))
        print("[INFO] Verifique se a conta autenticada tem acesso a pasta:")
        print("https://drive.google.com/drive/folders/" + FOLDER_ID)
        return 1
    except Exception as e:
        print("[ERRO] Erro inesperado ao acessar pasta: " + str(e))
        traceback.print_exc()
        return 1

    try:
        TEST_FILE.write_text("teste upload cpfani\n", encoding="ascii")
    except Exception as e:
        print("[ERRO] Falha ao criar arquivo de teste local: " + str(e))
        return 1

    print("[INFO] Enviando arquivo de teste para o Drive...")

    try:
        media = MediaFileUpload(str(TEST_FILE), mimetype="text/plain")

        file_metadata = {
            "name": "cpfani_drive_upload_test.txt",
            "parents": [FOLDER_ID]
        }

        uploaded = service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, name, parents"
        ).execute()

        file_id = uploaded.get("id")
        print("[OK] Upload concluido com sucesso.")
        print("[OK] Arquivo ID: " + str(file_id))

        try:
            service.files().delete(fileId=file_id).execute()
            print("[OK] Arquivo de teste removido do Drive.")
        except Exception as e:
            print("[AVISO] Upload OK, mas falha ao remover arquivo de teste: " + str(e))

        return 0

    except HttpError as e:
        print("[ERRO] Falha no upload para o Drive.")
        print("[ERRO] Detalhes: " + str(e))

        if "insufficientPermissions" in str(e):
            print("[CAUSA PROVAVEL] Escopo OAuth insuficiente ou pasta sem permissao.")
            print("[ACAO] Apague token.pickle, use escopo drive completo e reautentique.")

        return 1

    except Exception as e:
        print("[ERRO] Falha inesperada no upload: " + str(e))
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
'@

Set-Content -Path .\drive_upload_test.py -Value $py -Encoding ASCII
python .\drive_upload_test.py