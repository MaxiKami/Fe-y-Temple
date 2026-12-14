"""Fondo del video: clip vertical gratuito de Pexels (si hay PEXELS_API_KEY) o,
si no, un degradado animado generado localmente."""
import math
import os
import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter

PALETAS = [
    ((10, 18, 48), (196, 140, 60)),    # noche azul -> dorado
    ((30, 12, 46), (226, 120, 90)),    # púrpura -> atardecer
    ((6, 40, 52), (120, 190, 180)),    # mar profundo -> turquesa
    ((20, 24, 20), (200, 170, 110)),   # bosque -> trigo
    ((14, 14, 30), (120, 130, 210)),   # cielo nocturno
]


def pexels(temas, destino: Path, rng: random.Random):
    clave = os.environ.get("PEXELS_API_KEY")
    if not clave:
        return None
    tema = rng.choice(temas)
    try:
        r = requests.get("https://api.pexels.com/videos/search",
                         params={"query": tema, "orientation": "portrait", "size": "medium", "per_page": 30},
                         headers={"Authorization": clave}, timeout=30)
        r.raise_for_status()
        videos = [v for v in r.json().get("videos", []) if 8 <= v.get("duration", 0) <= 90]
        rng.shuffle(videos)
        for v in videos:
            archivos = [f for f in v["video_files"]
                        if f.get("height") and f.get("width") and f["height"] > f["width"] and f["height"] >= 1280]
            if not archivos:
                continue
            f = min(archivos, key=lambda f: abs(f["height"] - 1920))
            with requests.get(f["link"], stream=True, timeout=120) as d:
                d.raise_for_status()
                with open(destino, "wb") as out:
                    for bloque in d.iter_content(1 << 20):
                        out.write(bloque)
            print(f"[fondo] Pexels '{tema}': {v['url']} (autor: {v['user']['name']})")
            return {"tipo": "video", "ruta": destino, "credito": f"{v['user']['name']} (Pexels)"}
    except Exception as e:
        print(f"[fondo] Pexels falló ({e}); uso degradado")
    return None


def degradado(destino: Path, rng: random.Random):
    W, H = 1300, 2310
    c1, c2 = rng.choice(PALETAS)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        k = (y / H) ** 1.4
        col = tuple(int(c1[i] * (1 - k) + c2[i] * k) for i in range(3))
        for x in range(W):
            px[x, y] = col
    # resplandor suave tipo "luz de lo alto"
    glow = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(glow)
    cx, cy = W // 2 + rng.randint(-200, 200), rng.randint(250, 700)
    for r in range(900, 0, -20):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(110 * (1 - r / 900) ** 2))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    luz = Image.new("RGB", (W, H), (255, 236, 200))
    img = Image.composite(luz, img, glow)
    # rayos de luz
    rayos = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(rayos)
    for _ in range(7):
        ang = math.radians(rng.uniform(60, 120))
        largo = 2600
        ancho = rng.uniform(0.02, 0.06)
        p1 = (cx + largo * math.cos(ang - ancho), cy + largo * math.sin(ang - ancho))
        p2 = (cx + largo * math.cos(ang + ancho), cy + largo * math.sin(ang + ancho))
        d.polygon([(cx, cy), p1, p2], fill=rng.randint(18, 38))
    rayos = rayos.filter(ImageFilter.GaussianBlur(25))
    img = Image.composite(luz, img, rayos)
    img.save(destino)
    return {"tipo": "imagen", "ruta": destino, "credito": None}


def obtener(cfg, carpeta: Path, rng: random.Random):
    return pexels(cfg["pexels_temas"], carpeta / "fondo.mp4", rng) or degradado(carpeta / "fondo.png", rng)
