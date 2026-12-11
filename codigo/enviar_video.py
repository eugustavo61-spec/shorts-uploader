"""Shorts Uploader - script completo de envio ao YouTube (YouTube Data API v3).

Ferramenta pessoal: envia um video ao canal do PROPRIO dono, como privado.
Unico endpoint usado: youtube.videos.insert (escopo youtube.upload).

1) Autorizacao (uma vez, no PC do dono):
       python enviar_video.py autorizar client_secret.json
   Abre a tela de consentimento do Google; imprime o refresh token,
   que o dono guarda como segredo criptografado no GitHub.

2) Envio (todo dia, no GitHub Actions):
       YT_CLIENT_ID=... YT_CLIENT_SECRET=... YT_REFRESH_TOKEN=... \
       python enviar_video.py enviar video.mp4 "Titulo" "Descricao"

Requisitos: pip install google-api-python-client google-auth google-auth-oauthlib
"""
import json
import os
import sys

ESCOPO = ["https://www.googleapis.com/auth/youtube.upload"]


def autorizar(client_secret: str) -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secret, ESCOPO)
    cred = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    info = json.load(open(client_secret, encoding="utf-8"))
    info = info.get("installed") or info.get("web")
    print("YT_CLIENT_ID     =", info["client_id"])
    print("YT_CLIENT_SECRET = (do arquivo client_secret.json)")
    print("YT_REFRESH_TOKEN =", cred.refresh_token)


def servico():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    cred = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=ESCOPO,
    )
    return build("youtube", "v3", credentials=cred, cache_discovery=False)


def enviar(video: str, titulo: str, descricao: str) -> str:
    from googleapiclient.http import MediaFileUpload

    corpo = {
        "snippet": {"title": titulo[:100], "description": f"{descricao}\n\n#shorts",
                    "categoryId": "24", "defaultLanguage": "pt-BR"},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(video, mimetype="video/mp4", chunksize=-1, resumable=True)
    req = servico().videos().insert(part="snippet,status", body=corpo, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    print("enviado: https://youtube.com/shorts/" + resp["id"])
    return resp["id"]


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "autorizar":
        autorizar(sys.argv[2])
    elif len(sys.argv) >= 5 and sys.argv[1] == "enviar":
        enviar(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
