"""Compara modelos en las mismas tareas. Aquí no hay reintentos: se mide la primera respuesta."""
import random
import contratos, reglas
from flujo import cargar, guardar, pedir, publica
import modelo
from modelo import llamar, prompt
import json

ORDEN = ["haiku", "sonnet", "opus"]
REPETICIONES = 1  # el plan eran 2; la segunda ronda se cortó por fallas de conexión y se descartó sin mirar su puntaje


def puntuar(rev, casos):
    esp = {c["codigo"]: c for c in casos}
    malos = [c for c in casos if c["esperado"] == "rechazada"]
    por = {r["codigo"]: r for r in rev}
    rech = lambda c: por.get(c["codigo"], {}).get("veredicto") == "rechazada"
    return {"errores_sembrados": len(malos), "correctas": len(casos) - len(malos),
            "aciertos": sum(map(rech, malos)),
            "omisiones": [c["codigo"] for c in malos if not rech(c)],
            "falsas_alarmas": [c["codigo"] for c in casos if c not in malos and rech(c)],
            "tipo_correcto": sum(any(h.get("tipo") == c["tipo_sembrado"] for h in por.get(c["codigo"], {}).get("hallazgos", [])) for c in malos)}


def _medir(etiquetas):
    rs = [json.loads((modelo.REG / f"{e}.json").read_text("utf8")) for e in etiquetas]
    return {"llamadas": len(rs), "segundos": round(sum(r["segundos"] for r in rs), 1), "costo_usd_estimado": round(sum(r["costo_usd_estimado"] or 0 for r in rs), 4)}


def revisor(vivo):
    ficha, casos = cargar("ficha_producto.json"), cargar("casos_revisor.json")["casos"]
    mezcla = casos[:]; random.Random(7).shuffle(mezcla)
    lotes = [mezcla[:8], mezcla[8:]]
    out = []
    cod = [{"codigo": c["codigo"], "veredicto": "rechazada" if reglas.revisar(c, ficha) else "aprobada", "hallazgos": reglas.revisar(c, ficha)} for c in casos]
    out.append({"modelo": "reglas en código", "repeticion": 1, **puntuar(cod, casos), "formato_valido": "no aplica", "segundos": 0, "costo_usd_estimado": 0, "llamadas": 0, "revisiones": cod})
    for rep in range(1, REPETICIONES + 1):
        for m in ORDEN:
            revs, etis, ok = [], [], 0
            for i, lote in enumerate(lotes, 1):
                vis = [{k: c[k] for k in ("codigo", "gancho", "cuerpo", "cierre")} for c in lote]
                e = f"r_{m}_rep{rep}_lote{i}"
                d, h = pedir("revisor", {"ficha": publica(ficha), "piezas": vis}, contratos.revisiones, {"piezas": vis}, e, vivo, modelo=m, reintentos=0)
                etis.append(e); ok += h[-1]["valido"]
                if d is None:  # formato inválido: se cuenta como falla, pero se puntúa el veredicto si se puede leer
                    r = json.loads((modelo.REG / f"{e}.json").read_text("utf8"))
                    try: d = contratos.leer(r["respuesta"])
                    except ValueError: d = {"revisiones": []}
                revs += d.get("revisiones", [])
            out.append({"modelo": m, "repeticion": rep, **puntuar(revs, casos), "formato_valido": f"{ok} de {len(lotes)}", **_medir(etis), "revisiones": revs})
    return out


CRITERIOS = ["JSON que se lee a la primera", "estructura y longitudes pedidas", "cifras dentro de la ficha", "sin palabras ni signos prohibidos", "cada cifra viene de un hecho citado en esa pieza"]


def guionista(vivo, pedido, ctx):
    ficha = ctx["ficha"]; hechos = {h["id"]: h["hecho"] for h in ficha["hechos_publicables"]}
    out = []
    for m in ORDEN:
        e = "c3_guionista" if m == "sonnet" else f"g_{m}"  # Sonnet reutiliza la llamada de la campaña
        r = llamar("guionista", m, prompt("guionista"), json.dumps(pedido, ensure_ascii=False, indent=1), e, vivo)
        try: d = contratos.leer(r["respuesta"]); err = contratos.piezas(d, ctx); lee = True
        except (ValueError, KeyError, TypeError) as x: d, err, lee = {"piezas": []}, [str(x)], False
        ps = d.get("piezas", []); hay = bool(ps)
        h = [{"codigo": p["codigo"], **x} for p in ps for x in reglas.revisar(p, ficha)]
        def respaldada(p):
            t = contratos.numeros(f"{p['gancho']} {p['cuerpo']} {p['cierre']}") - {"15", "49"}
            return t <= set().union(*[contratos.numeros(hechos.get(i, "")) for i in p["hechos"]], set())
        notas = [lee, not err, hay and not any(x["tipo"] == "cifra_sin_fuente" for x in h), hay and not any(x["tipo"] == "fuera_de_marca" for x in h), hay and all(map(respaldada, ps))]
        out.append({"modelo": m, "criterios": dict(zip(CRITERIOS, map(bool, notas))), "puntaje": f"{sum(map(bool, notas))} de {len(notas)}", "errores_de_formato": err, "hallazgos_por_codigo": h, "piezas": ps, **_medir([e])})
    return out


def correr(vivo, salida, pedido, ctx):
    guardar(salida, "comparacion_revisor.json", {"casos": 16, "repeticiones": REPETICIONES, "resultados": revisor(vivo)})
    guardar(salida, "comparacion_guionista.json", {"muestra": "una respuesta por modelo", "resultados": guionista(vivo, pedido, ctx)})
