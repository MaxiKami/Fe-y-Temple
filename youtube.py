"""Subida a YouTube con la API oficial (gratuita). Usa credenciales OAuth guardadas
como secretos: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN."""
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def cliente():
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def subir(video, titulo, descripcion, etiquetas, cfg):
    yt = cliente()
    cuerpo = {
        "snippet": {
            "title": titulo[:100],
            "description": descripcion[:4900],
            "tags": etiquetas[:30],
            "categoryId": cfg.get("youtube_categoria", "22"),
            "defaultLanguage": "es",
            "defaultAudioLanguage": "es",
        },
        "status": {
            "privacyStatus": cfg.get("youtube_privacidad", "public"),
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=cuerpo, media_body=media)
    resp = None
    while resp is None:
        estado, resp = req.next_chunk()
        if estado:
            print(f"[youtube] subiendo… {int(estado.progress() * 100)}%")
    print(f"[youtube] publicado: https://youtube.com/shorts/{resp['id']}")
    return resp["id"]
