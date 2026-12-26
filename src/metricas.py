"""Todas las cifras salen de aquí (SQL y Python). El modelo solo las lee."""
import csv, math, sqlite3
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PARTES = {"tasa_gancho": ("vistas_3s", "impresiones"), "ctr": ("clics", "impresiones"), "tasa_pedido": ("pedidos", "clics")}
NOMBRE = {"tasa_gancho": "Tasa de gancho (vistas de 3 s / impresiones)", "ctr": "CTR (clics / impresiones)", "tasa_pedido": "Tasa de pedido (pedidos / clics)"}


def agregar(csv_diario: Path):
    db = sqlite3.connect(":memory:"); db.row_factory = sqlite3.Row
    with csv_diario.open(encoding="utf8") as f:
        filas = list(csv.DictReader(f))
    db.execute("CREATE TABLE diario (dia INT, codigo TEXT, nodo TEXT, version TEXT, impresiones INT, vistas_3s INT, clics INT, pedidos INT, gasto_soles REAL, ventas_soles REAL, origen TEXT)")
    db.executemany(f"INSERT INTO diario VALUES ({','.join('?' * 11)})", [list(r.values()) for r in filas])
    g = {r["grupo"]: dict(r) for r in db.execute((AQUI / "metricas.sql").read_text("utf8"))}
    db.close()
    return g


def comparar(g, metrica):
    """Diferencia B - A con intervalo de 95 % (aproximación normal). También en % relativo a A."""
    x, n = PARTES[metrica]
    (xa, na), (xb, nb) = [(g[v][x], g[v][n]) for v in "AB"]
    pa, pb = xa / na, xb / nb
    ee = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    d = pb - pa
    return {"dif": d, "inf": d - 1.96 * ee, "sup": d + 1.96 * ee, "rel": 100 * d / pa}


def tabla(g, brief, ficha):
    pct = lambda v, k=2: f"{100 * v:.{k}f} %"
    s = lambda v: f"S/ {v:,.2f}"
    margen = ficha_margen(ficha)
    m = []
    def add(i, que, valor, texto): m.append({"id": i, "que_es": que, "valor": valor, "texto": texto})
    for v, nom in (("A", "versión A"), ("B", "versión B"), ("T", "total")):
        r = g[v]
        for k in ("impresiones", "clics", "pedidos"): add(f"{k}_{v}", f"{k}, {nom}", r[k], f"{r[k]:,}")
        for k in PARTES: add(f"{k}_{v}", f"{NOMBRE[k]}, {nom}", r[k], pct(r[k]) if r[k] is not None else "sin dato")
        add(f"costo_por_pedido_{v}", f"gasto / pedidos, {nom}", r["costo_por_pedido"], s(r["costo_por_pedido"]) if r["pedidos"] else "sin pedidos")
    t = g["T"]
    add("gasto_T", "gasto total", t["gasto"], s(t["gasto"]))
    add("ventas_T", "ventas simuladas", t["ventas"], s(t["ventas"]))
    add("roas_T", "ventas / gasto", t["roas"], f"{t['roas']:.2f}")
    add("margen_unitario", "precio - costo unitario, antes de anuncios", margen, s(margen))
    neto = t["pedidos"] * margen - t["gasto"]
    add("resultado_T", "margen de los pedidos - gasto en anuncios", neto, ("-" if neto < 0 else "") + s(abs(neto)))
    for k in PARTES:
        c = comparar(g, k)
        add(f"mejora_{k}", f"{NOMBRE[k]}: B frente a A, en % relativo", c["rel"], f"{c['rel']:+.1f} %")
        add(f"ic_{k}", f"{NOMBRE[k]}: diferencia B - A, intervalo de 95 % en puntos porcentuales", [c["inf"], c["sup"]], f"de {100*c['inf']:+.2f} a {100*c['sup']:+.2f} puntos")
    add("umbral_exito", "mejora relativa mínima fijada en el brief", brief["criterio_exito"]["mejora_relativa_minima_pct"], f"{brief['criterio_exito']['mejora_relativa_minima_pct']:g} %")
    add("umbral_corte", "costo por pedido máximo fijado en el brief", brief["criterio_corte"]["maximo_soles"], s(brief["criterio_corte"]["maximo_soles"]))
    return m


def ficha_margen(ficha):
    precio = float(next(h["hecho"] for h in ficha["hechos_publicables"] if h["id"] == "H07").split("S/ ")[1].rstrip("."))
    return precio - ficha["datos_internos"]["costo_unitario_soles"]


def controles(g, brief):
    """Aplica en código los criterios que el brief escribió antes de medir."""
    k = brief["metrica_principal"]; c = comparar(g, k); minimo = brief["criterio_exito"]["mejora_relativa_minima_pct"]
    pa = g["A"][k]
    if c["rel"] >= minimo and c["inf"] > 0: v = "confirmada"
    elif 100 * c["sup"] / pa < minimo: v = "refutada"
    else: v = "no_concluyente"
    maximo = brief["criterio_corte"]["maximo_soles"]
    corte = {x: (g[x]["costo_por_pedido"] is None or g[x]["costo_por_pedido"] > maximo) for x in "ABT"}
    return {"metrica": k, "veredicto_por_codigo": v, "supera_costo_maximo": corte}
