"""python3 correr.py informe   -> rehace el informe con lo que haya; no llama al modelo
python3 correr.py repetir   -> rehace todo desde los registros; no llama al modelo
python3 correr.py en-vivo   -> llama a `claude -p` para lo que no tenga registro (tope: 30 en total)
"""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
import comparar, flujo, informe, modelo  # noqa: E402


def todo(vivo, base):
    pedido, ctx = flujo.campana(vivo, base / "campana")
    comparar.correr(vivo, base / "resultados", pedido, ctx)
    return informe.escribir(base)


def principal(modo, base):
    """Devuelve (código de salida, mensaje). El mensaje dice solo lo que de verdad ocurrió."""
    usadas = lambda: f"Llamadas usadas: {len(modelo.leer_contador()['llamadas'])} de {modelo.TOPE}."
    try:
        completo = informe.escribir(base) if modo == "informe" else todo(modo == "en-vivo", base)
    except modelo.SinRegistro as x:
        return 1, f"No se puede repetir: {x}. Falta la corrida real. No se llamó a ningún modelo."
    except (modelo.FallaModelo, modelo.TopeAlcanzado, flujo.FlujoDetenido) as x:
        return 1, f"Corrida detenida: {x}\n{usadas()} Lo ya registrado se conserva y se reutiliza al volver a correr. El informe no se actualizó."
    if not completo:
        return 0, f"Informe escrito SIN resultados: pendiente de corrida real. {usadas()}"
    return 0, f"Listo: campana/, resultados/, resumen.html y README.md actualizados. {usadas()} Nada se publicó: la campaña espera la aprobación de una persona."


if __name__ == "__main__":
    if sys.argv[1:] not in (["informe"], ["repetir"], ["en-vivo"]):
        sys.exit(__doc__)
    codigo, mensaje = principal(sys.argv[1], RAIZ)
    print(mensaje); sys.exit(codigo)
