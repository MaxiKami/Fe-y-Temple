"""Subtítulos animados (ASS) y composición final del Short con ffmpeg."""
import glob
import random
import re
import subprocess
import unicodedata
from pathlib import Path

# Funciona con carpetas (src/, assets/…) o con todos los archivos sueltos en la raíz.
RAIZ = Path(__file__).resolve().parent
if not (RAIZ / "config.json").exists():
    RAIZ = RAIZ.parent
FUENTES = RAIZ / "assets" / "fuentes" if (RAIZ / "assets" / "fuentes").is_dir() else RAIZ
ANTON_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf"


def _asegurar_fuentes():
    """Descarga la letra Anton (gratuita, licencia OFL) si no está en el repositorio."""
    if not list(FUENTES.glob("Anton*.ttf")):
        try:
            import requests
            r = requests.get(ANTON_URL, timeout=60)
            r.raise_for_status()
            (FUENTES / "Anton.ttf").write_bytes(r.content)
        except Exception as e:
            print(f"[fuentes] no se pudo descargar Anton ({e})")


def ruta_logo(cfg):
    for p in (RAIZ / cfg.get("logo", "assets/logo.png"), RAIZ / "logo.png"):
        if p.is_file():
            return p
    return None

ORO = "&H004CC8F5"      # #F5C84C
CREMA = "&H00D6F3FF"    # #FFF3D6
BLANCO = "&H00FFFFFF"


def _c(color):  # color de estilo -> etiqueta de override
    return "&H" + color[4:] + "&"

CABECERA = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Anton,118,{BLANCO},{BLANCO},&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,5,3,5,70,70,0,1
Style: Verso,Playfair Display SemiBold,96,{CREMA},{CREMA},&H00101010,&H96000000,0,1,0,0,100,100,0,0,1,4,3,5,80,80,0,1
Style: RefGrande,Cinzel,96,{ORO},{ORO},&H00000000,&H96000000,1,0,0,0,100,100,4,0,1,4,3,5,60,60,0,1
Style: RefChica,Cinzel,48,{ORO},{ORO},&H00000000,&H96000000,1,0,0,0,100,100,3,0,1,3,2,5,60,60,0,1
Style: Marca,Cinzel,46,{BLANCO},{BLANCO},&H00000000,&H96000000,1,0,0,0,100,100,6,0,1,3,2,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _t(s):
    s = max(0.0, s)
    h, r = divmod(s, 3600)
    m, r = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{r:05.2f}"


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if c.isalnum() and unicodedata.category(c) != "Mn")


def _esc(s):
    return s.replace("{", "(").replace("}", ")").replace("\\", "")


def alinear(texto, palabras):
    """Asocia cada palabra temporizada con el token original (con tildes y puntuación)."""
    tokens = texto.split()
    res, j = [], 0
    for p in palabras:
        np_ = _norm(p["texto"])
        k = j
        while k < len(tokens) and k < j + 4 and not _norm(tokens[k]).startswith(np_[:3] or "§"):
            k += 1
        if k < len(tokens) and k < j + 4:
            # tokens saltados (p. ej. guiones sueltos) se pegan al actual
            tok = " ".join(tokens[j:k + 1]) if k > j and not any(_norm(x) for x in tokens[j:k]) else tokens[k]
            res.append({**p, "texto": tok})
            j = k + 1
        elif res and np_ and np_ in _norm(res[-1]["texto"]):
            res[-1]["fin"] = p["fin"]  # palabra compuesta dividida por la voz
        else:
            res.append(p)
    return res


def trozos(palabras, max_palabras, max_chars):
    grupos, actual = [], []
    for p in palabras:
        actual.append(p)
        largo = sum(len(x["texto"]) + 1 for x in actual)
        if len(actual) >= max_palabras or largo >= max_chars or re.search(r"[.,;:!?»—]$", p["texto"]):
            grupos.append(actual)
            actual = []
    if actual:
        grupos.append(actual)
    return grupos


