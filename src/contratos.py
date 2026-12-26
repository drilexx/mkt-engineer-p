"""Contrato de salida de cada agente. Cada función devuelve la lista de errores (vacía = válido)."""
import json, re

ROLES = {"atraccion", "mecanismo", "objecion", "prueba", "oferta"}
TIPOS = {"promesa_falsa", "cifra_sin_fuente", "fuera_de_marca", "testimonio_o_escasez"}
NUM = re.compile(r"(?<![\w-])\d[\d,]*(?:\.\d+)?")


def numeros(t):
    """Números escritos con dígitos. No ve cantidades en palabras: eso le toca al revisor."""
    return {x.replace(",", "").rstrip(".") for x in NUM.findall(t)}


def leer(texto):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    d = json.loads(t)
    if not isinstance(d, dict):
        raise ValueError("no es un objeto JSON")
    return d


def _forma(d, forma, ruta=""):
    e = []
    for k, tipo in forma.items():
        if k not in d:
            e.append(f"falta {ruta}{k}")
        elif isinstance(tipo, dict):
            e += _forma(d[k], tipo, f"{ruta}{k}.") if isinstance(d[k], dict) else [f"{ruta}{k} debe ser objeto"]
        elif not isinstance(d[k], tipo) or (tipo != bool and isinstance(d[k], bool)):
            e.append(f"{ruta}{k} tiene otro tipo")
    return e


def _palabras(t): return len(t.split())
N = (int, float)


def estrategia(d, ctx):
    e = _forma(d, {"angulo": {"situacion": str, "deseo": str, "creencia_actual": str, "que_la_rompe": str}, "nodos": list, "lo_que_no_sabemos": list})
    if e: return e
    hechos = {h["id"] for h in ctx["ficha"]["hechos_publicables"]}
    dudas = {x["id"] for x in ctx["dudas"]} | {None}
    if not 4 <= len(d["nodos"]) <= 5: e.append("deben ser 4 o 5 nodos")
    for n in d["nodos"]:
        f = _forma(n, {"id": str, "nivel": int, "rol": str, "objetivo": str, "hechos": list})
        if f: e += f; continue
        if not 1 <= n["nivel"] <= 5: e.append(f"{n['id']}: nivel fuera de 1 a 5")
        if n["rol"] not in ROLES: e.append(f"{n['id']}: rol desconocido")
        if not n["hechos"] or not set(n["hechos"]) <= hechos: e.append(f"{n['id']}: hechos vacíos o inexistentes")
        if n.get("duda") not in dudas: e.append(f"{n['id']}: duda inexistente")
    ids = [n.get("id") for n in d["nodos"]]
    if len(set(ids)) != len(ids): e.append("nodos repetidos")
    return e


def brief(d, ctx):
    e = _forma(d, {"nombre": str, "hipotesis": str, "experimento": {"variable": str, "control_A": str, "variante_B": str},
                   "variables_flexibles": list, "variables_fijas": list, "nodos_elegidos": list, "metrica_principal": str,
                   "criterio_exito": {"mejora_relativa_minima_pct": N}, "criterio_corte": {"metrica": str, "maximo_soles": N},
                   "prediccion": {"mejora_relativa_esperada_pct": N, "confianza_pct": N}, "origen_umbrales": str,
                   "instrucciones_guionista": list, "riesgos": list})
    if e: return e
    ids = {n["id"] for n in ctx["estrategia"]["nodos"]}
    if len(set(d["nodos_elegidos"])) != 2 or not set(d["nodos_elegidos"]) <= ids: e.append("deben ser 2 nodos que existan")
    if len(d["variables_flexibles"]) > 3: e.append("más de 3 variables flexibles")
    if d["metrica_principal"] not in {"tasa_gancho", "ctr", "tasa_pedido"}: e.append("métrica principal desconocida")
    if d["criterio_corte"]["metrica"] != "costo_por_pedido": e.append("el corte debe usar costo_por_pedido")
    if d["criterio_exito"]["mejora_relativa_minima_pct"] <= 0: e.append("la mejora mínima debe ser positiva")
    return e


