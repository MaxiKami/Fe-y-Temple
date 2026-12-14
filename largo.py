#!/usr/bin/env python3
"""Fe y Temple: video largo semanal «Oración para…» (horizontal, de 5 a 8 minutos),
con miniatura automática, capítulos, lista de reproducción y comentario.

Uso:
  python largo.py                  # genera el video y la miniatura en salida/
  python largo.py --subir          # genera y publica en YouTube
  python largo.py --id sanidad     # fuerza una oración concreta del banco
"""
import argparse
import datetime as dt
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import fondo as fondo_mod  # noqa: E402
import render  # noqa: E402
import voz  # noqa: E402
from referencias import hablada  # noqa: E402

# los datos pueden estar sueltos en la raíz o dentro de data/
DATOS = RAIZ if (RAIZ / "oraciones.json").exists() else RAIZ / "data"
BANCO = DATOS / "oraciones.json"
HISTORIAL = DATOS / "historial_largos.json"
W, H = 1920, 1080
TITULO_SEG = 5.0     # segundos de portada antes de que empiece la voz
COLA_SEG = 7.0       # segundos de despedida al final
XF = 1.5             # duración del fundido entre escenas

ORO, CREMA, BLANCO, _c = render.ORO, render.CREMA, render.BLANCO, render._c

CABECERA = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T1,Anton,92,{BLANCO},{BLANCO},&H00000000,&H96000000,0,0,0,0,100,100,6,0,1,4,4,5,80,80,0,1
Style: T2,Anton,210,{BLANCO},{BLANCO},&H00000000,&H96000000,0,0,0,0,100,100,2,0,1,6,6,5,60,60,0,1
Style: Texto,Playfair Display SemiBold,72,{CREMA},{CREMA},&H00101010,&H96000000,0,0,0,0,100,100,0,0,1,5,4,5,140,140,0,1
Style: Verso,Playfair Display SemiBold,76,{CREMA},{CREMA},&H00101010,&H96000000,0,1,0,0,100,100,0,0,1,5,4,5,140,140,0,1
Style: Ref,Cinzel,74,{ORO},{ORO},&H00000000,&H96000000,1,0,0,0,100,100,4,0,1,4,3,5,80,80,0,1
Style: Cap,Cinzel,40,{ORO},{ORO},&H00000000,&H96000000,1,0,0,0,100,100,5,0,1,3,2,5,80,80,0,1
Style: Fin,Cinzel,58,{BLANCO},{BLANCO},&H00000000,&H96000000,1,0,0,0,100,100,6,0,1,3,3,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def cargar(p, defecto):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defecto


def elegir(banco, historial, forzado):
    if forzado:
        return next(o for o in banco if o["id"] == forzado)
    usados = {h["id"] for h in historial}
    libres = [o for o in banco if o["id"] not in usados]
    if libres:
        return libres[0]
    print("[aviso] Ya se usaron todas las oraciones del banco. Agrega más en oraciones.json.")
    ultimo = {h["id"]: h["fecha"] for h in historial}
    return min(banco, key=lambda o: ultimo.get(o["id"], ""))


def segmentos_de(o):
    """Convierte las partes de la oración en segmentos de voz. Devuelve (segmentos, parte_de_cada_segmento)."""
    segs, idx = [], []
    for i, p in enumerate(o["partes"]):
        if p["tipo"] == "lectura":
            segs.append({"tipo": "referencia", "texto": f"La palabra de Dios dice en {hablada(p['referencia'])}.",
                         "pausa": 0.6, "ref": p["referencia"]})
            idx.append(i)
            segs.append({"tipo": "verso", "texto": p["texto"], "pausa": 1.6, "ref": p["referencia"]})
        else:
            segs.append({"tipo": p["tipo"], "texto": p["texto"], "pausa": 1.4})
        idx.append(i)
    return segs, idx


