"""Fondo del Short: una escena ilustrada en el estilo de Fe & Temple
(vector plano, sol con resplandor, rayos finos, colinas o agua por capas, imagen fija),
con una paleta distinta en cada video. Si subes videos .mp4 propios al
repositorio (carpeta fondos/ o sueltos), se usan esos en su lugar."""
import glob
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent
if not (RAIZ / "config.json").exists():
    RAIZ = RAIZ.parent

W, H = 1080, 1920          # tamaño final del Short (imagen fija)
S = 2                      # sobremuestreo para bordes suaves


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# cielo arriba, cielo abajo, sol, rayos, capas de colinas (de lejos a cerca), extra
PALETAS = [
    {"nombre": "atardecer púrpura", "cielo": ("#3b2d63", "#d4945e"), "sol": "#f7d48c",
     "rayos": "#ffe2a8", "capas": ["#5a3f78", "#3f2b5e", "#2a1c42"], "extra": "agua"},
    {"nombre": "terracota", "cielo": ("#b99a78", "#e9b680"), "sol": "#f5d08a",
     "rayos": "#f7dca0", "capas": ["#c2643a", "#94432a", "#63301f"], "extra": "dunas"},
    {"nombre": "amanecer naranja", "cielo": ("#f07e45", "#fcd88f"), "sol": "#fff2bf",
     "rayos": "#fff0c4", "capas": ["#ec8a4f", "#cf6a3a", "#a94f2c"], "extra": "agua"},
    {"nombre": "océano", "cielo": ("#a8dcf2", "#4f93d1"), "sol": "#fff7da",
     "rayos": "#ffffff", "capas": ["#3f7cc4", "#2c5ea8", "#1d438a"], "extra": "olas"},
    {"nombre": "noche lavanda", "cielo": ("#2c2257", "#8c76c4"), "sol": "#f4ecff",
     "rayos": "#e8dcff", "capas": ["#5a479a", "#3f317a", "#2a2058"], "extra": "estrellas"},
    {"nombre": "bosque", "cielo": ("#24392e", "#7d9b72"), "sol": "#eef3cf",
     "rayos": "#f2f6d8", "capas": ["#3b5a44", "#2a4332", "#1a2c21"], "extra": "luciernagas"},
    {"nombre": "dorado", "cielo": ("#2b2117", "#b9783a"), "sol": "#ffd98a",
     "rayos": "#ffd27a", "capas": ["#7a4a24", "#55331a", "#352010"], "extra": "dunas"},
    {"nombre": "rosa aurora", "cielo": ("#5b3a6e", "#f0a58f"), "sol": "#ffe6c2",
     "rayos": "#ffe8cf", "capas": ["#a2567a", "#7a3d61", "#4f2847"], "extra": "agua"},
    # paletas de noche, solo para las oraciones para dormir
    {"nombre": "luna sobre el mar", "cielo": ("#0b1330", "#2b3d6b"), "sol": "#f1ecdc",
     "rayos": "#c9d3ee", "capas": ["#1e2c55", "#152043", "#0d152d"], "extra": "agua",
     "estrellas": True, "solo_dormir": True},
    {"nombre": "noche azul", "cielo": ("#0a0f25", "#34416f"), "sol": "#fbf5e2",
     "rayos": "#d9e0ff", "capas": ["#2a3563", "#1c2447", "#11162e"], "extra": "colinas",
     "estrellas": True, "solo_dormir": True},
    {"nombre": "noche estrellada", "cielo": ("#120b26", "#3d2f63"), "sol": "#f6efff",
     "rayos": "#e2d6ff", "capas": ["#3a2c66", "#281f4c", "#191233"], "extra": "estrellas",
     "solo_dormir": True},
]


