$code = @'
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
except ImportError:
    print("[ERRO] Bibliotecas Google nao instaladas.")
    print("Instale com:")
    print("pip install google-api-python-client google-auth-oauthlib google-auth-httplib2")
    sys.exit(1)

SCOPES = ["https://www.googleapis.com/auth/drive"]
FOLDER_ID = "1EldWrM7U2tP4SPoGczMJyNdIIIcCsX3d"

BASE = Path(__file__).parent
CREDS = BASE / "credentials" / "oauth2_credentials.json"
TOKEN = BASE / "credentials" / "token.pickle"
TEST_FILE = BASE / "drive_upload_test.txt"


def main():
    print("[INFO] Validando credenciais...")

    if not CREDS.exists():
        print(f"[ERRO] Arquivo nao encontrado: {CREDS}")
        return 1

    print(f"[OK] Credenciais encontradas: {CREDS}")

    if TOKEN.exists():
        print(f"[OK] Token encontrado: {TOKEN}")
    else:
        print("[AVISO] token.pickle ausente. O navegador sera aberto para autenticacao.")

    creds = None

    if TOKEN.exists():
        try:
            with open(TOKEN, "rb") as f:
                creds = pickle.load(f)
        except Exception as e:
            print(f"[ERRO] Falha ao ler token.pickle: {e}")
            return 1

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                print("[OK] Token renovado com sucesso.")
            except Exception as e:
                print(f"[ERRO] Falha ao renovar token: {e}")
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
                print(f"[ERRO] Falha no fluxo OAuth: {e}")
                return 1

    try:
        service = build("drive", "v3", credentials=creds)
    except Exception as e:
        print(f"[ERRO] Falha ao criar cliente Drive: {e}")
        return 1

    print("[INFO] Testando acesso a pasta do Drive...")
    try:
        folder = service.files().get(
            fileId=FOLDER_ID,
            fields="id, name, capabilities"
        ).execute()

        print(f"[OK] Pasta acessivel: {folder.get('name')}")
        print(f"[INFO] Capacidades: {folder.get('capabilities', {})}")
    except HttpError as e:
        print("[ERRO] Falha ao acessar pasta do Drive.")
        print(f"[ERRO] Detalhes: {e}")
        print("[INFO] Verifique se a conta autenticada tem acesso a pasta:")
        print(f"https://drive.google.com/drive/folders/{FOLDER_ID}")
        return 1
    except Exception as e:
        print(f"[ERRO] Erro inesperado ao acessar pasta: {e}")
        traceback.print_exc()
        return 1

    try:
        TEST_FILE.write_text("teste upload cpfani\n", encoding="ascii")
    except Exception as e:
        print(f"[ERRO] Falha ao criar arquivo de teste local: {e}")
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
        print(f"[OK] Upload concluido com sucesso.")
        print(f"[OK] Arquivo ID: {file_id}")

        try:
            service.files().delete(fileId=file_id).execute()
            print("[OK] Arquivo de teste removido do Drive.")
        except Exception as e:
            print(f"[AVISO] Upload OK, mas falha ao remover arquivo de teste: {e}")

        return 0

    except HttpError as e:
        print("[ERRO] Falha no upload para o Drive.")
        print(f"[ERRO] Detalhes: {e}")

        if "insufficientPermissions" in str(e):
            print("[CAUSA PROVAVEL] Escopo OAuth insuficiente ou pasta sem permissao.")
            print("[ACAO] Apague token.pickle, use escopo 'https://www.googleapis.com/auth/drive' e reautentique.")

        return 1

    except Exception as e:
        print(f"[ERRO] Falha inesperada no upload: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
'@

Set-Content -Path "drive_upload_test.py" -Value $code -Encoding ASCII