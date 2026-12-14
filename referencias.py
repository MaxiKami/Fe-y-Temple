"""Convierte una referencia bíblica escrita ("1 Pedro 5:7") a su forma hablada
("Primera de Pedro cinco, siete") para que la voz la lea con naturalidad."""
import re

_UNIDADES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
             "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
             "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
             "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_DECENAS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta",
            80: "ochenta", 90: "noventa"}
_ORDINALES = {"1": "Primera de", "2": "Segunda de", "3": "Tercera de"}


def numero(n: int) -> str:
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d * 10] + ("" if u == 0 else " y " + _UNIDADES[u])
    if n == 100:
        return "cien"
    if n < 200:
        return "ciento " + numero(n - 100)
    raise ValueError(n)


def hablada(ref: str) -> str:
    m = re.match(r"^\s*([123])?\s*([^\d]+?)\s+(\d+):(\d+)(?:-(\d+))?\s*$", ref)
    if not m:
        return ref
    ordinal, libro, cap, v1, v2 = m.groups()
    libro = (_ORDINALES[ordinal] + " " if ordinal else "") + libro.strip()
    texto = f"{libro} {numero(int(cap))}, {numero(int(v1))}"
    if v2:
        texto += f" al {numero(int(v2))}"
    return texto


if __name__ == "__main__":
    for r in ["Filipenses 4:13", "1 Pedro 5:7", "Salmo 121:1-2", "2 Corintios 12:9", "Lamentaciones 3:22-23"]:
        print(r, "->", hablada(r))
