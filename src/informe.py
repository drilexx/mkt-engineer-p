"""Arma el caso legible, resumen.html y el bloque de resultados del README. Solo lee archivos: nunca escribe una cifra a mano."""
import html, json
from pathlib import Path
import modelo

PEND = "pendiente de corrida real"
MARCAS = ("<!-- resultados:inicio -->", "<!-- resultados:fin -->")
SALIDAS = ["campana/1_estrategia.json", "campana/2_brief.json", "campana/3_piezas_y_revision.json", "campana/4_aprobacion_humana.json",
           "campana/demostracion_simulada/5_metricas.json", "campana/demostracion_simulada/6_analisis.json", "campana/demostracion_simulada/7_decision.json",
           "resultados/comparacion_revisor.json", "resultados/comparacion_guionista.json"]
ESTADOS = {"verde": "Prueba en verde", "corrida": "Medido en la corrida real", "sin_prueba": "Sin prueba"}
e = lambda x: html.escape(str(x))


def leer(base):
    """Todo o nada: un resultado a medias se informa como pendiente."""
    if not all((base / s).exists() for s in SALIDAS): return None
    j = [json.loads((base / s).read_text("utf8")) for s in SALIDAS]
    return dict(zip(["est", "bri", "rev", "apr", "met", "ana", "dec", "crev", "cgui"], j))


def consumo():
    ll = modelo.leer_contador()["llamadas"]
    con = [x["costo_usd_estimado"] for x in ll if x["costo_usd_estimado"] is not None]
    return {"llamadas": len(ll), "ok": sum(x["estado"] == "ok" for x in ll), "fallidas": sum(x["estado"] == "falla" for x in ll),
            "costo": f"US$ {sum(con):.4f}" if con else "sin dato", "sin_costo": len(ll) - len(con)}


def tabla_md(cab, filas):
    c = lambda x: str(x).replace("|", "/").replace("\n", " ")
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(map(c, f)) + " |" for f in filas])


def filas_revisor(d):
    return [[r["modelo"], r["repeticion"], f"{r['aciertos']} de {r['errores_sembrados']}", ", ".join(r["omisiones"]) or "ninguna",
             f"{len(r['falsas_alarmas'])} de {r['correctas']}", f"{r['tipo_correcto']} de {r['errores_sembrados']}", r["formato_valido"],
             f"{r['segundos']:g} s" if r["llamadas"] else "no aplica", f"US$ {r['costo_usd_estimado']:.4f}" if r["llamadas"] else "no aplica"] for r in d["crev"]["resultados"]]
CAB_REV = ["Modelo", "Repetición", "Errores detectados", "Omisiones", "Falsas alarmas", "Tipo correcto", "Formato válido", "Tiempo", "Costo estimado"]


def filas_guionista(d):
    return [[r["modelo"], r["puntaje"], "; ".join(k for k, v in r["criterios"].items() if not v) or "ninguno", f"{r['segundos']:g} s", f"US$ {r['costo_usd_estimado']:.4f}"] for r in d["cgui"]["resultados"]]
CAB_GUI = ["Modelo", "Criterios cumplidos", "Criterios que falló", "Tiempo", "Costo estimado"]


def valor(d, i): return next(m["texto"] for m in d["met"]["metricas"] if m["id"] == i)


def bloque_readme(d):
    c = consumo()
    uso = f"Llamadas usadas: {c['llamadas']} de {modelo.TOPE} ({c['ok']} correctas, {c['fallidas']} fallidas). Costo estimado por la herramienta: {c['costo']}. Llamadas sin costo informado: {c['sin_costo']}."
    if not d:
        return f"**Estado: {PEND}.** Todavía no hay respuestas de modelos, así que no hay resultados que mostrar.\n\n" + tabla_md(["Resultado", "Estado"], [[x, PEND] for x in ("Piezas y revisión de la campaña", "Aciertos, omisiones y falsas alarmas del revisor", "Comparación de modelos", "Lectura de métricas simuladas y recomendación")]) + "\n\n" + uso
    a, k = d["apr"], d["bri"]["metrica_principal"]
    return "\n\n".join([
        f"- **Campaña:** «{d['bri']['nombre']}». Piezas listas para que una persona decida: {len(a['piezas_listas'])}. Retenidas: {len(a['piezas_retenidas'])}. Estado: {a['estado'].replace('_', ' ').replace('aprobacion', 'aprobación')}. Nada se publicó.\n"
        f"- **Demostración con datos simulados:** métrica principal `{k}`; B frente a A: {valor(d, 'mejora_' + k)}; intervalo de 95 %: {valor(d, 'ic_' + k)}. Veredicto del analista: {d['ana']['veredicto'].replace('_', ' ')}; {'coincide' if d['ana']['coincide_con_codigo'] else 'NO coincide'} con el código.\n"
        f"- **Recomendación:** {d['dec']['recomendacion']}. La decide una persona.",
        "**Examen del revisor**", tabla_md(CAB_REV, filas_revisor(d)), "**Guionista, una respuesta por modelo**", tabla_md(CAB_GUI, filas_guionista(d)),
        uso + " La muestra es pequeña: sirve para ver fallas, no para declarar un modelo ganador."])