def subtitulos(o, linea, segs, idx, total, destino: Path):
    ev = []

    def add(ini, fin, estilo, texto):
        ev.append(f"Dialogue: 0,{render._t(ini)},{render._t(fin)},{estilo},,0,0,0,,{texto}")

    e = render._esc
    # portada
    add(0.2, TITULO_SEG - 0.2, "T1", r"{\pos(960,430)\fad(500,400)}" + e(o["linea1"]))
    add(0.4, TITULO_SEG - 0.2, "T2", r"{\pos(960,600)\fad(600,400)\t(0,4000,\fscx104\fscy104)}" + e(o["linea2"]))

    # etiqueta del capítulo arriba, durante cada parte
    inicios = {}
    for s, i in zip(linea, idx):
        inicios.setdefault(i, [s["inicio"], s["fin"]])
        inicios[i][1] = s["fin"]
    for i, (a, b) in inicios.items():
        cap = o["partes"][i]["capitulo"].split(":")[0].upper()
        add(a + TITULO_SEG, b + TITULO_SEG + 0.8, "Cap", r"{\pos(960,215)\fad(400,400)}" + e(cap))

    for s, seg in zip(linea, segs):
        a, b = s["inicio"] + TITULO_SEG, s["fin"] + TITULO_SEG
        if s["tipo"] == "referencia":
            ref = e(seg["ref"].upper())
            add(a - 0.1, b + 0.5, "Ref", r"{\pos(960,460)\fad(300,250)}" + ref +
                r"\N{\fs38\b0\c" + _c(CREMA) + r"}Nueva Versión Internacional")
            continue
        es_verso = s["tipo"] == "verso"
        if es_verso:
            add(a, b + 1.2, "Cap", r"{\pos(960,290)\fs46\fad(300,300)}" + e(seg["ref"].upper()) + " · NVI")
        pals = render.alinear(s["texto"], [{**p, "inicio": p["inicio"] + TITULO_SEG, "fin": p["fin"] + TITULO_SEG}
                                           for p in s["palabras"]])
        grupos = render.trozos(pals, 7, 40)
        for gi, g in enumerate(grupos):
            fin_grupo = g[-1]["fin"]
            if gi + 1 < len(grupos):
                sig = grupos[gi + 1][0]["inicio"]
                fin_grupo = sig if sig - fin_grupo < 1.8 else fin_grupo + 0.5
            else:
                fin_grupo = b + 0.6
            for wi, w in enumerate(g):
                ini = w["inicio"]
                fin = g[wi + 1]["inicio"] if wi + 1 < len(g) else fin_grupo
                partes = [(r"{\c" + _c(ORO) + "}" + e(x["texto"]) + r"{\r}") if k == wi else e(x["texto"])
                          for k, x in enumerate(g)]
                pre = r"{\pos(960,480)" + (r"\fad(150,0)" if wi == 0 else "") + "}"
                add(ini, max(fin, ini + 0.05), "Verso" if es_verso else "Texto", pre + " ".join(partes))

    # despedida
    add(total - COLA_SEG + 0.3, total, "Fin", r"{\pos(960,560)\fad(600,0)}SUSCRÍBETE" +
        r"\N{\fs40\b0\c" + _c(CREMA) + r"}Una oración nueva cada semana")
    destino.write_text(CABECERA + "\n".join(ev) + "\n", encoding="utf-8")
    return {i: a + TITULO_SEG for i, (a, b) in inicios.items()}


