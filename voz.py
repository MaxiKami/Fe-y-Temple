"""Narración con voz neural gratuita (Microsoft Edge TTS) y tiempos por palabra
para los subtítulos. Si Edge TTS no está disponible, usa espeak-ng (solo para pruebas)."""
import asyncio
import json
import re
import os
import shutil
import subprocess
from pathlib import Path

SR = 44100


def _sh(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duracion(path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


async def _edge(texto, voz, velocidad, tono, mp3):
    import edge_tts
    com = edge_tts.Communicate(texto, voz, rate=velocidad, pitch=tono, boundary="WordBoundary",
                              proxy=os.environ.get("HTTPS_PROXY") or None)
    palabras = []
    with open(mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # offset/duration vienen en unidades de 100 ns
                palabras.append({"texto": chunk["text"],
                                 "inicio": chunk["offset"] / 1e7,
                                 "fin": (chunk["offset"] + chunk["duration"]) / 1e7})
    return palabras


def _estimar_palabras(texto, dur):
    """Reparte el tiempo proporcionalmente a la longitud de cada palabra (modo de prueba)."""
    ws = texto.split()
    pesos = [len(w) + 2 for w in ws]
    total, t, res = sum(pesos), 0.0, []
    for w, p in zip(ws, pesos):
        d = dur * p / total
        res.append({"texto": w, "inicio": t, "fin": t + d * 0.92})
        t += d
    return res


def sintetizar_segmento(texto, cfg, velocidad, destino: Path, motor):
    mp3 = destino.with_suffix(".mp3")
    palabras = None
    if motor == "edge":
        palabras = asyncio.run(_edge(texto, cfg["voz"], velocidad, cfg["voz_tono"], mp3))
        _sh(["ffmpeg", "-y", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(destino)])
    else:
        _sh(["espeak-ng", "-v", "es-419", "-s", "158", "-w", str(destino.with_suffix(".raw.wav")), texto])
        _sh(["ffmpeg", "-y", "-i", str(destino.with_suffix(".raw.wav")), "-ar", str(SR), "-ac", "1", str(destino)])
    dur = duracion(destino)
    if not palabras:
        palabras = _estimar_palabras(texto, dur)
    return dur, palabras


def pronunciar(texto, cfg):
    """Ajusta palabras que la voz lee mal (solo en el audio; los subtítulos se ven normales)."""
    for palabra, como in cfg.get("pronunciacion", {}).items():
        texto = re.sub(rf"\b{re.escape(palabra)}\b", como, texto)
    return texto


def _silencio(seg, destino):
    _sh(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", f"{seg:.3f}", str(destino)])


def narrar(segmentos, cfg, carpeta: Path, velocidad=None):
    """segmentos: lista de dicts {tipo, texto, pausa}. Devuelve (wav_final, duracion, linea_tiempo)."""
    velocidad = velocidad or cfg["voz_velocidad"]
    motor = "edge"
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        motor = "espeak"

    partes, linea, t = [], [], 0.0
    inicio = carpeta / "sil_inicio.wav"
    _silencio(0.25, inicio)
    partes.append(inicio)
    t += 0.25
    for i, seg in enumerate(segmentos):
        wav = carpeta / f"seg{i}.wav"
        try:
            dur, palabras = sintetizar_segmento(pronunciar(seg["texto"], cfg), cfg, velocidad, wav, motor)
        except Exception as e:  # sin conexión a Edge TTS -> modo prueba
            if motor == "edge" and shutil.which("espeak-ng") and not os.environ.get("CI"):
                print(f"[voz] Edge TTS no disponible ({type(e).__name__}); usando espeak-ng de prueba")
                motor = "espeak"
                dur, palabras = sintetizar_segmento(pronunciar(seg["texto"], cfg), cfg, velocidad, wav, motor)
            else:
                raise
        for p in palabras:
            p["inicio"] += t
            p["fin"] += t
        linea.append({"tipo": seg["tipo"], "texto": seg["texto"], "inicio": t, "fin": t + dur,
                      "palabras": palabras})
        partes.append(wav)
        t += dur
        pausa = seg.get("pausa", 0.35)
        sil = carpeta / f"sil{i}.wav"
        _silencio(pausa, sil)
        partes.append(sil)
        t += pausa

    lista = carpeta / "concat.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes))
    final = carpeta / "voz.wav"
    _sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(final)])
    return final, duracion(final), linea, motor
