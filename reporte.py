#!/usr/bin/env python3
"""Reporte semanal de Fe y Temple: cómo les fue a los videos publicados.
Escribe reporte.md, que GitHub publica como un aviso (issue) y te llega por correo."""
import datetime as dt
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
import youtube  # noqa: E402

def cargar(nombre):
    for p in (RAIZ / nombre, RAIZ / "data" / nombre):
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return []


def main():
    banco = {e["id"]: e for e in cargar("versiculos.json")}
    shorts, largos = cargar("historial.json"), cargar("historial_largos.json")
    dormir = cargar("historial_dormir.json")
    hoy = dt.datetime.now(dt.timezone.utc)
    hace7 = (hoy - dt.timedelta(days=7)).strftime("%Y-%m-%d")
    lineas = [f"# 📊 Reporte semanal de Fe y Temple ({hoy:%d/%m/%Y})", ""]

    try:
        c = youtube.canal()
        lineas += [f"**Suscriptores:** {c['suscriptores']:,} · **Vistas totales del canal:** {c['vistas']:,} · "
                   f"**Videos:** {c['videos']}".replace(",", "."), ""]
    except Exception as e:
        lineas += [f"_No se pudieron leer los datos del canal ({type(e).__name__}). "
                   "Revisa que el token tenga el permiso youtube.force-ssl._", ""]

    todos = ([dict(h, tipo="Short") for h in shorts] + [dict(h, tipo="Oración") for h in largos]
             + [dict(h, tipo="Dormir") for h in dormir])
    try:
        est = youtube.estadisticas([h["video"] for h in todos])
    except Exception as e:
        est = {}
        lineas += [f"_No se pudieron leer las estadísticas ({type(e).__name__})._", ""]

    semana = [h for h in todos if h["fecha"] >= hace7 and h.get("video") in est]
    lineas += [f"## Esta semana: {len(semana)} videos publicados", ""]
    if semana:
        vistas = sum(est[h["video"]]["vistas"] for h in semana)
        lineas += [f"Vistas de los videos de esta semana: **{vistas:,}**".replace(",", "."), "",
                   "| | Video | Vistas | Me gusta | Comentarios |", "|---|---|---:|---:|---:|"]
        for h in sorted(semana, key=lambda h: -est[h["video"]]["vistas"]):
            s = est[h["video"]]
            url = f"https://youtu.be/{h['video']}"
            lineas.append(f"| {h['tipo']} | [{s['titulo'][:60]}]({url}) | {s['vistas']} | {s['megusta']} | {s['comentarios']} |")
        lineas.append("")

    # qué temas funcionan mejor (todos los Shorts publicados)
    temas = {}
    for h in shorts:
        if h.get("video") in est and h["id"] in banco:
            t = banco[h["id"]]["tema"]
            temas.setdefault(t, []).append(est[h["video"]]["vistas"])
    if temas:
        lineas += ["## Temas con más vistas promedio (Shorts)", ""]
        for t, v in sorted(temas.items(), key=lambda x: -sum(x[1]) / len(x[1]))[:8]:
            lineas.append(f"- **{t}**: {sum(v) // len(v)} vistas promedio ({len(v)} videos)")
        lineas.append("")

    restantes_s = len(banco) - len({h["id"] for h in shorts})
    restantes_l = len(cargar("oraciones.json")) - len({h["id"] for h in largos})
    restantes_d = len(cargar("dormir.json")) - len({h["id"] for h in dormir})
    lineas += ["## Contenido guardado", "",
               f"- Reflexiones para Shorts sin usar: **{restantes_s}** (≈ {max(restantes_s, 0) // 2} días)",
               f"- Oraciones largas sin usar: **{restantes_l}** (≈ {max(restantes_l, 0)} semanas)",
               f"- Oraciones para dormir sin usar: **{restantes_d}** (≈ {max(restantes_d, 0)} semanas)"]
    if restantes_s < 20 or restantes_l < 3 or restantes_d < 2:
        lineas += ["", "⚠️ **Queda poco contenido.** Pídele a Claude una tanda nueva de reflexiones u oraciones."]
    (RAIZ / "reporte.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