def miniatura(o, paleta, rng, destino: Path, tmp: Path):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    base = tmp / "mini_fondo.png"
    fondo_mod.escena(base, rng, paleta=paleta, ancho=1280, alto=720)
    img = Image.open(base).convert("RGBA")
    # oscurece la parte de arriba para que el texto se lea bien
    som = Image.new("L", (1, 720))
    for y in range(720):
        som.putpixel((0, y), int(150 * max(0.0, 1 - y / 520) ** 1.2))
    capa = Image.new("RGBA", (1280, 720), (10, 8, 20, 0))
    capa.putalpha(som.resize((1280, 720)))
    img = Image.alpha_composite(img, capa)

    anton = str(next(render.FUENTES.glob("Anton*.ttf")))

    def ajustar(texto, alto_max, ancho_max):
        t = alto_max
        while t > 40:
            f = ImageFont.truetype(anton, t)
            x0, y0, x1, y1 = f.getbbox(texto)
            if x1 - x0 <= ancho_max:
                return f
            t -= 4
        return ImageFont.truetype(anton, 40)

    f1 = ajustar(o["linea1"], 96, 900)
    f2 = ajustar(o["linea2"], 250, 1210)
    textos = [(o["linea1"], f1, 70), (o["linea2"], f2, 70 + f1.size + 10)]
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for t, f, y in textos:
        ds.text((640 + 6, y + 8), t, font=f, fill=(0, 0, 0, 210), anchor="ma")
    img = Image.alpha_composite(img, sombra.filter(ImageFilter.GaussianBlur(9)))
    d = ImageDraw.Draw(img)
    for t, f, y in textos:
        d.text((640, y), t, font=f, fill=(255, 255, 255, 255), anchor="ma",
               stroke_width=3, stroke_fill=(20, 15, 30, 255))
    img.convert("RGB").save(destino, quality=92)
    return destino


