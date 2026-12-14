"""YouTube con la API oficial (gratuita). Usa credenciales OAuth guardadas como secretos:
YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.

Subir videos solo necesita el permiso youtube.upload. Las funciones extra (miniaturas,
listas de reproducción, comentarios y estadísticas) necesitan además youtube.force-ssl;
si el token todavía no lo tiene, se avisa en el registro y el video se publica igual."""
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

_yt = None


def cliente():
    global _yt
    if _yt is None:
        creds = Credentials(
            token=None,
            refresh_token=os.environ["YT_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["YT_CLIENT_ID"],
            client_secret=os.environ["YT_CLIENT_SECRET"],
            # sin scopes: se usan los permisos que tenga el token, sean cuales sean
        )
        _yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    return _yt


def _extra(nombre, fn):
    """Ejecuta una función opcional sin tumbar la publicación si falla."""
    try:
        return fn()
    except Exception as e:  # p. ej. el token aún no tiene el permiso youtube.force-ssl
        print(f"[youtube] aviso: no se pudo {nombre} ({type(e).__name__}: {str(e)[:200]})")
        return None


def subir(video, titulo, descripcion, etiquetas, cfg, corto=True):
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
    url = f"https://youtube.com/{'shorts/' if corto else 'watch?v='}{resp['id']}"
    print(f"[youtube] publicado: {url}")
    return resp["id"]


def miniatura(video_id, imagen):
    def fn():
        cliente().thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(imagen), mimetype="image/jpeg")).execute()
        print("[youtube] miniatura puesta")
    return _extra("poner la miniatura", fn)


def _lista_id(nombre, descripcion=""):
    yt = cliente()
    token = None
    while True:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=token).execute()
        for it in r.get("items", []):
            if it["snippet"]["title"].strip().lower() == nombre.strip().lower():
                return it["id"]
        token = r.get("nextPageToken")
        if not token:
            break
    nueva = yt.playlists().insert(part="snippet,status", body={
        "snippet": {"title": nombre[:150], "description": descripcion[:4900], "defaultLanguage": "es"},
        "status": {"privacyStatus": "public"},
    }).execute()
    print(f"[youtube] lista creada: {nombre}")
    return nueva["id"]


def a_lista(video_id, nombre, descripcion=""):
    def fn():
        lista = _lista_id(nombre, descripcion)
        cliente().playlistItems().insert(part="snippet", body={
            "snippet": {"playlistId": lista, "resourceId": {"kind": "youtube#video", "videoId": video_id}},
        }).execute()
        print(f"[youtube] agregado a la lista «{nombre}»")
    return _extra(f"agregar a la lista «{nombre}»", fn)


def comentar(video_id, texto):
    def fn():
        cliente().commentThreads().insert(part="snippet", body={
            "snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": texto}}},
        }).execute()
        print("[youtube] comentario publicado")
    return _extra("publicar el comentario", fn)


def estadisticas(ids):
    """Vistas, me gusta y comentarios de cada video (de a 50 por consulta)."""
    yt, res = cliente(), {}
    ids = [i for i in ids if i]
    for k in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,statistics", id=",".join(ids[k:k + 50])).execute()
        for it in r.get("items", []):
            s = it.get("statistics", {})
            res[it["id"]] = {"titulo": it["snippet"]["title"],
                             "vistas": int(s.get("viewCount", 0)),
                             "megusta": int(s.get("likeCount", 0)),
                             "comentarios": int(s.get("commentCount", 0))}
    return res


def canal():
    r = cliente().channels().list(part="statistics,snippet", mine=True).execute()
    it = r["items"][0]
    s = it["statistics"]
    return {"nombre": it["snippet"]["title"], "suscriptores": int(s.get("subscriberCount", 0)),
            "vistas": int(s.get("viewCount", 0)), "videos": int(s.get("videoCount", 0))}
