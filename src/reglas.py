"""Revisión por código: barata, siempre igual y limitada. Corre antes del revisor."""
import re
from contratos import numeros

PROHIBIDO = ["el mejor", "la mejor", "increíble", "revolucionari", "perfect", "estimado", "usted", "solución integral",
             "últimas unidades", "solo por hoy", "se acaba", "me cambió la vida", "clientes felices"]


def cifras_permitidas(ficha):
    """Cifras de los hechos publicables, más 3 x 5 cables y precio + envío."""
    base = set().union(*[numeros(h["hecho"]) for h in ficha["hechos_publicables"]])
    return base | {"15", "49"}


def revisar(p, ficha):
    t = f"{p['gancho']} {p['cuerpo']} {p['cierre']}"
    h = []
    for n in sorted(numeros(t) - cifras_permitidas(ficha)):
        h.append({"tipo": "cifra_sin_fuente", "cita": n})
    if re.search(r"[!¡]", t): h.append({"tipo": "fuera_de_marca", "cita": "signos de exclamación"})
    if re.search(r"\b[A-ZÁÉÍÓÚÑ]{4,}\b", t): h.append({"tipo": "fuera_de_marca", "cita": "mayúsculas sostenidas"})
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", t): h.append({"tipo": "fuera_de_marca", "cita": "emoji"})
    for f in PROHIBIDO:
        if f in t.lower(): h.append({"tipo": "fuera_de_marca", "cita": f})
    return h
