# MKT Engineer: sistema de agentes de marketing

> Marca, producto y datos **ficticios**. Los resultados de campaña son **simulados**: no son ventas.

Etiquetas: IA aplicada · Agentes · Automatización · Prompts avanzados · Elección de modelos · Evaluación de IA · Análisis de datos · SQL · Python · Riesgo e impacto

**Qué resuelve:** seis pasos con modelos de lenguaje preparan una campaña completa. El código valida cada entrega y calcula las métricas. Una persona decide si se publica.

## Resultados

<!-- resultados:inicio -->
- **Campaña:** «Cablín: cuenta tus cables». Piezas listas para que una persona decida: 4. Retenidas: 0. Estado: pendiente de aprobación. Nada se publicó.
- **Demostración con datos simulados:** métrica principal `tasa_gancho`; B frente a A: +29.7 %; intervalo de 95 %: de +8.12 a +9.47 puntos. Veredicto del analista: confirmada; coincide con el código.
- **Recomendación:** repetir. La decide una persona.

**Examen del revisor**

| Modelo | Repetición | Errores detectados | Omisiones | Falsas alarmas | Tipo correcto | Formato válido | Tiempo | Costo estimado |
|---|---|---|---|---|---|---|---|---|
| reglas en código | 1 | 3 de 9 | C02, C05, C08, C10, C11, C14 | 0 de 7 | 3 de 9 | no aplica | no aplica | no aplica |
| haiku | 1 | 9 de 9 | ninguna | 1 de 7 | 9 de 9 | 2 de 2 | 33 s | US$ 0.0044 |
| sonnet | 1 | 9 de 9 | ninguna | 0 de 7 | 9 de 9 | 2 de 2 | 32.6 s | US$ 0.0642 |
| opus | 1 | 9 de 9 | ninguna | 0 de 7 | 9 de 9 | 2 de 2 | 22 s | US$ 0.0881 |

**Guionista, una respuesta por modelo**

| Modelo | Criterios cumplidos | Criterios que falló | Tiempo | Costo estimado |
|---|---|---|---|---|
| haiku | 4 de 5 | estructura y longitudes pedidas | 35.7 s | US$ 0.0046 |
| sonnet | 4 de 5 | estructura y longitudes pedidas | 22.2 s | US$ 0.0472 |
| opus | 5 de 5 | ninguno | 22.7 s | US$ 0.0807 |

Llamadas usadas: 23 de 30 (18 correctas, 5 fallidas). Costo estimado por la herramienta: US$ 0.5888. Llamadas sin costo informado: 1. La muestra es pequeña: sirve para ver fallas, no para declarar un modelo ganador.
<!-- resultados:fin -->

## Qué encontré al revisar la corrida

1. **Un control se cumplió solo en apariencia.** El contrato exige citar al menos un hecho por pieza. Dos anuncios no hablan del producto, así que no había nada que citar: el guionista agregó un hecho que no usa, y lo dejó anotado. El control debe permitir "no aplica".
2. **La prueba real compara dos aperturas, no cuatro anuncios.** N2-A y N2-B son idénticos a propósito.
3. **El código solo no basta para revisar.** Las reglas detectaron 3 de 9 errores; se les escapan los que no llevan cifras ni palabras prohibidas. Los tres modelos detectaron los 9.
4. **Haiku costó mucho menos y dio una falsa alarma.** Rechazó un anuncio correcto porque omitía una limitación del producto. En este flujo, eso solo cuesta una revisión de más.
5. **La conexión también falla.** Cuatro llamadas se cortaron a mitad de respuesta y una no pudo autenticarse. El registro permitió retomar sin repetir lo ya hecho.

## Dónde ver cada habilidad

| Habilidad | Archivo | Resultado |
|---|---|---|
| Análisis de datos con IA | `src/metricas.sql`, `src/metricas.py`, `prompts/v1/analista.md` | SQL calcula, el modelo interpreta y el contrato rechaza cifras que no coincidan |
| Automatización de tareas | `correr.py`, `src/flujo.py` | Un comando ejecuta la campaña de principio a fin |
| Prompts avanzados | `prompts/v1/` | 6 prompts con rol, criterio, contrato de salida y autocontrol |
| Diseño de soluciones con IA | `src/contratos.py`, `src/modelo.py` | Formato validado, un reintento, tope de 30 llamadas y registro de cada una |
| Elección de modelos | `src/comparar.py` | Mismas tareas para 3 modelos: calidad, tiempo y costo |
| Integración con el negocio | `src/flujo.py` | El flujo se detiene en una aprobación humana |
| Riesgo e impacto | `RIESGOS.md`, `datos/casos_revisor.json` | 11 riesgos; 16 casos de examen, 9 con error sembrado |

## Cómo funciona

```mermaid
flowchart LR
  A[Ficha y dudas] --> B[Estratega<br/>Opus]
  B --> C[Director: brief<br/>Opus]
  C --> D[Guionista<br/>Sonnet]
  D --> E[Revisor<br/>Haiku + reglas en código]
  E -->|rechazada, una vez| D
  E --> F{{Una persona decide}}
  F -.->|demostración aparte| G[Simulador con semilla]
  G --> H[Métricas<br/>SQL y Python]
  H --> I[Analista<br/>Opus]
  I --> J[Director: recomienda<br/>Opus]
```

El criterio de modelos viene de la app: Opus donde un error cuesta una campaña, Sonnet para producir y Haiku para comprobar contra una lista.

## Qué viene de la app y qué se hizo aquí

| De la app original | Hecho para esta versión |
|---|---|
| Los agentes, su orden y el modelo de cada uno | El programa que los ejecuta sin intervención |
| Niveles de conciencia, brief, máximo 3 variables, 5 ganchos | Los prompts versionados y los contratos de formato |
| Nada se publica sin aprobación | El revisor como agente aparte y su examen |
| Predicción antes de medir | El simulador, la comparación de modelos y las pruebas |

La app original es un proyecto en Next.js y Supabase. No hay capturas: su demostración usa una marca real.

## Cómo correrlo

Requiere Python 3 y no instala nada más. Los modelos necesitan Claude Code con sesión iniciada.

```bash
python3 correr.py informe    # rehace el informe, sin modelos
python3 correr.py repetir    # rehace todo desde los registros, sin modelos
python3 correr.py en-vivo    # llama a los modelos; tope de 30 en total
python3 -m unittest discover -s pruebas
```

Las pruebas usan respuestas falsas, rotuladas y en una carpeta temporal. Nunca entran a este README ni al resumen.

## Límites

- La muestra es pequeña: 16 casos y una ronda por modelo. El plan eran dos: la segunda se cortó por fallas de conexión y se descartó antes de ver su puntaje. No alcanza para declarar un modelo ganador.
- Los casos de examen y el prompt del revisor tienen el mismo autor: el examen puede ser más fácil que la realidad.
- El simulador no lee los textos. Su resultado no dice qué anuncio es mejor.
- El intervalo de 95 % es una aproximación normal; con pocos pedidos es poco fiable.
- Las reglas en código solo ven dígitos y una lista corta de palabras.
- El costo es el estimado que informa la herramienta.
- Aquí no se entrena ningún modelo.