def piezas(d, ctx):
    e = _forma(d, {"piezas": list})
    if e: return e
    hechos = {h["id"] for h in ctx["ficha"]["hechos_publicables"]}
    esperados = {f"{n}-{v}" for n in ctx["brief"]["nodos_elegidos"] for v in "AB"}
    if sorted(p.get("codigo", "") for p in d["piezas"]) != sorted(esperados): e.append(f"códigos esperados: {sorted(esperados)}")
    for p in d["piezas"]:
        f = _forma(p, {"codigo": str, "nodo": str, "version": str, "ganchos": list, "gancho": str, "cuerpo": str, "cierre": str, "hechos": list, "tier": str, "prediccion": str})
        if f: e += f; continue
        c = p["codigo"]
        if len(p["ganchos"]) != 5 or p["gancho"] not in p["ganchos"]: e.append(f"{c}: 5 ganchos y el elegido debe ser uno de ellos")
        if any(_palabras(g) > 14 for g in p["ganchos"]): e.append(f"{c}: gancho de más de 14 palabras")
        if not 15 <= _palabras(p["cuerpo"]) <= 55: e.append(f"{c}: el cuerpo tiene {_palabras(p['cuerpo'])} palabras (15 a 55)")
        if _palabras(p["cierre"]) > 12: e.append(f"{c}: cierre de más de 12 palabras")
        if not p["hechos"] or not set(p["hechos"]) <= hechos: e.append(f"{c}: hechos vacíos o inexistentes")
        if p["tier"] not in {"S", "A", "B"}: e.append(f"{c}: tier desconocido")
    return e


def _plano(t): return " ".join(t.split()).lower()


def revisiones(d, ctx):
    e = _forma(d, {"revisiones": list})
    if e: return e
    por = {p["codigo"]: _plano(f"{p['gancho']} {p['cuerpo']} {p['cierre']}") for p in ctx["piezas"]}
    if [r.get("codigo") for r in d["revisiones"]] != list(por): e.append("una revisión por pieza, en el mismo orden")
    for r in d["revisiones"]:
        f = _forma(r, {"codigo": str, "veredicto": str, "hallazgos": list})
        if f: e += f; continue
        c = r["codigo"]
        if r["veredicto"] not in {"aprobada", "rechazada"}: e.append(f"{c}: veredicto desconocido")
        if (r["veredicto"] == "rechazada") != bool(r["hallazgos"]): e.append(f"{c}: veredicto y hallazgos no coinciden")
        for h in r["hallazgos"]:
            if h.get("tipo") not in TIPOS: e.append(f"{c}: tipo desconocido")
            if not h.get("cita") or _plano(h["cita"]) not in por.get(c, ""): e.append(f"{c}: la cita no está en la pieza")
    return e


def _cifras(texto, citadas, tabla, donde):
    e = []
    for c in citadas:
        if c.get("id") not in tabla: e.append(f"{donde}: la métrica {c.get('id')} no existe")
        elif c.get("texto") != tabla[c["id"]]: e.append(f"{donde}: {c['id']} vale «{tabla[c['id']]}», no «{c.get('texto')}»")
        elif c["texto"] not in texto: e.append(f"{donde}: «{c['texto']}» no aparece escrito igual en el texto")
    sobra = numeros(texto) - set().union(*[numeros(c.get("texto", "")) for c in citadas], set())
    if sobra: e.append(f"{donde}: cifras sin citar {sorted(sobra)}")
    return e


def analisis(d, ctx):
    e = _forma(d, {"resumen": str, "lecturas": list, "veredicto": str, "que_falta": list,
                   "lista_de_control": {k: bool for k in ("misma_ventana", "respondi_todo", "sin_umbrales_inventados", "tasas_posibles")}})
    if e: return e
    tabla = {m["id"]: m["texto"] for m in ctx["metricas"]}
    if not 3 <= len(d["lecturas"]) <= 5: e.append("deben ser de 3 a 5 lecturas")
    for i, l in enumerate(d["lecturas"], 1):
        if not l.get("cifras"): e.append(f"lectura {i}: sin cifras")
        e += _cifras(l.get("afirmacion", ""), l.get("cifras", []), tabla, f"lectura {i}")
    if d["veredicto"] not in {"confirmada", "refutada", "no_concluyente"}: e.append("veredicto desconocido")
    if numeros(d["resumen"] + " " + " ".join(d["que_falta"])): e.append("resumen y que_falta no llevan números")
    return e


def decision(d, ctx):
    e = _forma(d, {"recomendacion": str, "razon": str, "cifras": list, "que_debe_decidir_la_persona": list, "riesgo_si_me_equivoco": str,
                   "siguiente_experimento": {k: str for k in ("variable", "control", "variante", "por_que")}})
    if e: return e
    if d["recomendacion"] not in {"repetir", "corregir", "matar"}: e.append("recomendación desconocida")
    if not 1 <= len(d["cifras"]) <= 4: e.append("entre 1 y 4 cifras")
    return e + _cifras(d["razon"], d["cifras"], {m["id"]: m["texto"] for m in ctx["metricas"]}, "razon")
