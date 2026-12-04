# E7 — Bitácora de interacciones con asistentes

Las primeras cinco consultas son las interacciones E5 conservadas con Gemini como host MCP. La sexta documenta una sugerencia de código de esta etapa que debió corregirse. No se atribuyen a personas distintas ni se inventan respuestas del host.

| N.º | Solicitud o propuesta | Respuesta observada y revisión | Evidencia |
|---:|---|---|---|
| 1 | Consultar el estado de la elección de demostración mediante `estado_eleccion`. | Gemini invocó esa herramienta y respondió `PUBLICADA`. | `pruebas/e5/01-estado.json`, `uso-en-host.md`. |
| 2 | Consultar los totales y la huella mediante `resultados_parciales`. | Invocó la herramienta correcta y devolvió 3 votos y la huella registrada. | `pruebas/e5/02-totales.json`. |
| 3 | Consultar un UUID canónico pero inexistente. | La herramienta devolvió `ELECCION_NO_ENCONTRADA`; el host informó el error sin inventar un estado. | `pruebas/e5/03-error.json`. |
| 4 | Obtener el prompt `/criterios_aceptacion_v3` para una historia. | El host usó `prompts/get` y devolvió criterios con dos escenarios; no fue una llamada de herramienta. | `pruebas/e5/04-prompt.json`, `trazas/e5/mcp_prompt.jsonl`. |
| 5 | Registrar una observación con los argumentos aprobados. | El host invocó `registrar_observacion`; el autorizador consumió el permiso de una sola vez y se creó el registro sin sobrescribir otro. | `pruebas/e5/05-escritura.json`, `trazas/e5/aprobaciones.jsonl`. |
| 6 | Generar el analizador de la traza E4 para E6. | La primera propuesta del asistente dejó `analizar` con complejidad ciclomática 13, sobre el límite 10. La comprobación con Radon lo detectó; se separó la extracción de solicitudes y la función quedó dentro del límite, con dos pruebas E6 en verde. | `cliente/traza_mcp.py`, `pruebas/test_traza_mcp.py`, `scripts/validar_complejidad.py`. |

La corrección 6 demuestra por qué revisamos una sugerencia de código antes de aceptarla. El analizador conserva una limitación explícita: estima tokens por caracteres y reconstruye bytes desde JSON analizado, sin presentarlos como mediciones exactas del modelo o del canal original.
