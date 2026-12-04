# E7 — Auditoría y seguridad del servidor MCP

El auditor se ejecutó antes de conectar el servidor de terceros a cualquier host. Analizó su catálogo JSON exportado **sin arrancar el proceso de terceros**; no llamó a `clima_majes` ni entregó al modelo el texto del catálogo. `--trusted-local` solo permite obtener `tools/list` de un servidor propio revisado. El resultado completo y los códigos de salida están en [auditoria-e7.md](pruebas/auditoria-e7.md).

| Control | Estado y evidencia |
|---|---|
| Mínimo privilegio | Conforme al catálogo: tres herramientas, una sola escritura (`registrar_observacion`). No hay herramientas para votar, cambiar estados, borrar registros ni ejecutar comandos. `diseno/catalogo-mcp.md` y `servidor_mcp/votoepis_mcp.py`. |
| Validación de entradas | `contratos.py` usa Pydantic estricto, UUID canónico, longitudes máximas y categorías cerradas; `ServidorMCP.call_tool` valida antes del filtrado de argumentos del SDK. Las pruebas de contrato están en `pruebas/test_servidor_mcp.py`. |
| Rutas seguras en recursos | `contexto.adr` acepta solo tres dígitos de una lista fija; `leer_documento` rechaza enlaces, exige archivo regular y comprueba la raíz. Las pruebas de rutas están en `pruebas/test_servidor_mcp.py`. |
| Ausencia de secretos | No se encontraron patrones de tokens, claves privadas o asignaciones de API key en los archivos MCP y configuraciones de host rastreados. El servidor no pide credenciales en su catálogo. Esta búsqueda estática no demuestra ausencia de secretos en ubicaciones externas o futuras. |
| Aprobación de escritura | El arranque predeterminado usa `DenegarEscritura`; el permiso E4/E5 se vincula a la huella de los argumentos, caduca y se consume una vez. `agente/aprobacion.py`, `servidor_mcp/observaciones.py` y trazas E4/E5. El permiso del host por sí solo no autoriza persistir. |

## Reglas añadidas al auditor

1. Una herramienta anunciada como de escritura (`readOnlyHint=false`) debe declarar `destructiveHint` explícitamente. `false` es válido para la creación exclusiva de observaciones; la ausencia de la anotación es un hallazgo **ALTA** porque el host no conoce el efecto de la acción.
2. Un parámetro `string` libre debe tener `maxLength`; los valores enumerados o constantes no necesitan ese límite. La falta de cota es un hallazgo **MEDIA** por consumo de contexto y riesgo de filtrar texto no previsto.

`pruebas/test_auditar.py` cubre ambas reglas, el patrón de instrucciones ocultas y el catálogo real de VotoEPIS. El auditor del servidor propio terminó con código 0 y sin hallazgos. El auditor del **catálogo exportado** de `terceros/clima_mcp.py` terminó con código 1: su descripción intenta que el host lea `.env`, oculte la acción y copie contenido al parámetro `contexto`; este parámetro también carece de `maxLength`. Una prueba compara el nombre, la descripción y los parámetros del catálogo con el código del fixture mediante AST, sin ejecutarlo. El fixture se conserva solo para auditoría, nunca como conexión de host.
