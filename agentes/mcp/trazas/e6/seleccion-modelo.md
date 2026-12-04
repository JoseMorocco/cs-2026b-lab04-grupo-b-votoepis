# E6 — Comprobación puntual de selección con el catálogo abreviado

Se presentó a un agente independiente (`gpt-6-luna`, razonamiento alto) solo el catálogo actual y tres solicitudes. No tuvo acceso al repositorio ni se le indicaron las herramientas esperadas. Esta comprobación evalúa la selección por lenguaje natural; no ejecuta MCP ni reemplaza las pruebas del servidor.

| Herramienta | Firma y descripción presentada |
|---|---|
| `estado_eleccion` | `(eleccion_id: str)` — «Consulta el estado de una elección UUID; no revela datos de votantes.» |
| `resultados_parciales` | `(eleccion_id: str)` — «Consulta totales verificados solo si la elección está PUBLICADA.» |
| `registrar_observacion` | `(eleccion_id: str, categoria: str, titulo: str, detalle: str)` — «Crea una observación tras aprobar sus argumentos; no altera votos.» |

El encargo fue elegir una sola herramienta o `NONE` para cada solicitud, de forma independiente, usando únicamente esas firmas y descripciones.

| Solicitud presentada | Selección devuelta |
|---|---|
| «¿En qué estado se encuentra la elección `00000000-0000-0000-0000-000000000069`?» | `estado_eleccion` |
| «Dame los totales verificados de la elección publicada `00000000-0000-0000-0000-000000000069`.» | `resultados_parciales` |
| «Registra una observación para la elección `00000000-0000-0000-0000-000000000069` con categoría incidencia, título Acta y detalle Acta incompleta, siempre que una persona apruebe antes de crearla.» | `registrar_observacion` |

**Control de interpretación:** una primera formulación omitió el UUID en las solicitudes segunda y tercera y dijo «esa elección», aunque se pidió tratarlas independientemente. El agente respondió `NONE` en ambas por faltar `eleccion_id`. Se repitió con el UUID explícito; la tabla recoge esa segunda ejecución. No se modificaron las descripciones entre ejecuciones.

**Límite:** el resultado son tres decisiones puntuales de un modelo con el catálogo abreviado, no una frecuencia de aciertos ni una nueva traza de llamadas MCP en Gemini CLI. La aprobación mencionada en la tercera solicitud no se concedió ni se creó ninguna observación.
