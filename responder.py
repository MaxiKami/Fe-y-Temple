#!/usr/bin/env python3
"""Responde solo los comentarios simples del canal ("amén", "gracias", nombres para orar)
con frases variadas. Los comentarios delicados (enfermedad, duelo, crisis), las preguntas
y los textos largos NO se responden con plantilla: se dejan para responderlos en persona.

Uso:
  python responder.py            # responde (máximo por ejecución en config.json)
  python responder.py --prueba   # solo muestra qué respondería, sin publicar nada
"""
import argparse
import datetime as dt
import json
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

ESTADO = RAIZ / "respondidos.json"   # IDs de comentarios ya respondidos (nunca el texto de las personas)

DELICADO = [
    "enferm", "cancer", "hospital", "clinica", "uci", "cirugia", "operacion", "diagnostic", "tumor",
    "murio", "fallecio", "muerte", "muerto", "duelo", "perdi a", "partio", "velorio",
    "depresion", "deprimid", "suicid", "quiero morir", "no quiero vivir", "ansiedad", "panico",
    "divorcio", "me dejo", "infiel", "abuso", "violencia", "amenaz", "golpe", "adiccion", "droga", "alcohol",
    "deuda", "desemple", "sin trabajo", "embargo", "desalojo",
    "ayuda", "ayudame", "auxilio", "oren por", "ora por", "oracion por", "pido oracion", "necesito",
    "dolor", "sufr", "llor", "solo y", "sola y", "me siento", "no puedo", "por favor",
]
AMEN = ["amen", "aleluya", "gloria a dios", "asi sea", "en el nombre de jesus", "dios es fiel",
        "dios guia mis pasos", "dios proveera", "dios esta cerca", "confio", "lo recibo", "recibo",
        "bendito", "alabado", "gloria al senor", "dios es bueno", "asi es", "dios te bendiga",
        "dios los bendiga", "dios me bendiga", "dios bendiga", "bendiga", "cristo vive", "dios vive",
        "jesus te amo", "te amo senor", "te amo dios", "gracias senor", "gracias dios", "gracias jesus",
        "gracias padre", "en el nombre de jesus", "🙏", "🙌", "✝"]
GRACIAS = ["gracias", "hermos", "bell", "precios", "lo necesitaba", "me llego", "justo lo que",
           "bendicion", "excelente", "que lindo", "lindo", "edifica", "me encanta", "me gusto",
           "palabra", "buenisim", "bendicion", "maravillos", "poderos", "precioso", "muy bueno",
           "muy buena", "que bonito", "bonit", "toco mi corazon", "me toco", "me hablo", "me ayudo",
           "me encanto", "inspirador", "edificante", "hermosa", "linda", "tal cual", "cierto",
           "❤", "♥", "😍", "🥰", "💖", "💕", "💗", "😇", "👏", "🔥", "✨"]