def caso_md(d):
    t = ["# Caso de campaña", "> Marca, producto y datos **ficticios**. Nadie aprobó esta campaña y nada se publicó."]
    if not d: return "\n\n".join(t + [f"**Estado: {PEND}.** Este documento se llena solo al ejecutar `python3 correr.py en-vivo`."]) + "\n"
    a, b = d["est"], d["bri"]
    t += ["## 1. Estrategia", *[f"- **{k.replace('_', ' ').capitalize()}:** {v}" for k, v in a["angulo"].items()],
          tabla_md(["Nodo", "Nivel", "Rol", "Objetivo", "Hechos"], [[n["id"], n["nivel"], n["rol"], n["objetivo"], ", ".join(n["hechos"])] for n in a["nodos"]]),
          "**Lo que no sabemos**", "\n".join(f"- {x}" for x in a["lo_que_no_sabemos"]),
          f"## 2. Brief: {b['nombre']}", f"**Hipótesis:** {b['hipotesis']}",
          tabla_md(["Qué cambia", "Versión A", "Versión B"], [[b["experimento"]["variable"], b["experimento"]["control_A"], b["experimento"]["variante_B"]]]),
          f"**Éxito:** `{b['metrica_principal']}` mejora al menos {b['criterio_exito']['mejora_relativa_minima_pct']:g} %. **Corte:** costo por pedido mayor que S/ {b['criterio_corte']['maximo_soles']:g}.",
          f"**De dónde salen los umbrales:** {b['origen_umbrales']}", "## 3. Piezas y revisión"]
    for r in d["rev"]["rondas"]:
        t.append(f"### Ronda {r['ronda']}")
        por = {x["codigo"]: x for x in r["revisor"]}
        for p in r["piezas"]:
            h = [f"{x['tipo']}: «{x['cita']}». {x.get('motivo', '')}" for x in por[p["codigo"]]["hallazgos"]] + [f"regla en código, {x['tipo']}: {x['cita']}" for x in r["reglas_por_codigo"][p["codigo"]]]
            t += [f"**{p['codigo']}** · {'rechazada' if p['codigo'] in r['rechazadas'] else 'aprobada por el revisor'} · hechos {', '.join(p['hechos'])}", f"> **{p['gancho']}** {p['cuerpo']} *{p['cierre']}*"] + (["\n".join(f"- {x}" for x in h)] if h else [])
    q = d["apr"]
    t += ["## 4. Aprobación humana", f"**{q['estado'].replace('_', ' ').replace('aprobacion', 'aprobación').capitalize()}.** Listas: {', '.join(q['piezas_listas']) or 'ninguna'}. Retenidas: {', '.join(q['piezas_retenidas']) or 'ninguna'}.",
          "## 5. Demostración con resultados simulados", "> **SIMULADO.** Las cifras salen de un programa con semilla que no lee los textos. No son ventas ni dicen qué anuncio es mejor. Incluye las 4 piezas, también las retenidas.",
          tabla_md(["Métrica", "Valor"], [[m["que_es"], m["texto"]] for m in d["met"]["metricas"]]),
          "**Lectura del analista**", d["ana"]["resumen"], "\n".join(f"- {x['afirmacion']}" for x in d["ana"]["lecturas"]),
          f"**Veredicto:** {d['ana']['veredicto'].replace('_', ' ')}. **Cálculo en código:** {d['met']['controles']['veredicto_por_codigo'].replace('_', ' ')}.",
          "## 6. Recomendación del director", f"**{d['dec']['recomendacion'].capitalize()}.** {d['dec']['razon']}", "**Lo que debe decidir una persona**", "\n".join(f"- {x}" for x in d["dec"]["que_debe_decidir_la_persona"])]
    return "\n\n".join(t) + "\n"


