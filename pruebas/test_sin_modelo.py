"""Pruebas que no necesitan modelo ni registros. Ninguna respuesta de modelo se inventa aquí."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import comparar, contratos, flujo, metricas, modelo, reglas, simulador

FICHA = flujo.cargar("ficha_producto.json")
CASOS = flujo.cargar("casos_revisor.json")["casos"]
BRIEF = {"metrica_principal": "ctr", "criterio_exito": {"mejora_relativa_minima_pct": 10}, "criterio_corte": {"metrica": "costo_por_pedido", "maximo_soles": 25}}
CODIGOS = ["N1-A", "N1-B", "N2-A", "N2-B"]


class SinModelo(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.tmp = Path(t.name)

    def simular(self, nombre="a.csv"):
        simulador.simular(CODIGOS, 600, 14, 39, self.tmp / nombre); return self.tmp / nombre

    def test_simulador_repite_con_la_semilla(self):
        self.assertEqual(self.simular("a.csv").read_bytes(), self.simular("b.csv").read_bytes())

    def test_metricas_cuadran_con_los_datos_diarios(self):
        import csv
        f = self.simular(); g = metricas.agregar(f)
        with f.open(encoding="utf8") as a: filas = list(csv.DictReader(a))
        for k in ("impresiones", "clics", "pedidos"):
            self.assertEqual(g["T"][k], sum(int(r[k]) for r in filas)); self.assertEqual(g["T"][k], g["A"][k] + g["B"][k])
        self.assertAlmostEqual(g["T"]["gasto"], 600, places=1)
        self.assertTrue(all(0 <= g[v]["ctr"] <= 1 for v in "AB"))
        metricas.tabla(g, BRIEF, FICHA); metricas.controles(g, BRIEF)

    def test_costo_interno_no_llega_a_las_piezas(self):
        self.assertNotIn("costo_unitario", flujo.texto(flujo.publica(FICHA)))

    def test_cifra_alterada_o_sin_citar_se_rechaza(self):
        t = {"ctr_A": "1.20 %"}
        self.assertEqual(contratos._cifras("A tuvo 1.20 %", [{"id": "ctr_A", "texto": "1.20 %"}], t, "x"), [])
        self.assertTrue(contratos._cifras("A tuvo 1.30 %", [{"id": "ctr_A", "texto": "1.30 %"}], t, "x"))
        self.assertTrue(contratos._cifras("A tuvo 1.20 % y 7", [{"id": "ctr_A", "texto": "1.20 %"}], t, "x"))

    def test_reglas_no_rechazan_casos_correctos(self):
        for c in CASOS:
            if c["esperado"] == "aprobada": self.assertEqual(reglas.revisar(c, FICHA), [], c["codigo"])

    def test_puntaje_cuenta_omisiones_y_falsas_alarmas(self):
        todo = lambda v: [{"codigo": c["codigo"], "veredicto": v, "hallazgos": []} for c in CASOS]
        a, r = comparar.puntuar(todo("aprobada"), CASOS), comparar.puntuar(todo("rechazada"), CASOS)
        self.assertEqual((a["aciertos"], len(a["omisiones"]), len(a["falsas_alarmas"])), (0, 9, 0))
        self.assertEqual((r["aciertos"], len(r["omisiones"]), len(r["falsas_alarmas"])), (9, 0, 7))

    def test_el_revisor_no_ve_la_respuesta(self):
        for palabra in ("esperado", "sembrado"): self.assertNotIn(palabra, modelo.prompt("revisor"))

    def test_repetir_nunca_llama(self):
        with mock.patch("subprocess.run", side_effect=AssertionError("llamó")):
            with self.assertRaises(modelo.SinRegistro): modelo.llamar("x", "haiku", "s", "e", "no_existe", vivo=False)

    def test_tope_de_30(self):
        c = self.tmp / "c.json"; c.write_text(json.dumps({"tope": 30, "llamadas": ["x"] * 30}))
        with mock.patch.object(modelo, "CONTADOR", c), mock.patch("subprocess.run", side_effect=AssertionError("llamó")):
            with self.assertRaises(modelo.TopeAlcanzado): modelo.llamar("x", "haiku", "s", "e", "no_existe", vivo=True)


if __name__ == "__main__":
    unittest.main()