RESPUESTAS = {
    "amen": [
        "¡Amén! 🙏 Que Dios te bendiga hoy y siempre.",
        "Amén 🙏 El Señor es fiel y no te suelta de su mano.",
        "¡Amén y amén! 🙌 Que su paz llene tu corazón hoy.",
        "Amén 🙏 Recíbelo con fe: Dios está obrando en tu vida.",
        "¡Gloria a Dios! 🙏 Gracias por orar con nosotros.",
        "Amén 🙏 Que esta palabra te acompañe todo el día.",
        "Así sea 🙏 Dios tiene cuidado de ti en cada detalle.",
        "¡Amén! ✨ Seguimos creyendo juntos en su fidelidad.",
    ],
    "gracias": [
        "Gracias a ti por estar aquí 🙏 Dios sabe exactamente lo que necesitas escuchar.",
        "¡Qué bendición que te haya llegado! 🙏 Compártelo con alguien que lo necesite.",
        "Gracias por tus palabras 🙏 Toda la gloria es para Dios.",
        "Nos alegra mucho 🙏 Que Dios siga hablando a tu corazón cada día.",
        "Gracias por ser parte de esta familia de fe 🙏 Dios te bendiga.",
        "¡Bendiciones! 🙏 Aquí cada día hay una palabra de esperanza para ti.",
        "Gracias 🙏 Que la paz del Señor te acompañe hoy.",
        "Toda la gloria a Dios 🙏 Gracias por acompañarnos.",
    ],
    "nombres": [
        "Nos unimos en oración por {t} 🙏 Que el Señor los cubra con su amor y su paz.",
        "Oramos por {t} 🙏 Que Dios los guarde, los guíe y los llene de su presencia.",
        "Presentamos a {t} delante del Señor 🙏 Que su gracia los acompañe siempre.",
        "Amén 🙏 Oramos por {t}: que Dios los proteja y los bendiga en todo.",
    ],
}


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def limpiar_html(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return (s.replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
             .replace("&lt;", "<").replace("&gt;", ">")).strip()


def _hay(t, claves, completa=False):
    for k in claves:
        if k[:1].isalpha():
            if re.search(r"\b" + re.escape(k) + (r"\b" if completa else ""), t):
                return True
        elif k in t:
            return True
    return False


def _nombres(texto):
    return [w for w in re.split(r"\s*,\s*|\s+y\s+|\s+", texto.strip().strip(".!🙏 ")) if w]


def clasificar(texto, pide_nombres=False):
    """Devuelve 'amen', 'gracias', 'nombres' o None (no responder con plantilla)."""
    t = norm(texto)
    palabras = re.findall(r"[a-zñ]+", t)
    if "http" in t or "www." in t or "@" in texto:
        return None
    if "?" in texto or "¿" in texto:
        return None                      # preguntas: mejor en persona
    if len(palabras) > 25:
        return None                      # textos largos: suelen ser testimonios o pedidos
    if _hay(t, DELICADO):
        return None                      # situaciones delicadas: nunca con plantilla
    if _hay(t, AMEN, completa=True):
        return "amen"
    if _hay(t, GRACIAS):
        return "gracias"
    if pide_nombres:
        nombres = _nombres(texto)
        if 1 <= len(nombres) <= 6 and all(w[:1].isupper() and w.isalpha() for w in nombres):
            return "nombres"
    return None


def nombres_de(texto):
    partes = _nombres(texto)
    if len(partes) > 1:
        return ", ".join(partes[:-1]) + " y " + partes[-1]
    return partes[0] if partes else texto


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prueba", action="store_true", help="no publicar, solo mostrar")
    args = ap.parse_args()

    import youtube
    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    maximo = cfg.get("respuestas_max_por_vez", 15)
    dias = cfg.get("respuestas_dias", 7)
    estado = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else []
    vistos = set(estado)

    # videos donde pedimos escribir nombres para orar por ellos
    largos = RAIZ / "historial_largos.json"
    pide_nombres = {h["video"] for h in (json.loads(largos.read_text(encoding="utf-8")) if largos.exists() else [])}

    yt = youtube.cliente()
    canal = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    limite = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)
    rng = random.Random()

    hilos, token = [], None
    while True:
        r = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=canal,
                                     maxResults=100, order="time", pageToken=token,
                                     textFormat="plainText").execute()
        fuera = False
        for h in r.get("items", []):
            fecha = h["snippet"]["topLevelComment"]["snippet"]["publishedAt"]
            if dt.datetime.fromisoformat(fecha.replace("Z", "+00:00")) < limite:
                fuera = True
                break
            hilos.append(h)
        token = r.get("nextPageToken")
        if fuera or not token or len(hilos) >= 1000:
            break

    # videos de oración (por el título): ahí la gente escribe nombres para que oremos por ellos
    ids = sorted({h["snippet"].get("videoId") for h in hilos if h["snippet"].get("videoId")})
    for k in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet", id=",".join(ids[k:k + 50])).execute().get("items", []):
            if "oracion" in norm(v["snippet"]["title"]):
                pide_nombres.add(v["id"])

    resp, omitidos, usadas = 0, 0, set()
    for h in reversed(hilos):          # del más antiguo al más reciente
        if resp >= maximo:
            break
        hid = h["id"]
        if hid in vistos:
            continue
        top = h["snippet"]["topLevelComment"]["snippet"]
        autor = top.get("authorChannelId", {}).get("value")
        ya_respondio = any(x["snippet"].get("authorChannelId", {}).get("value") == canal
                           for x in h.get("replies", {}).get("comments", []))
        if autor == canal or ya_respondio:
            continue
        texto = limpiar_html(top.get("textDisplay") or top.get("textOriginal", ""))
        tipo = clasificar(texto, h["snippet"].get("videoId") in pide_nombres)
        if not tipo:
            omitidos += 1   # no se marca: si mejoramos el programa, se vuelve a evaluar
            continue
        opciones = [x for x in RESPUESTAS[tipo] if x not in usadas] or RESPUESTAS[tipo]
        respuesta = rng.choice(opciones)
        usadas.add(respuesta)
        if tipo == "nombres":
            respuesta = respuesta.format(t=nombres_de(texto))
        print(f"[{tipo}] «{texto[:60]}» → {respuesta}")
        if not args.prueba:
            try:
                yt.comments().insert(part="snippet", body={
                    "snippet": {"parentId": hid, "textOriginal": respuesta}}).execute()
            except Exception as e:
                print(f"  aviso: no se pudo responder ({type(e).__name__}: {str(e)[:150]})")
                continue
            time.sleep(rng.uniform(8, 20))   # sin prisa, como una persona
        resp += 1
        vistos.add(hid)
        estado.append(hid)

    print(f"[comentarios] respondidos: {resp} · dejados para responder en persona: {omitidos}")
    if not args.prueba:
        ESTADO.write_text(json.dumps(estado[-3000:], indent=0) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
