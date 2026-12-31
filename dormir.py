#!/usr/bin/env python3
"""Fe y Temple: oración semanal para dormir (unos 30-35 minutos).
Oración guiada, versículos leídos con calma y pausas largas, bendición, y luego
música suave con la pantalla cada vez más oscura y algún versículo de vez en cuando.

Uso:
  python dormir.py                 # genera el video y la miniatura en salida/
  python dormir.py --subir         # genera y publica en YouTube
  python dormir.py --id dormir-proteccion
  python dormir.py --cola-min 1    # prueba rápida con solo 1 minuto de música al final
"""
import argparse
import datetime as dt
import json
import random
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import fondo as fondo_mod  # noqa: E402
import largo  # noqa: E402
import render  # noqa: E402
import voz  # noqa: E402
from referencias import hablada  # noqa: E402

DATOS = RAIZ if (RAIZ / "dormir.json").exists() else RAIZ / "data"
BANCO = DATOS / "dormir.json"
HISTORIAL = DATOS / "historial_dormir.json"
NOCHE = ["noche lavanda", "luna sobre el mar", "noche azul", "noche estrellada"]


def guion(o):
    """Devuelve (oración en formato de partes para los subtítulos, segmentos de voz, parte de cada segmento)."""
    partes = [{"tipo": "intro", "capitulo": "Introducción", "texto": o["intro"]},
              {"tipo": "oracion", "capitulo": "Oración", "texto": o["oracion"]}]
    for s in o["salmos"]:
        partes.append({"tipo": "lectura", "capitulo": f"{o['salmos_titulo']}: {s['referencia']}",
                       "referencia": s["referencia"], "texto": s["texto"]})
    partes.append({"tipo": "cierre", "capitulo": "Bendición final", "texto": o["bendicion"]})
    segs, idx = [], []
    for i, p in enumerate(partes):
        if p["tipo"] == "lectura":
            segs.append({"tipo": "referencia", "texto": hablada(p["referencia"]) + ".", "pausa": 0.9,
                         "ref": p["referencia"]})
            idx.append(i)
            segs.append({"tipo": "verso", "texto": p["texto"], "pausa": 6.5, "ref": p["referencia"]})
        else:
            segs.append({"tipo": p["tipo"], "texto": p["texto"], "pausa": 2.5})
        idx.append(i)
    return {"linea1": o["linea1"], "linea2": o["linea2"], "partes": partes}, segs, idx


