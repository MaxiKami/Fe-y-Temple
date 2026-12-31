#!/usr/bin/env python3
"""Fe y Temple — genera (y opcionalmente publica) el Short del día.

Uso:
  python generar.py                 # genera el video del día en salida/
  python generar.py --subir         # genera y publica en YouTube
  python generar.py --id jua-3-16   # fuerza un versículo concreto
"""
import argparse
import datetime as dt
import json
import random
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

import fondo as fondo_mod  # noqa: E402
import render  # noqa: E402
import voz  # noqa: E402
from referencias import hablada  # noqa: E402

# Funciona con carpetas (data/) o con los archivos sueltos en la raíz.
DATOS = RAIZ / "data" if (RAIZ / "data").is_dir() else RAIZ
HISTORIAL = DATOS / "historial.json"


def cargar(p, defecto):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defecto


def elegir(banco, historial, forzado, rng):
    if forzado:
        return next(e for e in banco if e["id"] == forzado)
    usados = {h["id"] for h in historial}
    libres = [e for e in banco if e["id"] not in usados]
    if libres:
        return libres[0]  # orden del banco = calendario editorial
    # banco agotado: reutiliza el que hace más tiempo que salió
    print("[aviso] Ya se usaron todos los versículos del banco. Agrega más en data/versiculos.json.")
    ultimo = {h["id"]: h["fecha"] for h in historial}
    return min(banco, key=lambda e: ultimo.get(e["id"], ""))


def oracion_reciente():
    """Enlace a la última oración larga o para dormir, para llevar a la gente de los Shorts a los videos largos."""
    ultimas = []
    for nombre, texto in (("historial_largos.json", "🎧 Escucha la oración completa"),
                          ("historial_dormir.json", "🌙 Oración para dormir")):
        for p in (RAIZ / nombre, RAIZ / "data" / nombre):
            if p.exists():
                h = json.loads(p.read_text(encoding="utf-8"))
                if h and h[-1].get("video"):
                    ultimas.append((h[-1]["fecha"], texto, h[-1]["video"]))
                break
    if not ultimas:
        return ""
    _, texto, vid = max(ultimas)
    return f"{texto}: https://youtu.be/{vid}\n\n"


def lista_para(tema, cfg):
    for nombre, temas in cfg.get("listas_shorts", {}).items():
        if tema.lower() in (t.lower() for t in temas):
            return nombre
    return cfg.get("lista_shorts_otros", "Reflexiones cristianas | Shorts")


def construir_textos(e, cfg, rng):
    cierre = rng.choice(cfg["cierres"])
    segmentos = [
        {"tipo": "gancho", "texto": e["gancho"], "pausa": 0.45},
        {"tipo": "referencia", "texto": hablada(e["referencia"]) + ".", "pausa": 0.3},
        {"tipo": "verso", "texto": e["texto"], "pausa": 0.7},
        {"tipo": "reflexion", "texto": e["reflexion"], "pausa": 0.45},
        {"tipo": "cierre", "texto": cierre, "pausa": 0.9},
    ]
    tags_tema = ["#" + e["tema"].replace(" ", "")]
    hashtags = " ".join(cfg["hashtags_fijos"] + tags_tema)
    titulo = e["titulo"]
    if "#shorts" not in titulo.lower():
        titulo = (titulo + " #shorts")[:100]
    descripcion = (
        f"{e['gancho']}\n\n"
        f"«{e['texto']}»\n— {e['referencia']} (NVI)\n\n"
        f"{e['reflexion']}\n\n"
        f"🙏 Escribe «amén» si recibes esta palabra y suscríbete a {cfg['canal']}: "
        f"una reflexión de fe cada día.\n\n"
        f"{oracion_reciente()}"
        f"{hashtags}\n\n{cfg['aviso_nvi']}"
    )
    etiquetas = [cfg["canal"], "frases cristianas", "reflexiones cristianas", "versículos bíblicos",
                 "biblia NVI", "palabra de Dios", "fe", "Dios", "Jesús", "devocional", "motivación cristiana",
                 e["referencia"], e["tema"]]
    return segmentos, titulo, descripcion, etiquetas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subir", action="store_true", help="publicar en YouTube")
    ap.add_argument("--id", help="id del versículo a usar")
    ap.add_argument("--no-historial", action="store_true", help="no registrar en el historial")
    ap.add_argument("--si-falta", type=float, metavar="HORAS",
                    help="no hacer nada si ya se publicó un Short en las últimas HORAS (horarios de respaldo)")
    args = ap.parse_args()

    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    banco = json.loads((DATOS / "versiculos.json").read_text(encoding="utf-8"))
    historial = cargar(HISTORIAL, [])
    ahora = dt.datetime.now(dt.timezone.utc)
    marca = ahora.strftime("%Y-%m-%d_%H%M")
    rng = random.Random(marca + (args.id or ""))

    if args.si_falta and historial:
        ultimo = dt.datetime.strptime(historial[-1]["fecha"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
        if ahora - ultimo < dt.timedelta(hours=args.si_falta):
            print(f"[respaldo] Ya se publicó un Short a las {historial[-1]['fecha']} UTC; no hace falta otro.")
            return

    e = elegir(banco, historial, args.id, rng)
    print(f"[guion] {e['referencia']} — {e['tema']}")
    segmentos, titulo, descripcion, etiquetas = construir_textos(e, cfg, rng)

    salida_dir = RAIZ / "salida"
    salida_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # si el Short pasa del máximo, se acelera un poco la voz y se vuelve a intentar
        base = int(cfg["voz_velocidad"].replace("%", ""))
        velocidades = [f"{base + d:+d}%" for d in (0, 6, 12, 18, 24)]
        for vel in velocidades:
            wav, dur, linea, motor = voz.narrar(segmentos, cfg, tmp, vel)
            print(f"[voz] {motor} a {vel}: {dur:.1f} s")
            if dur <= cfg["duracion_maxima_seg"]:
                break
        else:
            raise SystemExit("El texto es demasiado largo para un Short; acórtalo en el banco.")

        # el color rota: nunca repite ninguna de las paletas de los últimos 4 Shorts
        recientes = [h.get("paleta") for h in historial[-4:] if h.get("paleta")]
        fondo = fondo_mod.obtener(cfg, tmp, rng, evitar=recientes)
        ass = tmp / "subs.ass"
        render.subtitulos(linea, e["referencia"], dur, render.ruta_logo(cfg) is not None, ass)
        video = salida_dir / f"{marca}_{e['id']}.mp4"
        render.componer(fondo, wav, ass, dur, cfg, video, rng)
        print(f"[video] {video} ({dur:.1f} s)")
        if fondo.get("credito"):
            descripcion += f"\n\nVideo de fondo: {fondo['credito']}"

    (salida_dir / f"{marca}_{e['id']}.txt").write_text(
        f"TÍTULO:\n{titulo}\n\nDESCRIPCIÓN:\n{descripcion}\n\nETIQUETAS:\n{', '.join(etiquetas)}\n", encoding="utf-8")

    video_id = None
    if args.subir:
        import youtube
        video_id = youtube.subir(video, titulo, descripcion, etiquetas, cfg)
        youtube.a_lista(video_id, lista_para(e["tema"], cfg))
        if cfg.get("comentarios_shorts"):
            youtube.comentar(video_id, rng.choice(cfg["comentarios_shorts"]))

    if args.subir and not args.no_historial:
        historial.append({"fecha": ahora.strftime("%Y-%m-%d %H:%M"), "id": e["id"], "video": video_id,
                          "paleta": fondo.get("paleta")})
        HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
