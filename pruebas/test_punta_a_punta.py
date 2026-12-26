"""Flujo completo con respuestas de JUGUETE, FALSAS, escritas por este archivo. No son de ningún modelo.
Todo ocurre en una carpeta temporal que se borra: no toca registros/, campana/, resultados/, README ni resumen."""
import hashlib, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
import comparar, correr, metricas, modelo

J = "JUGUETE FALSO"


def foto():
    return {str(p.relative_to(RAIZ)): hashlib.sha256(p.read_bytes()).hexdigest() for p in RAIZ.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def respuesta(sistema, entrada):
    d = json.JSONDecoder().raw_decode(entrada)[0]
    if "Agente: Estratega" in sistema:
        return {"angulo": dict.fromkeys(("situacion", "deseo", "creencia_actual", "que_la_rompe"), J), "nodos": [{"id": f"N{i}", "nivel": i, "rol": "objecion", "objetivo": J, "duda": None, "hechos": ["H04"]} for i in range(1, 5)], "lo_que_no_sabemos": [J, J]}
    if "(brief)" in sistema:
        return {"nombre": J, "hipotesis": J, "experimento": {"variable": J, "control_A": J, "variante_B": J}, "variables_flexibles": [J], "variables_fijas": [J], "nodos_elegidos": ["N1", "N2"], "metrica_principal": "ctr", "criterio_exito": {"mejora_relativa_minima_pct": 10}, "criterio_corte": {"metrica": "costo_por_pedido", "maximo_soles": 25}, "prediccion": {"mejora_relativa_esperada_pct": 12, "confianza_pct": 50}, "origen_umbrales": J, "instrucciones_guionista": [J, J], "riesgos": [J]}
    if "Agente: Guionista" in sistema:
        if "no cumplió el contrato" not in entrada and "correcciones" not in d: return {"piezas": []}  # formato roto a propósito
        malo = "" if "correcciones" in d else " Dura mil años."
        return {"piezas": [{"codigo": f"{n}-{v}", "nodo": n, "version": v, "ganchos": [f"Gancho de juguete {x}" for x in "abcde"], "gancho": "Gancho de juguete a", "cuerpo": "Texto falso de juguete para probar el flujo sin ningún modelo, con palabras suficientes para el contrato." + malo * (v == "B"), "cierre": "Cierre de juguete.", "hechos": ["H04"], "tier": "A", "prediccion": J} for n in d["brief"]["nodos_elegidos"] for v in "AB"]}
    if "Agente: Revisor" in sistema:
        return {"revisiones": [{"codigo": p["codigo"], "veredicto": "rechazada" if "mil años" in p["cuerpo"] else "aprobada", "hallazgos": [{"tipo": "promesa_falsa", "cita": "Dura mil años.", "motivo": J, "hecho": None}] if "mil años" in p["cuerpo"] else []} for p in d["piezas"]]}
    m = {x["id"]: x["texto"] for x in d["metricas"]}
    cita = lambda i: {"id": i, "texto": m[i]}
    if "Jefe de growth" in sistema:
        return {"resumen": J, "lecturas": [{"afirmacion": f"{J}: {m[i]}", "cifras": [cita(i)]} for i in ("ctr_A", "ctr_B", "ic_ctr")], "veredicto": "no_concluyente", "lista_de_control": dict.fromkeys(("misma_ventana", "respondi_todo", "sin_umbrales_inventados", "tasas_posibles"), True), "que_falta": [J]}
    return {"recomendacion": "corregir", "razon": f"{J}: {m['ctr_A']}", "cifras": [cita("ctr_A")], "siguiente_experimento": dict.fromkeys(("variable", "control", "variante", "por_que"), J), "que_debe_decidir_la_persona": [J], "riesgo_si_me_equivoco": J}


def falso_claude(orden, input, **_):
    r = respuesta(orden[orden.index("--system-prompt") + 1], input)
    return SimpleNamespace(returncode=0, stderr="", stdout=json.dumps({"result": json.dumps(r, ensure_ascii=False), "total_cost_usd": 0.001, "num_turns": 1, "usage": {}, "modelUsage": {J: {}}}))


class PuntaAPunta(unittest.TestCase):
    def setUp(self):
        self.antes = foto()
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.tmp = Path(t.name)
        (self.tmp / "registros/llamadas").mkdir(parents=True)
        for k, v in (("REG", self.tmp / "registros/llamadas"), ("CONTADOR", self.tmp / "registros/contador.json"), ("AVISO", J)):
            p = mock.patch.object(modelo, k, v); p.start(); self.addCleanup(p.stop)
        shutil.copy(RAIZ / "README.md", self.tmp / "README.md")

    def tearDown(self): self.assertEqual(self.antes, foto(), "la prueba tocó archivos reales")

    def json(self, r): return json.loads((self.tmp / r).read_text("utf8"))

    def test_punta_a_punta(self):
        with mock.patch("builtins.print"), mock.patch("subprocess.run", side_effect=falso_claude):
            cod, msj = correr.principal("en-vivo", self.tmp)
        self.assertEqual(cod, 0, msj)
        n = len(modelo.leer_contador()["llamadas"])
        # 8 de campaña con una corrección + 1 reintento de formato + 2 del guionista + el examen del revisor
        self.assertEqual(n, 11 + 6 * comparar.REPETICIONES)  # cada ronda del examen suma 3 modelos x 2 lotes
        rondas = self.json("campana/3_piezas_y_revision.json")["rondas"]
        self.assertEqual([r["rechazadas"] for r in rondas], [["N1-B", "N2-B"], []])
        a = self.json("campana/4_aprobacion_humana.json")
        self.assertEqual((a["estado"], a["publicado"], a["aprobado_por"]), ("pendiente_de_aprobacion", False, None))
        dem = self.tmp / "campana/demostracion_simulada"
        for f in dem.iterdir(): self.assertIn("SIMULADO", f.read_text("utf8"))
        self.assertTrue(all(l.endswith("SIMULADO") for l in (dem / "resultados_diarios_simulados.csv").read_text("utf8").split()[1:]))
        self.assertNotIn("pendiente de corrida real", (self.tmp / "README.md").read_text("utf8"))
        rutas = [p for p in self.tmp.rglob("*") if p.is_file()]
        uno = {p: p.read_bytes() for p in rutas}
        with mock.patch("subprocess.run", side_effect=AssertionError("llamó")):
            self.assertEqual(correr.principal("repetir", self.tmp)[0], 0)
        self.assertEqual(uno, {p: p.read_bytes() for p in rutas}, "repetir debe dar los mismos archivos")

    def test_dos_formatos_rotos_detienen(self):
        roto = lambda *a, **k: SimpleNamespace(returncode=0, stderr="", stdout=json.dumps({"result": "no soy JSON", "total_cost_usd": 0.001}))
        with mock.patch("builtins.print"), mock.patch("subprocess.run", side_effect=roto):
            cod, msj = correr.principal("en-vivo", self.tmp)
        self.assertEqual((cod, len(modelo.leer_contador()["llamadas"])), (1, 2)); self.assertIn("detenida", msj)

    def test_falla_guarda_tiempo_y_costo(self):
        con = SimpleNamespace(returncode=1, stderr="", stdout=json.dumps({"is_error": True, "result": "403 de juguete", "total_cost_usd": 0.02}))
        for efecto, costo in ((con, 0.02), (SimpleNamespace(returncode=1, stderr="x", stdout="nada"), None), (subprocess.TimeoutExpired("claude", 600), None)):
            with mock.patch("subprocess.run", side_effect=[efecto]):
                with self.assertRaises(modelo.FallaModelo): modelo.llamar("x", "haiku", "s", "e", "falla", vivo=True)
            u = modelo.leer_contador()["llamadas"][-1]
            self.assertEqual((u["estado"], u["costo_usd_estimado"]), ("falla", costo)); self.assertIsInstance(u["segundos"], float)
        self.assertFalse(list(modelo.REG.iterdir()), "una falla no deja respuesta registrada")

    def test_repetir_sin_registros_lo_dice(self):
        cod, msj = correr.principal("repetir", self.tmp)
        self.assertEqual(cod, 1); self.assertIn("Falta la corrida real", msj)

    def test_nada_de_juguete_en_lo_real(self):
        for p in [RAIZ / "README.md", RAIZ / "resumen.html", *(RAIZ / "registros").rglob("*.json"), *(RAIZ / "campana").rglob("*.*"), *(RAIZ / "resultados").rglob("*.json")]:
            self.assertNotIn(J, p.read_text("utf8"), p.name)

    def test_veredicto_por_codigo(self):
        b = {"metrica_principal": "ctr", "criterio_exito": {"mejora_relativa_minima_pct": 10}, "criterio_corte": {"maximo_soles": 25}}
        def ver(ca, cb, n): return metricas.controles({**{v: {"impresiones": n, "clics": c, "ctr": c / n, "costo_por_pedido": 10} for v, c in (("A", ca), ("B", cb))}, "T": {"costo_por_pedido": 10}}, b)["veredicto_por_codigo"]
        self.assertEqual([ver(1000, 1300, 100000), ver(1000, 900, 100000), ver(10, 12, 1000)], ["confirmada", "refutada", "no_concluyente"])


if __name__ == "__main__":
    unittest.main()