def versos_en_la_musica(o, desde, hasta, destino: Path):
    """Durante la música final aparece, muy suave, un versículo cada 2 minutos y medio."""
    ev, t, k = [], desde + 40, 0
    e = render._esc
    while t + 20 < hasta - 30:
        s = o["salmos"][k % len(o["salmos"])]
        ev.append(f"Dialogue: 0,{render._t(t)},{render._t(t + 16)},Verso,,0,0,0,,"
                  r"{\pos(960,500)\alpha&H70&\fad(2500,2500)}" + e(s["texto"]))
        ev.append(f"Dialogue: 0,{render._t(t + 0.5)},{render._t(t + 16)},Cap,,0,0,0,,"
                  r"{\pos(960,300)\alpha&H80&\fad(2500,2500)}" + e(s["referencia"].upper()))
        t += 150
        k += 1
    with open(destino, "a", encoding="utf-8") as f:
        f.write("\n".join(ev) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--id")
    ap.add_argument("--cola-min", type=float, help="minutos de música al final (por defecto, config.json)")
    args = ap.parse_args()

    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    banco = largo.cargar(BANCO, [])
    historial = largo.cargar(HISTORIAL, [])
    ahora = dt.datetime.now(dt.timezone.utc)
    marca = ahora.strftime("%Y-%m-%d_%H%M")
    rng = random.Random(marca + (args.id or ""))
    o = largo.elegir(banco, historial, args.id)
    print(f"[guion] {o['linea1']} {o['linea2']}")
    o2, segs, idx = guion(o)
    cola = 60 * (args.cola_min if args.cola_min is not None else cfg.get("dormir_musica_min", 25))

    salida_dir = RAIZ / "salida"
    salida_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wav, dur, linea, motor = voz.narrar(segs, cfg, tmp, cfg.get("voz_velocidad_dormir", "-20%"))
        fin_voz = largo.TITULO_SEG + dur
        total = fin_voz + cola + largo.COLA_SEG
        minutos = round(total / 60)
        print(f"[voz] {motor}: {dur:.1f} s → video de {largo._mmss(total)}")

        ass = tmp / "subs.ass"
        render._asegurar_fuentes()
        capitulos = largo.subtitulos(o2, linea, segs, idx, total, ass)
        versos_en_la_musica(o, fin_voz, total, ass)

        evitar = [h.get("paleta") for h in historial[-2:]]
        opciones = [p for p in fondo_mod.PALETAS if p["nombre"] in NOCHE and p["nombre"] not in evitar]
        paleta = rng.choice(opciones or [p for p in fondo_mod.PALETAS if p["nombre"] in NOCHE])
        escenas = [fondo_mod.escena(tmp / f"esc{k}.png", rng, paleta=paleta, ancho=largo.W, alto=largo.H)["ruta"]
                   for k in range(4)]
        # para la música final, la misma noche pero más oscura
        oscura = tmp / "oscura.png"
        ImageEnhance.Brightness(Image.open(escenas[-1])).enhance(0.55).save(oscura)
        n = len(o2["partes"])
        primera_lectura = next(i for i, p in enumerate(o2["partes"]) if p["tipo"] == "lectura")
        cortes = [0.0, capitulos[1] - 0.4, capitulos[primera_lectura] - 0.4, capitulos[n - 1] - 0.4, fin_voz + 4]
        imagenes = escenas + [oscura]
        video = salida_dir / f"{marca}_{o['id']}.mp4"
        largo.componer(imagenes, cortes, wav, ass, total, cfg, video, rng)
        mini = largo.miniatura(o, paleta, rng, salida_dir / f"{marca}_{o['id']}.jpg", tmp)
        print(f"[video] {video} ({largo._mmss(total)})")

    caps = [(0, "Introducción"), (capitulos[1], "Oración"), (capitulos[primera_lectura], o["salmos_titulo"]),
            (capitulos[n - 1], "Bendición final"), (fin_voz + 4, "Música suave para dormir")]
    lineas = [o["resumen"], "", "🌙 Capítulos:"] + [f"{largo._mmss(t)} {nombre}" for t, nombre in caps]
    lineas += ["", "📜 Versículos:"] + [f"«{s['texto']}» — {s['referencia']} (NVI)" for s in o["salmos"]]
    lineas += ["", f"🙏 Guarda esta oración para escucharla cada noche y suscríbete a {cfg['canal']}: "
                   "una oración para dormir cada semana.", "",
               f"#oraciónparadormir #dormir #{o['tema'].replace(' ', '')} #oración #Dios #biblia #NVI", "",
               cfg["aviso_nvi"]]
    descripcion = "\n".join(lineas)
    titulo = o["titulo"].replace("{min}", str(minutos))
    etiquetas = [cfg["canal"], "oración para dormir", "oración de la noche", "dormir con Dios",
                 "salmos para dormir", "música cristiana para dormir", "oración", o["tema"],
                 "oración poderosa", "palabra de Dios", "biblia NVI", "fe", "Dios", "Jesús"]
    (salida_dir / f"{marca}_{o['id']}.txt").write_text(
        f"TÍTULO:\n{titulo}\n\nDESCRIPCIÓN:\n{descripcion}\n\nETIQUETAS:\n{', '.join(etiquetas)}\n",
        encoding="utf-8")

    if args.subir:
        import youtube
        vid = youtube.subir(video, titulo, descripcion, etiquetas, cfg, corto=False)
        youtube.miniatura(vid, mini)
        youtube.a_lista(vid, cfg.get("lista_dormir", "Oraciones para dormir | Fe y Temple"),
                        "Oraciones para dormir con la Palabra de Dios (NVI) y música suave. Una nueva cada semana.")
        if cfg.get("comentarios_dormir"):
            youtube.comentar(vid, rng.choice(cfg["comentarios_dormir"]))
        historial.append({"fecha": ahora.strftime("%Y-%m-%d %H:%M"), "id": o["id"], "video": vid,
                          "paleta": paleta["nombre"]})
        HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
