#!/usr/bin/env python3
"""Revisa los bancos de contenido antes de subirlos: formato, largo y que nada se repita.
Uso: python validar.py   (termina con error si encuentra un problema)"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
errores = []


def cargar(nombre):
    return json.loads((RAIZ / nombre).read_text(encoding="utf-8"))


def palabras(*t):
    return len(" ".join(t).split())


cfg = cargar("config.json")
temas_con_lista = {t.lower() for ts in cfg["listas_shorts"].values() for t in ts}

# Shorts
v = cargar("versiculos.json")
ids, refs = set(), set()
for e in v:
    for k in ("id", "referencia", "texto", "tema", "gancho", "reflexion", "titulo"):
        if not e.get(k):
            errores.append(f"versiculos: {e.get('id')} sin «{k}»")
    if e["id"] in ids:
        errores.append(f"versiculos: id repetido {e['id']}")
    if e["referencia"] in refs:
        errores.append(f"versiculos: versículo repetido {e['referencia']}")
    ids.add(e["id"]); refs.add(e["referencia"])
    n = palabras(e["gancho"], e["texto"], e["reflexion"])
    if n > 105:
        errores.append(f"versiculos: {e['id']} tiene {n} palabras (máx. 105 para que el Short dure menos de 60 s)")
    if e["tema"].lower() not in temas_con_lista:
        errores.append(f"versiculos: el tema «{e['tema']}» de {e['id']} no está en config.json → listas_shorts")
    if len(e["titulo"]) > 90:
        errores.append(f"versiculos: título muy largo en {e['id']}")

# Oraciones largas
o = cargar("oraciones.json")
oids, temas = set(), set()
for x in o:
    if x["id"] in oids:
        errores.append(f"oraciones: id repetido {x['id']}")
    if (x["linea1"], x["linea2"]) in temas:
        errores.append(f"oraciones: tema repetido {x['linea1']} {x['linea2']}")
    oids.add(x["id"]); temas.add((x["linea1"], x["linea2"]))
    n = sum(palabras(p["texto"]) for p in x["partes"])
    if not 550 <= n <= 1100:
        errores.append(f"oraciones: {x['id']} tiene {n} palabras (entre 550 y 1100)")
    if x["partes"][0]["tipo"] != "intro" or x["partes"][-1]["tipo"] != "cierre":
        errores.append(f"oraciones: {x['id']} debe empezar con intro y terminar con cierre")
    if sum(p["tipo"] == "lectura" for p in x["partes"]) < 2:
        errores.append(f"oraciones: {x['id']} necesita al menos 2 lecturas")

# Oraciones para dormir
d = cargar("dormir.json")
dids = set()
for x in d:
    if x["id"] in dids or (x["linea1"], x["linea2"]) in temas:
        errores.append(f"dormir: id o tema repetido {x['id']}")
    dids.add(x["id"]); temas.add((x["linea1"], x["linea2"]))
    if "{min}" not in x["titulo"]:
        errores.append(f"dormir: el título de {x['id']} debe llevar {{min}}")
    if not 8 <= len(x["salmos"]) <= 16:
        errores.append(f"dormir: {x['id']} debe tener entre 8 y 16 versículos")
    n = palabras(x["intro"], x["oracion"], x["bendicion"])
    if not 250 <= n <= 700:
        errores.append(f"dormir: {x['id']} tiene {n} palabras (entre 250 y 700)")

print(f"Shorts: {len(v)} · Oraciones: {len(o)} · Para dormir: {len(d)}")
if errores:
    print("\n".join("❌ " + e for e in errores))
    sys.exit(1)
print("✅ Todo bien: nada repetido y formatos correctos.")
