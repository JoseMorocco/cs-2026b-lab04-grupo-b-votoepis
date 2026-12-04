# E6 — Protocolo MCP y costo del catálogo

La sesión E4 dejó [18 mensajes JSON-RPC](trazas/e4/mcp_trafico.jsonl): nueve solicitudes y nueve respuestas. El [diagrama de secuencia](trazas/e4/secuencia.mmd) se generó con `cliente/traza_mcp.py` a partir de esa traza. Muestra el descubrimiento del servidor y del catálogo, dos consultas de estado (la primera devuelve `ELECCION_NO_ENCONTRADA`), una consulta de resultados y la creación de una observación. La aprobación humana de la escritura está registrada por separado en [aprobaciones.jsonl](trazas/e4/aprobaciones.jsonl); no viaja como mensaje MCP y, por ello, no se inventó una flecha de aprobación en el tráfico.

## Tráfico y latencia observados

| Método | Llamadas | Latencia observada (ms) | Promedio (ms) |
|---|---:|---|---:|
| `server/discover` | 1 | 1016.345 | 1016.345 |
| `tools/list` | 1 | 3.069 | 3.069 |
| `resources/list` | 1 | 1.450 | 1.450 |
| `resources/templates/list` | 1 | 1.816 | 1.816 |
| `prompts/list` | 1 | 2.007 | 2.007 |
| `tools/call` | 4 | 2.590; 2.170; 2.192; 49.962 | 14.229 |

Hubo **un error de herramienta**, corregido en el siguiente paso de E4. El inicio del servidor concentra la mayor latencia; las tres primeras llamadas de herramienta rondan 2 ms, mientras que la escritura tarda 49.962 ms. Este último dato incluye el procesamiento del permiso ya disponible y no permite estimar el tiempo que tardó la persona en aprobarlo. La traza guarda mensajes JSON analizados, no los bytes originales del canal; la reconstrucción en JSON compacto UTF-8 suma **12 098 bytes**. Ese valor es reproducible, pero no se presenta como una captura exacta de bytes en el cable.

## Costo de contexto antes y después

Se acortaron únicamente las descripciones de las tres herramientas. Los nombres, esquemas de entrada y salida, anotaciones y número de herramientas permanecen iguales. El resultado se calcula sobre el `tools/list` conservado en E4, sustituyendo sus descripciones por las actuales del servidor.

| Medida del catálogo de tres herramientas | E4, antes | Después | Reducción |
|---|---:|---:|---:|
| Caracteres equivalentes estimados como tokens | 1295 | 1282 | 13 (1.00 %) |

La medida es **una estimación**, `ceil(caracteres Unicode del JSON compacto / 4)`, porque no se conoce el tokenizador del modelo del host. No equivale a un conteo real de tokens facturados. La reducción global es modesta: los esquemas de entrada y salida ocupan la mayor parte del catálogo. El cambio conserva las condiciones que orientan la selección: UUID para `estado_eleccion`, publicación para `resultados_parciales` y aprobación previa para `registrar_observacion`.

La trayectoria registrada de E4 sigue siendo compatible con el catálogo optimizado: sus cuatro llamadas usan los mismos nombres y contratos, y la prueba `test_catalogo_optimizado_reduce_contexto_sin_cambiar_contrato` verifica esto. Esa compatibilidad, por sí sola, no demuestra una nueva elección del agente.

Para comprobar la selección después del cambio, se presentó **solo el catálogo actual** (nombres, firmas y descripciones abreviadas) a un agente independiente, sin darle los nombres esperados ni acceso al repositorio. La [evidencia de las solicitudes y respuestas](trazas/e6/seleccion-modelo.md) conserva las frases probadas. Con el UUID completo en cada petición, eligió `estado_eleccion` para consultar el estado, `resultados_parciales` para los totales publicados y `registrar_observacion` para crear una observación sujeta a aprobación. En una primera prueba, las peticiones segunda y tercera decían «esa elección» sin UUID ni contexto compartido; el agente respondió `NONE` porque faltaba `eleccion_id`. Se corrigió el diseño de la prueba, no el catálogo: cada petición independiente incluyó el UUID. Las tres selecciones finales coinciden con la intención. Esto es una **comprobación puntual de selección por modelo**, no una ejecución nueva de `tools/call` en Gemini CLI ni una garantía estadística de selección para otras frases. La sesión E4 original sí usó `ModeloInteractivo`.

## Reproducción

```bash
python -m agentes.mcp.cliente.traza_mcp \
  --diagrama agentes/mcp/trazas/e4/secuencia.mmd \
  --metricas agentes/mcp/trazas/e4/metricas-e6.json
python -m pytest -q agentes/mcp/pruebas/test_traza_mcp.py
```

El JSON de métricas contiene las latencias individuales, el método de estimación y las descripciones comparadas. La salida se calcula de la traza guardada, sin ejecutar otra escritura ni consumir un permiso humano.