def _mezcla(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def _colina(draw, y_base, amplitud, ondas, fase, color, ancho, alto):
    pts = [(0, alto)]
    for x in range(0, ancho + 20, 20):
        y = y_base
        for n, (a, f) in enumerate(zip(amplitud, ondas)):
            y += a * math.sin(2 * math.pi * f * x / ancho + fase * (n + 1))
        pts.append((x, y))
    pts.append((ancho, alto))
    draw.polygon(pts, fill=color)

def escena(destino: Path, rng: random.Random, paleta=None, ancho=W, alto=H):
    """Dibuja la escena. Sirve para Shorts (vertical), videos largos y miniaturas (horizontal)."""
    p = paleta or rng.choice(PALETAS)
    w, h = ancho * S, alto * S
    m = min(w, h)  # medida de referencia para que el sol no crezca en formato horizontal
    c_top, c_bot = _hex(p["cielo"][0]), _hex(p["cielo"][1])
    horizonte = int(h * rng.uniform(0.71, 0.76))

    # cielo en degradado
    cielo = Image.new("RGB", (1, h))
    for y in range(h):
        k = min(1.0, y / horizonte) ** 1.3
        cielo.putpixel((0, y), _mezcla(c_top, c_bot, k))
    img = cielo.resize((w, h)).convert("RGBA")

    sol_x = int(w * rng.uniform(0.42, 0.58))
    sol_r = int(m * rng.uniform(0.15, 0.22))
    sol_y = horizonte - int(sol_r * rng.uniform(0.15, 0.55))
    sol = _hex(p["sol"])

    # resplandor grande y suave
    glow = Image.new("L", (w // 4, h // 4), 0)
    gd = ImageDraw.Draw(glow)
    for r in range(int(sol_r * 3.2) // 4, 0, -6):
        gd.ellipse([sol_x // 4 - r, sol_y // 4 - r, sol_x // 4 + r, sol_y // 4 + r],
                   fill=int(150 * (1 - r / (sol_r * 3.2 / 4)) ** 2))
    glow = glow.filter(ImageFilter.GaussianBlur(18)).resize((w, h))
    capa_luz = Image.new("RGBA", (w, h), sol + (0,))
    capa_luz.putalpha(glow)
    img = Image.alpha_composite(img, capa_luz)

    # rayos finos que salen del sol (como en tus Shorts)
    rayos = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rayos)
    color_rayo = _hex(p["rayos"])
    n = rng.randint(14, 22)
    for i in range(n):
        ang = math.pi + math.pi * (i + rng.uniform(0.2, 0.8)) / n
        r0 = sol_r * rng.uniform(1.25, 1.5)
        r1 = sol_r * rng.uniform(2.6, 4.2)
        rd.line([(sol_x + r0 * math.cos(ang), sol_y + r0 * math.sin(ang)),
                 (sol_x + r1 * math.cos(ang), sol_y + r1 * math.sin(ang))],
                fill=color_rayo + (rng.randint(70, 130),), width=int(3 * S))
    img = Image.alpha_composite(img, rayos)

    # sol (o luna) con anillo fino
    d = ImageDraw.Draw(img)
    d.ellipse([sol_x - sol_r, sol_y - sol_r, sol_x + sol_r, sol_y + sol_r], fill=sol + (255,))
    anillo = int(sol_r * 1.12)
    d.ellipse([sol_x - anillo, sol_y - anillo, sol_x + anillo, sol_y + anillo],
              outline=color_rayo + (120,), width=int(3 * S))

    extra = p["extra"]
    if extra == "estrellas" or p.get("estrellas"):
        for _ in range(int(140 * (w * h) / (W * H * S * S))):
            x, y = rng.randint(0, w), rng.randint(0, int(horizonte * 0.85))
            r = rng.choice([2, 2, 3, 4]) * S
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rng.randint(90, 220)))
        for _ in range(5):  # destellos en cruz
            x, y = rng.randint(80, w - 80), rng.randint(60, int(horizonte * 0.6))
            L = rng.randint(14, 26) * S
            d.line([(x - L, y), (x + L, y)], fill=(255, 255, 255, 200), width=2 * S)
            d.line([(x, y - L), (x, y + L)], fill=(255, 255, 255, 200), width=2 * S)

    # horizonte: agua con reflejo, olas o colinas/dunas por capas
    capas = [_hex(c) for c in p["capas"]]
    if extra in ("agua", "olas"):
        agua_top = _mezcla(c_bot, capas[0], 0.35)
        agua_bot = capas[-1]
        for y in range(horizonte, h):
            k = (y - horizonte) / (h - horizonte)
            d.line([(0, y), (w, y)], fill=_mezcla(agua_top, agua_bot, k ** 0.8) + (255,))
        # reflejo del sol en franjas
        for i in range(16):
            y = horizonte + int((h - horizonte) * (i / 16) ** 1.4) + 6 * S
            ancho_r = sol_r * (1.1 - i / 22) * rng.uniform(0.6, 1.0)
            d.rounded_rectangle([sol_x - ancho_r, y, sol_x + ancho_r, y + 7 * S],
                                radius=3 * S, fill=sol + (int(170 * (1 - i / 16)),))
        if extra == "olas":
            for j, c in enumerate(capas):
                _colina(d, horizonte + (h - horizonte) * (0.35 + 0.22 * j), [18 * S, 8 * S],
                        [2.5 + j, 6 + j], rng.uniform(0, 6), c + (255,), w, h)
    else:
        for j, c in enumerate(capas):
            base = horizonte + (h - horizonte) * (0.02 + 0.30 * j)
            amp = [rng.uniform(40, 90) * S, rng.uniform(10, 30) * S]
            _colina(d, base, amp, [rng.uniform(0.6, 1.3), rng.uniform(2, 3.5)],
                    rng.uniform(0, 6), c + (255,), w, h)
        if extra == "luciernagas":
            for _ in range(45):
                x, y = rng.randint(0, w), rng.randint(horizonte - 300 * S, h - 100 * S)
                r = rng.randint(3, 6) * S
                d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 250, 190, rng.randint(120, 230)))

    img = img.convert("RGB").resize((ancho, alto), Image.LANCZOS)
    img.save(destino)
    print(f"[fondo] escena '{p['nombre']}'")
    return {"tipo": "imagen", "ruta": destino, "credito": None, "paleta": p["nombre"]}


def propios(rng):
    archivos = sorted(glob.glob(str(RAIZ / "fondos" / "*.mp4")) + glob.glob(str(RAIZ / "*.mp4")))
    if not archivos:
        return None
    elegido = rng.choice(archivos)
    print(f"[fondo] video propio: {Path(elegido).name}")
    return {"tipo": "video", "ruta": Path(elegido), "credito": None}


def elegir_paleta(rng, evitar=()):
    """Una paleta distinta de las usadas en los últimos videos (evitar = nombres)."""
    normales = [p for p in PALETAS if not p.get("solo_dormir")]
    libres = [p for p in normales if p["nombre"] not in set(evitar)]
    return rng.choice(libres or normales)


def obtener(cfg, carpeta: Path, rng: random.Random, evitar=()):
    return propios(rng) or escena(carpeta / "fondo.png", rng, paleta=elegir_paleta(rng, evitar))