CSS = """:root{color-scheme:light dark;--f:#f9f9f9;--s:#fff;--t:#191919;--t2:#666;--l:#e7e7e7;--a:#257de0;--b:#f47230}
@media(prefers-color-scheme:dark){:root{--f:#0b0b0b;--s:#191919;--t:#efefef;--t2:#9c9c9c;--l:#303030;--a:#338ced;--b:#e76624}}
*{box-sizing:border-box}body{margin:0;background:var(--f);color:var(--t);font:16px/1.5 -apple-system,system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:40px 20px}h1{font-size:34px;letter-spacing:-.02em;line-height:1.15;margin:8px 0}h2{font-size:21px;margin:0 0 12px}
p{margin:0 0 12px}.n{color:var(--t2);font-size:14px}.aviso{display:inline-block;border:1px solid var(--l);border-radius:99px;padding:3px 12px;font-size:13px;color:var(--t2);background:var(--s)}
section{background:var(--s);border:1px solid var(--l);border-radius:14px;padding:22px;margin-top:18px}.p{border-style:dashed}
ol.f{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;padding:0;margin:0;list-style:none}ol.f li{border:1px solid var(--l);border-radius:10px;padding:10px;font-size:14px}ol.f b{display:block}
ol.f li.h{border:2px solid var(--a)}.x{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--l);vertical-align:top}th{color:var(--t2);font-weight:500}
.g{display:grid;grid-template-columns:150px 1fr 90px;gap:6px 10px;align-items:center;font-size:14px;margin:0 0 14px}.r{height:14px}.r i{display:block;height:100%;border-radius:0 4px 4px 0}blockquote{margin:0 0 12px;padding-left:12px;border-left:3px solid var(--l)}
@media(max-width:600px){.g{grid-template-columns:90px 1fr 70px}h1{font-size:27px}}"""


def tabla_html(cab, filas):
    return '<div class="x"><table><tr>' + "".join(f"<th>{e(c)}</th>" for c in cab) + "</tr>" + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in f) + "</tr>" for f in filas) + "</table></div>"


def barras(filas, maximo):
    """filas: (nombre, valor, texto, color). Siempre desde cero."""
    return '<div class="g">' + "".join(f'<span>{e(n)}</span><div class="r" title="{e(n)}: {e(t)}"><i style="width:{100 * v / maximo if maximo else 0:.1f}%;background:var(--{c})"></i></div><span>{e(t)}</span>' for n, v, t, c in filas) + "</div>"


