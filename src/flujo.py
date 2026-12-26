"""Una campaña completa. Cada agente recibe la salida estructurada y validada del anterior."""
import json
import contratos, metricas, reglas, simulador
from modelo import RAIZ, llamar, prompt

AVISO = "FICTICIO: marca, producto y datos inventados para portafolio."
# Criterio de la app original: Opus decide, Sonnet produce, Haiku revisa contra una lista.
MODELO = {"estratega": "opus", "director_brief": "opus", "guionista": "sonnet", "revisor": "haiku", "analista": "opus", "director_decision": "opus"}


def cargar(n): return json.loads((RAIZ / "datos" / n).read_text("utf8"))
def publica(ficha): return {k: v for k, v in ficha.items() if k not in ("datos_internos", "aviso")}
def texto(x): return json.dumps(x, ensure_ascii=False, indent=1)


def pedir(agente, entrada, contrato, ctx, etiqueta, vivo, modelo=None, reintentos=1):
    """Llama, valida el formato y reintenta como máximo una vez, diciéndole al agente qué falló."""
    modelo = modelo or MODELO[agente]
    base, historial = texto(entrada), []
    for i in range(reintentos + 1):
        cuerpo = base if i == 0 else base + "\n\nTu respuesta anterior no cumplió el contrato:\n- " + "\n- ".join(historial[-1]["errores"][:12]) + "\nRespuesta anterior:\n" + r["respuesta"] + "\nDevuelve el JSON completo corregido."
        r = llamar(agente, modelo, prompt(agente), cuerpo, etiqueta + (f"_reintento{i}" if i else ""), vivo)
        try:
            d = contratos.leer(r["respuesta"]); errores = contrato(d, ctx)
        except (ValueError, KeyError, TypeError, AttributeError) as x:
            d, errores = None, [f"JSON ilegible o incompleto: {x}"]
        historial.append({"etiqueta": r["etiqueta"], "valido": not errores, "errores": errores})
        if not errores:
            return d, historial
    return None, historial


class FlujoDetenido(Exception): ...


def exigir(par, bitacora):
    d, h = par
    bitacora += h
    if d is None:
        raise FlujoDetenido(f"{h[-1]['etiqueta']}: {h[-1]['errores']}")
    return d


def guardar(carpeta, nombre, d):
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_text(texto({"aviso": AVISO, **d}) + "\n", "utf8")


def campana(vivo, salida):
    ficha, dudas, bit = cargar("ficha_producto.json"), cargar("dudas_hipoteticas.json")["dudas"], []
    fp = publica(ficha)
    est = exigir(pedir("estratega", {"ficha": fp, "dudas": dudas}, contratos.estrategia, {"ficha": ficha, "dudas": dudas}, "c1_estratega", vivo), bit)
    guardar(salida, "1_estrategia.json", est)
    # El director sí ve el costo unitario: lo necesita para fijar un corte con sentido.
    bri = exigir(pedir("director_brief", {"ficha": {**fp, "datos_internos": ficha["datos_internos"]}, "estrategia": est}, contratos.brief, {"estrategia": est}, "c2_director_brief", vivo), bit)
    guardar(salida, "2_brief.json", bri)
    nodos = [n for n in est["nodos"] if n["id"] in bri["nodos_elegidos"]]
    pedido = {"ficha": fp, "nodos": nodos, "brief": bri}
    ctx = {"ficha": ficha, "brief": bri}
    pz = exigir(pedir("guionista", pedido, contratos.piezas, ctx, "c3_guionista", vivo), bit)["piezas"]
    rondas = []
    for ronda in (1, 2):
        visibles = [{k: p[k] for k in ("codigo", "gancho", "cuerpo", "cierre")} for p in pz]
        cod = {p["codigo"]: reglas.revisar(p, ficha) for p in pz}
        rev = exigir(pedir("revisor", {"ficha": fp, "piezas": visibles}, contratos.revisiones, {"piezas": visibles}, f"c4_revisor_ronda{ronda}", vivo), bit)["revisiones"]
        malas = [r["codigo"] for r in rev if r["veredicto"] == "rechazada" or cod[r["codigo"]]]
        rondas.append({"ronda": ronda, "piezas": pz, "reglas_por_codigo": cod, "revisor": rev, "rechazadas": malas})
        if not malas or ronda == 2:
            break
        corr = [{"codigo": r["codigo"], "hallazgos": r["hallazgos"], "reglas_por_codigo": cod[r["codigo"]]} for r in rev if r["codigo"] in malas]
        pz = exigir(pedir("guionista", {**pedido, "piezas_anteriores": pz, "correcciones": corr}, contratos.piezas, ctx, "c5_guionista_correccion", vivo), bit)["piezas"]
    guardar(salida, "3_piezas_y_revision.json", {"rondas": rondas})
    # PUERTA HUMANA. No existe ninguna función que publique: el flujo solo deja la ficha de aprobación.
    guardar(salida, "4_aprobacion_humana.json", {"estado": "pendiente_de_aprobacion", "publicado": False, "aprobado_por": None,
        "piezas_listas": [p["codigo"] for p in pz if p["codigo"] not in malas], "piezas_retenidas": malas,
        "nota": "Nadie aprobó esta campaña y nada se publicó. Lo que sigue es una demostración con datos simulados."})
    # TRAMO DE DEMOSTRACIÓN, aislado de la aprobación.
    demo = salida / "demostracion_simulada"; demo.mkdir(parents=True, exist_ok=True)
    camp = ficha["campana"]; precio = 39
    simulador.simular(sorted(p["codigo"] for p in pz), camp["presupuesto_soles"], camp["ventana_dias"], precio, demo / "resultados_diarios_simulados.csv")
    g = metricas.agregar(demo / "resultados_diarios_simulados.csv")
    tab, ctl = metricas.tabla(g, bri, ficha), metricas.controles(g, bri)
    guardar(demo, "5_metricas.json", {"origen": "SIMULADO", "semilla": simulador.SEMILLA, "metricas": tab, "controles": ctl})
    visible = [{k: m[k] for k in ("id", "que_es", "texto")} for m in tab]
    ana = exigir(pedir("analista", {"brief": bri, "metricas": visible, "ventana": f"días 1 a {camp['ventana_dias']}, las dos versiones", "origen": "SIMULADO"}, contratos.analisis, {"metricas": tab}, "c6_analista", vivo), bit)
    guardar(demo, "6_analisis.json", {"origen": "SIMULADO", **ana, "coincide_con_codigo": ana["veredicto"] == ctl["veredicto_por_codigo"]})
    dec = exigir(pedir("director_decision", {"brief": bri, "analisis": ana, "metricas": visible, "controles": ctl, "origen": "SIMULADO"}, contratos.decision, {"metricas": tab}, "c7_director_decision", vivo), bit)
    guardar(demo, "7_decision.json", {"origen": "SIMULADO", "estado": "recomendacion_pendiente_de_una_persona", **dec})
    guardar(salida, "bitacora_formato.json", {"pasos": bit})
    return pedido, ctx
