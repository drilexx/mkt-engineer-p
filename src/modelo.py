"""Única puerta al modelo. Llama a `claude -p`, cuenta, registra y permite repetir desde los registros."""
import hashlib, json, os, subprocess, tempfile, time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REG = RAIZ / "registros" / "llamadas"
CONTADOR = RAIZ / "registros" / "contador.json"
TOPE = 30
AVISO = "FICTICIO: marca y datos inventados. La respuesta del modelo es real."
MODELOS = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5"}


class SinRegistro(Exception): ...
class TopeAlcanzado(Exception): ...
class FallaModelo(Exception): ...


def prompt(nombre, version="v1"):
    return (RAIZ / "prompts" / version / f"{nombre}.md").read_text("utf8")


def leer_contador():
    return json.loads(CONTADOR.read_text("utf8")) if CONTADOR.exists() else {"tope": TOPE, "llamadas": []}


def _guardar_contador(c):
    CONTADOR.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", "utf8")


def _contar(etiqueta, modelo):
    """Anota la llamada ANTES de hacerla: una que falla también cuenta."""
    c = leer_contador()
    if len(c["llamadas"]) >= TOPE:
        raise TopeAlcanzado(f"Tope de {TOPE} llamadas alcanzado")
    c["llamadas"].append({"n": len(c["llamadas"]) + 1, "etiqueta": etiqueta, "modelo": modelo, "estado": "en_curso", "segundos": None, "costo_usd_estimado": None})
    _guardar_contador(c)
    return len(c["llamadas"])


def _cerrar(n, **datos):
    """Completa la anotación con tiempo y costo, salga bien o mal."""
    c = leer_contador()
    c["llamadas"][n - 1].update(datos)
    _guardar_contador(c)


def llamar(agente, modelo, sistema, entrada, etiqueta, vivo):
    """Devuelve el registro de la llamada. Con vivo=False solo lee registros: nunca toca el modelo."""
    huella = hashlib.sha256("\x00".join([modelo, sistema, entrada, etiqueta]).encode()).hexdigest()[:16]
    archivo = REG / f"{etiqueta}.json"
    if archivo.exists():
        r = json.loads(archivo.read_text("utf8"))
        if r["huella"] == huella:
            return r
        if not vivo:
            raise SinRegistro(f"{etiqueta}: el prompt o la entrada cambiaron desde la corrida guardada")
    if not vivo:
        raise SinRegistro(f"No hay registro de {etiqueta}")
    n = _contar(etiqueta, MODELOS[modelo])
    orden = ["claude", "-p", "--model", MODELOS[modelo], "--output-format", "json", "--tools", "",
             "--strict-mcp-config", "--safe-mode", "--disable-slash-commands", "--no-session-persistence",
             "--system-prompt", sistema]
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    d, falla, t0 = {}, None, time.time()
    try:
        with tempfile.TemporaryDirectory() as vacia:  # carpeta vacía: el agente no ve ningún archivo
            p = subprocess.run(orden, input=entrada, capture_output=True, text=True, cwd=vacia, env=env, timeout=600)
        try:
            d = json.loads(p.stdout)
            if not isinstance(d, dict): d, falla = {}, "salida con otra forma"
        except json.JSONDecodeError:
            falla = f"salida ilegible (código {p.returncode}) {p.stderr[:200]}"
        if not falla and (p.returncode or d.get("is_error") or not isinstance(d.get("result"), str)):
            falla = str(d.get("result") or f"código {p.returncode}")[:300]
    except subprocess.TimeoutExpired:
        falla = "sin respuesta en 600 segundos"
    except OSError as x:
        falla = f"no se pudo ejecutar claude: {type(x).__name__}"
    seg = round(time.time() - t0, 1)
    # costo None = la herramienta no lo informó; no es lo mismo que cero.
    _cerrar(n, estado="falla" if falla else "ok", segundos=seg, costo_usd_estimado=d.get("total_cost_usd"), **({"error": falla} if falla else {}))
    if falla:
        raise FallaModelo(f"{etiqueta}: {falla}")
    u = d.get("usage", {})
    r = {"aviso": AVISO, "llamada": n, "etiqueta": etiqueta, "agente": agente, "modelo_pedido": MODELOS[modelo],
         "modelos_reportados": sorted(d.get("modelUsage", {})), "huella": huella, "segundos": seg,
         "costo_usd_estimado": d.get("total_cost_usd"), "turnos": d.get("num_turns"),
         "tokens": {"entrada": u.get("input_tokens"), "cache_creada": u.get("cache_creation_input_tokens"),
                    "cache_leida": u.get("cache_read_input_tokens"), "salida": u.get("output_tokens")},
         "sistema": sistema, "entrada": entrada, "respuesta": d["result"]}
    archivo.write_text(json.dumps(r, ensure_ascii=False, indent=1), "utf8")
    print(f"[{n}/{TOPE}] {etiqueta} {seg:.0f}s US$ {r['costo_usd_estimado']}", flush=True)
    return r
