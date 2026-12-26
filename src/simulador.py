"""Simulador con semilla. NO son ventas reales. No lee el texto de las piezas: su resultado no dice si un anuncio es bueno."""
import csv, random
from pathlib import Path

SEMILLA = 20261226
CPM_SOLES = 8.0            # supuesto del simulador
BASE = {"tasa_gancho": 0.28, "ctr": 0.012, "tasa_pedido": 0.03}  # supuestos del simulador, no promedios de industria


def simular(codigos, presupuesto, dias, precio, destino: Path):
    rng = random.Random(SEMILLA)
    binom = lambda n, p: sum(rng.random() < p for _ in range(n))
    gasto_dia = presupuesto / len(codigos) / dias
    # Efecto oculto de la versión B: se sortea una vez, igual para todas las piezas B.
    efecto_b = {k: rng.uniform(0.8, 1.35) for k in BASE}
    propio = {c: rng.uniform(0.92, 1.08) for c in codigos}
    filas = []
    for d in range(1, dias + 1):
        for c in codigos:
            m = {k: BASE[k] * propio[c] * (efecto_b[k] if c.endswith("B") else 1) for k in BASE}
            imp = round(gasto_dia / CPM_SOLES * 1000 * rng.uniform(0.85, 1.15))
            clics = binom(imp, m["ctr"])
            pedidos = binom(clics, m["tasa_pedido"])
            filas.append([d, c, c.split("-")[0], c[-1], imp, binom(imp, m["tasa_gancho"]), clics, pedidos,
                          round(gasto_dia, 4), pedidos * precio, "SIMULADO"])
    with destino.open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("dia codigo nodo version impresiones vistas_3s clics pedidos gasto_soles ventas_soles origen".split())
        w.writerows(filas)
    return filas