def componer(imagenes, cortes, voz_wav, ass, total, cfg, salida: Path, rng):
    """imagenes[k] se ve desde cortes[k] (cortes[0] = 0) con fundidos entre escenas."""
    render._asegurar_fuentes()
    n = len(imagenes)
    offs = [max(c - XF / 2, 0.1) for c in cortes[1:]]
    entradas, filtros = [], []
    for k, im in enumerate(imagenes):
        ini = 0 if k == 0 else offs[k - 1]
        fin = offs[k] + XF if k < n - 1 else total
        entradas += ["-loop", "1", "-framerate", "30", "-t", f"{fin - ini:.2f}", "-i", str(im)]
        filtros.append(f"[{k}:v]format=yuv420p,setsar=1,eq=brightness=-0.07:saturation=0.95[i{k}]")
    actual = "i0"
    for k in range(1, n):
        filtros.append(f"[{actual}][i{k}]xfade=transition=fade:duration={XF}:offset={offs[k - 1]:.2f}[x{k}]")
        actual = f"x{k}"
    idx = n
    logo = render.ruta_logo(cfg)
    if logo:
        entradas += ["-i", str(logo)]
        filtros.append(f"[{idx}:v]scale=400:-1,format=rgba[lg]")
        filtros.append(f"[{actual}][lg]overlay=(W-w)/2:48[conlogo]")
        actual = "conlogo"
        idx += 1
    ass_esc = str(ass).replace(":", r"\:")
    filtros.append(f"[{actual}]subtitles='{ass_esc}':fontsdir='{render.FUENTES}',"
                   f"fade=t=in:st=0:d=0.8,fade=t=out:st={total - 1.2:.2f}:d=1.2,format=yuv420p[v]")
    entradas += ["-i", str(voz_wav)]
    i_voz = idx
    idx += 1
    retraso = int(TITULO_SEG * 1000)
    mus, mus_filtro = render._musica(cfg, rng)
    if mus:
        entradas += mus
        filtros.append(f"[{idx}:a]" + (mus_filtro + "," if mus_filtro else "") +
                       f"volume={cfg.get('musica_volumen', 0.13)},afade=t=in:d=3,"
                       f"afade=t=out:st={total - 4:.2f}:d=4[m]")
        filtros.append(f"[{i_voz}:a]adelay={retraso}:all=1,apad[vz]")
        filtros.append("[vz][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        filtros.append(f"[{i_voz}:a]adelay={retraso}:all=1,apad[a]")
    cmd = ["ffmpeg", "-y", *entradas, "-filter_complex", ";".join(filtros),
           "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
           "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "21", "-r", "30",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
           "-movflags", "+faststart", str(salida)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise RuntimeError("ffmpeg falló al componer el video largo")
    return salida


def _mmss(s):
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


def descripcion_de(o, capitulos, cfg):
    lineas = [o["resumen"], "", "📖 Capítulos:"]
    previo = -99
    for i, t in sorted(capitulos.items(), key=lambda x: x[1]):
        t = 0 if i == 0 else t
        if t - previo < 10:   # YouTube pide capítulos de al menos 10 segundos
            continue
        lineas.append(f"{_mmss(t)} {o['partes'][i]['capitulo']}")
        previo = t
    lecturas = [f"«{p['texto']}» — {p['referencia']} (NVI)" for p in o["partes"] if p["tipo"] == "lectura"]
    lineas += ["", "📜 Lecturas:"] + lecturas
    lineas += ["", f"🙏 Deja tu petición de oración en los comentarios y suscríbete a {cfg['canal']}: "
                   "una oración nueva cada semana y una palabra de fe cada día.", "",
               f"#oración #oraciónpoderosa #{o['tema'].replace(' ', '')} #Dios #biblia #NVI #fe", "",
               cfg["aviso_nvi"]]
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--id")
    args = ap.parse_args()

    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    banco = cargar(BANCO, [])
    historial = cargar(HISTORIAL, [])
    ahora = dt.datetime.now(dt.timezone.utc)
    marca = ahora.strftime("%Y-%m-%d_%H%M")
    rng = random.Random(marca + (args.id or ""))
    o = elegir(banco, historial, args.id)
    print(f"[guion] Oración: {o['linea1']} {o['linea2']}")

    segs, idx = segmentos_de(o)
    salida_dir = RAIZ / "salida"
    salida_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wav, dur, linea, motor = voz.narrar(segs, cfg, tmp, cfg.get("voz_velocidad_largos", cfg["voz_velocidad"]))
        total = TITULO_SEG + dur + COLA_SEG
        print(f"[voz] {motor}: {dur:.1f} s → video de {_mmss(total)}")

        ass = tmp / "subs.ass"
        render._asegurar_fuentes()
        capitulos = subtitulos(o, linea, segs, idx, total, ass)

        # una escena por parte, todas de la misma paleta
        paleta = fondo_mod.elegir_paleta(rng, [h.get("paleta") for h in historial[-3:]])
        n_partes = len(o["partes"])
        imagenes = [fondo_mod.escena(tmp / f"esc{k}.png", rng, paleta=paleta, ancho=W, alto=H)["ruta"]
                    for k in range(n_partes)]
        cortes = [0.0] + [capitulos[i] - 0.4 for i in range(1, n_partes)]
        video = salida_dir / f"{marca}_oracion_{o['id']}.mp4"
        componer(imagenes, cortes, wav, ass, total, cfg, video, rng)
        mini = miniatura(o, paleta, rng, salida_dir / f"{marca}_oracion_{o['id']}.jpg", tmp)
        print(f"[video] {video} ({_mmss(total)})")

    descripcion = descripcion_de(o, capitulos, cfg)
    etiquetas = [cfg["canal"], "oración", "oración poderosa", f"{o['linea1'].lower()} {o['linea2'].lower()}",
                 o["tema"], "oración cristiana", "oraciones", "palabra de Dios", "biblia NVI", "fe", "Dios",
                 "Jesús", "devocional", "reflexión cristiana"]
    (salida_dir / f"{marca}_oracion_{o['id']}.txt").write_text(
        f"TÍTULO:\n{o['titulo']}\n\nDESCRIPCIÓN:\n{descripcion}\n\nETIQUETAS:\n{', '.join(etiquetas)}\n",
        encoding="utf-8")

    if args.subir:
        import youtube
        vid = youtube.subir(video, o["titulo"], descripcion, etiquetas, cfg, corto=False)
        youtube.miniatura(vid, mini)
        youtube.a_lista(vid, cfg.get("lista_oraciones", "Oraciones | Fe y Temple"),
                        "Oraciones guiadas con la Palabra de Dios (NVI). Una oración nueva cada semana.")
        if cfg.get("comentarios_largos"):
            youtube.comentar(vid, rng.choice(cfg["comentarios_largos"]))
        historial.append({"fecha": ahora.strftime("%Y-%m-%d %H:%M"), "id": o["id"], "video": vid,
                          "paleta": paleta["nombre"]})
        HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