def subtitulos(linea, referencia, duracion, hay_logo, destino: Path):
    ev = []

    def add(ini, fin, estilo, texto, capa=0):
        ev.append(f"Dialogue: {capa},{_t(ini)},{_t(fin)},{estilo},,0,0,0,,{texto}")

    if not hay_logo:
        add(0, duracion, "Marca", r"{\pos(540,190)\fad(400,0)}FE Y TEMPLE")

    for seg in linea:
        if seg["tipo"] == "referencia":
            ref = _esc(referencia.upper())
            add(seg["inicio"] - 0.1, seg["fin"] + 0.25, "RefGrande",
                r"{\pos(540,860)\fad(250,200)\t(0,400,\fscx105\fscy105)}" + ref +
                r"\N{\fs40\b0\c" + _c(CREMA) + r"}Nueva Versión Internacional")
            add(seg["fin"] + 0.25, duracion, "RefChica",
                r"{\pos(540," + ("330" if hay_logo else "265") + r")\fad(300,0)}" + ref + " · NVI")
            continue

        es_verso = seg["tipo"] == "verso"
        estilo = "Verso" if es_verso else "Sub"
        pals = alinear(seg["texto"], seg["palabras"])
        grupos = trozos(pals, 5 if es_verso else 3, 26 if es_verso else 17)
        for gi, g in enumerate(grupos):
            fin_grupo = g[-1]["fin"]
            if gi + 1 < len(grupos):
                sig = grupos[gi + 1][0]["inicio"]
                fin_grupo = sig if sig - fin_grupo < 1.6 else fin_grupo + 0.4
            else:
                fin_grupo = seg["fin"] + 0.2
            for wi, w in enumerate(g):
                ini = w["inicio"]
                fin = g[wi + 1]["inicio"] if wi + 1 < len(g) else fin_grupo
                partes = []
                for k, x in enumerate(g):
                    txt = _esc(x["texto"] if es_verso else x["texto"].upper())
                    if k == wi:
                        color = ORO
                        partes.append(r"{\c" + _c(color) + r"}" + txt + r"{\r}")
                    else:
                        partes.append(txt)
                pre = r"{\pos(540,880)" + (r"\fad(120,0)" if wi == 0 else "") + "}"
                add(ini, max(fin, ini + 0.05), estilo, pre + " ".join(partes))

    destino.write_text(CABECERA + "\n".join(ev) + "\n", encoding="utf-8")


def _musica(cfg, rng):
    archivos = sorted(f for d in (RAIZ / "assets" / "musica", RAIZ / "musica", RAIZ)
                      for ext in ("mp3", "m4a", "wav") for f in glob.glob(str(d / f"*.{ext}")))
    if archivos:
        return ["-stream_loop", "-1", "-i", rng.choice(archivos)], None
    if cfg.get("musica_generada_si_no_hay_archivos", True):
        # Colchón ambiental suave (acorde mayor con respiración lenta), generado aquí: sin derechos de autor.
        raiz = rng.choice([196.0, 220.0, 174.6, 233.1])
        notas = [raiz, raiz * 1.26, raiz * 1.5, raiz * 2, raiz * 2.52]
        expr = "+".join(f"{0.18 / (i + 1):.3f}*sin(2*PI*{f:.2f}*t)*(0.65+0.35*sin(2*PI*{0.07 + 0.03 * i:.2f}*t))"
                        for i, f in enumerate(notas))
        return ["-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:c=stereo"], "lowpass=f=1400,aecho=0.8:0.85:600|1100:0.35|0.25"
    return None, None


def componer(fondo, voz_wav, ass, duracion, cfg, salida: Path, rng: random.Random):
    _asegurar_fuentes()
    logo = ruta_logo(cfg)
    hay_logo = logo is not None
    entradas, filtros = [], []

    if fondo["tipo"] == "video":
        entradas += ["-stream_loop", "-1", "-i", str(fondo["ruta"])]
        filtros.append("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,"
                       "eq=saturation=0.92,drawbox=c=black@0.38:t=fill,vignette=PI/4[bg]")
    else:
        entradas += ["-loop", "1", "-framerate", "30", "-i", str(fondo["ruta"])]
        filtros.append("[0:v]scale=1080:1920,format=yuv420p[bg]")
    idx = 1
    actual = "bg"
    if hay_logo:
        entradas += ["-i", str(logo)]
        filtros.append(f"[{idx}:v]scale=560:-1,format=rgba[lg]")
        filtros.append(f"[{actual}][lg]overlay=(W-w)/2:140[conlogo]")
        actual = "conlogo"
        idx += 1
    ass_esc = str(ass).replace(":", r"\:")
    filtros.append(f"[{actual}]subtitles='{ass_esc}':fontsdir='{FUENTES}',"
                   f"fade=t=in:st=0:d=0.4,fade=t=out:st={duracion - 0.5:.2f}:d=0.5,format=yuv420p[v]")

    entradas += ["-i", str(voz_wav)]
    i_voz = idx
    idx += 1
    mus, mus_filtro = _musica(cfg, rng)
    vol = cfg.get("musica_volumen", 0.13)
    if mus:
        entradas += mus
        cadena = f"[{idx}:a]" + (mus_filtro + "," if mus_filtro else "") + \
                 f"volume={vol},afade=t=in:d=1.5,afade=t=out:st={duracion - 2:.2f}:d=2[m]"
        filtros.append(cadena)
        filtros.append(f"[{i_voz}:a]volume=1.0,apad[vz]")
        filtros.append("[vz][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        filtros.append(f"[{i_voz}:a]apad[a]")

    cmd = ["ffmpeg", "-y", *entradas, "-filter_complex", ";".join(filtros),
           "-map", "[v]", "-map", "[a]", "-t", f"{duracion:.2f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(salida)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise RuntimeError("ffmpeg falló al componer el video")
    return salida