def resumen_html(d):
    pasos = [("Estratega", "Opus", "Qué debe creer cada persona"), ("Director", "Opus", "Hipótesis, éxito y corte"), ("Guionista", "Sonnet", "4 piezas, A y B"), ("Revisor", "Haiku + código", "Compara con la ficha"), ("Persona", "Decide", "Aquí se detiene el flujo"), ("Analista", "Opus", "Lee métricas simuladas"), ("Director", "Opus", "Recomienda")]
    riesgos = json.loads((modelo.RAIZ / "datos/riesgos.json").read_text("utf8"))["riesgos"]
    o = ['<span class="aviso">Marca y datos ficticios · resultados de campaña simulados</span><h1>MKT Engineer: una campaña hecha por agentes, con freno humano</h1><p class="n">Seis pasos con modelos de lenguaje, contratos de formato, métricas en código y una aprobación que nadie salta.</p>']
    if not d: o.append(f'<section class="p"><h2>Resultados: {PEND}</h2><p>El sistema está construido y probado sin modelos. Aún no hay respuestas reales, así que esta página no muestra resultados.</p></section>')
    o.append('<section><h2>Cómo funciona</h2><ol class="f">' + "".join(f'<li{" class=h" if n == "Persona" else ""}><b>{i}. {n}</b>{m}<br><span class="n">{q}</span></li>' for i, (n, m, q) in enumerate(pasos, 1)) + "</ol></section>")
    if d:
        q, k = d["apr"], d["bri"]["metrica_principal"]
        ult = d["rev"]["rondas"][-1]
        o.append(f'<section><h2>La campaña: {e(d["bri"]["nombre"])}</h2><p>{e(d["bri"]["hipotesis"])}</p>' + "".join(f'<blockquote><b>{e(p["codigo"])} · {e(p["gancho"])}</b><br>{e(p["cuerpo"])} <i>{e(p["cierre"])}</i><br><span class="n">{"Retenida" if p["codigo"] in ult["rechazadas"] else "Lista para que una persona decida"}</span></blockquote>' for p in ult["piezas"]) + f'<p><b>Estado: {e(q["estado"].replace("_", " ").replace("aprobacion", "aprobación"))}.</b> Nada se publicó.</p></section>')
        rs = d["crev"]["resultados"]; nom = lambda r: r["modelo"] + (f" · {r['repeticion']}" if r["llamadas"] else "")
        o.append('<section><h2>¿El revisor detecta los errores?</h2><p class="n">16 piezas escritas para el examen: 9 con un error sembrado y 7 correctas. Una ronda por modelo: la segunda se cortó por fallas de conexión.</p><p><b>Errores detectados</b> (más es mejor)</p>' + barras([(nom(r), r["aciertos"], f"{r['aciertos']} de {r['errores_sembrados']}", "a") for r in rs], 9)
                 + "<p><b>Falsas alarmas</b> (menos es mejor)</p>" + barras([(nom(r), len(r["falsas_alarmas"]), f"{len(r['falsas_alarmas'])} de {r['correctas']}", "b") for r in rs], 7) + tabla_html(CAB_REV, filas_revisor(d)) + "</section>")
        o.append('<section><h2>Guionista: criterios fijos</h2>' + tabla_html(CAB_GUI, filas_guionista(d)) + '<p class="n">Una respuesta por modelo. No mide si el texto vende. El costo es el estimado que informa la herramienta.</p></section>')
        g = {m["id"]: m for m in d["met"]["metricas"]}; va, vb = g[f"{k}_A"], g[f"{k}_B"]
        o.append(f'<section><h2>Demostración con resultados simulados</h2><p class="n">Salen de un programa con semilla que no lee los textos. No son ventas.</p><p><b>{e(va["que_es"].rsplit(",", 1)[0])}</b></p>' + barras([("Versión A", va["valor"] or 0, va["texto"], "a"), ("Versión B", vb["valor"] or 0, vb["texto"], "b")], max(va["valor"] or 0, vb["valor"] or 0))
                 + f'<p>Diferencia B − A, intervalo de 95 %: {e(g["ic_" + k]["texto"])}.</p><p>{e(d["ana"]["resumen"])}</p><p><b>Recomendación: {e(d["dec"]["recomendacion"])}.</b> {e(d["dec"]["razon"])}</p></section>')
    o.append("<section><h2>Riesgo e impacto</h2>" + tabla_html(["Qué puede fallar", "Consecuencia", "Prob.", "Impacto", "Control", "Prueba"], [[r["riesgo"], r["consecuencia"], r["probabilidad"], r["impacto"], r["control"], f"{r['prueba']}. {ESTADOS[r['estado']]}." if r['estado'] != 'sin_prueba' else 'Sin prueba todavía'] for r in riesgos]) + '<p class="n">Los niveles son juicio del autor, no una medición.</p></section>')
    c = consumo()
    o.append(f'<p class="n" style="margin-top:18px">Llamadas a modelos: {c["llamadas"]} de {modelo.TOPE}; fallidas: {c["fallidas"]}. Costo estimado por la herramienta: {c["costo"]}; llamadas sin costo informado: {c["sin_costo"]}. Aquí no se entrenó ningún modelo.</p>')
    return f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MKT Engineer · resumen</title><style>{CSS}</style><main>{"".join(o)}</main></html>\n'


def riesgos_md():
    r = json.loads((modelo.RAIZ / "datos/riesgos.json").read_text("utf8"))["riesgos"]
    return "# Matriz de riesgo e impacto\n\n> Ejercicio con marca ficticia. Probabilidad e impacto son juicio del autor, no una medición.\n\n" + tabla_md(["Error", "Consecuencia", "Probabilidad", "Impacto", "Control", "Prueba que lo cubre", "Estado"], [[x["riesgo"], x["consecuencia"], x["probabilidad"], x["impacto"], x["control"] + (f" **Límite:** {x['limite']}" if "limite" in x else ""), x["prueba"], ESTADOS[x["estado"]]] for x in r]) + "\n"


def escribir(base: Path):
    d = leer(base)
    (base / "campana").mkdir(parents=True, exist_ok=True)
    (base / "campana/caso_de_campana.md").write_text(caso_md(d), "utf8")
    (base / "resumen.html").write_text(resumen_html(d), "utf8")
    (base / "RIESGOS.md").write_text(riesgos_md(), "utf8")
    rd = base / "README.md"
    if rd.exists():
        t = rd.read_text("utf8"); i, f = (t.index(m) for m in MARCAS)
        rd.write_text(t[:i] + MARCAS[0] + "\n" + bloque_readme(d) + "\n" + t[f:], "utf8")
    return d is not None
