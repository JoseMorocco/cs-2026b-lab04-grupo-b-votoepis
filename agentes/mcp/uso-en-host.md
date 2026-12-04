# E5 — Conexión del servidor a un host MCP real

## Estado

**Completado con Gemini CLI 0.72.0** como host MCP real, autenticado con una
clave de API y conectado por stdio al arranque sintético de E4. Se ejecutaron
las cinco consultas en lenguaje natural, incluida la invocación del prompt
publicado `criterios_aceptacion_v3` y una escritura con aprobación humana. El
modelo usado fue `gemini-3.5-flash-lite`; cada llamada MCP quedó registrada por
el propio host y, para el prompt y la escritura, por el espía JSON-RPC de E4.

No se usaron datos reales, credenciales en el repositorio ni herramientas de
borrado o sobrescritura. La única escritura creó un archivo nuevo con datos
ficticios.

## Configuración

El repositorio incluye dos configuraciones equivalentes:

- [`.gemini/settings.json`](../../.gemini/settings.json) para Gemini CLI.
- [`.vscode/mcp.json`](../../.vscode/mcp.json) para VS Code con Copilot en modo
  agente.

La configuración de Gemini es:

```json
{
  "mcpServers": {
    "votoepis": {
      "command": ".venv/bin/python",
      "args": [
        "-m", "agentes.mcp.agente.arranque_demo",
        "--directorio-observaciones", "agentes/mcp/datos/observaciones",
        "--directorio-permisos", "agentes/mcp/datos/aprobacion-e5",
        "--timeout-aprobacion", "180"
      ],
      "cwd": ".",
      "trust": true,
      "timeout": 60000
    }
  }
}
```

`gemini mcp list` ejecutado en la raíz del repositorio confirma
`votoepis ... (stdio) - Connected`. El directorio debe estar marcado como
confiable; en este entorno `~/.gemini/trustedFolders.json` contiene la ruta del
repositorio como `TRUST_FOLDER`. En Windows cambia `command` por
`.venv\\Scripts\\python.exe`.

Para las consultas de evidencia se lanzó Gemini desde un espacio de trabajo
limpio (`/tmp/e5-host`) con un `settings.json` que apunta al repositorio. Así el
host no podía responder leyendo los archivos del proyecto: la única fuente era
el servidor MCP. El registro de herramientas de cada respuesta lo confirma.

## Las cinco consultas

Todas se ejecutaron en modo headless con salida JSON. La tabla resume la
capacidad realmente invocada, no la que se esperaba.

| N.º | Consulta | Capacidad invocada | Resultado | Evidencia |
| ---: | --- | --- | --- | --- |
| 1 | «¿En qué estado se encuentra la elección `00000000-0000-0000-0000-000000000069`? Usa la herramienta MCP `estado_eleccion`.» | `mcp_votoepis_estado_eleccion` | `PUBLICADA` | [01-estado.json](pruebas/e5/01-estado.json) |
| 2 | «Usa la herramienta MCP `resultados_parciales` para la elección `...0069` y responde con el total de votos y la huella sha256.» | `mcp_votoepis_resultados_parciales` | `3` votos y huella `502635861ea5…` | [02-totales.json](pruebas/e5/02-totales.json) |
| 3 | «Usa `estado_eleccion` con el UUID `...0999` e informa el código de error.» | `mcp_votoepis_estado_eleccion` (fallo controlado) | `ELECCION_NO_ENCONTRADA` | [03-error.json](pruebas/e5/03-error.json) |
| 4 | `/criterios_aceptacion_v3 --historia_id="H-E5-01" --historia="Como operador quiero consultar el estado de una elección publicada"` | `prompts/get` de `criterios_aceptacion_v3` | JSON de criterios con dos escenarios | [04-prompt.json](pruebas/e5/04-prompt.json), [mcp_prompt.jsonl](trazas/e5/mcp_prompt.jsonl) |
| 5 | «Llama a `registrar_observacion` con los argumentos aprobados y responde con el `observacion_id`.» | `mcp_votoepis_registrar_observacion` | `d2d08375-f9f9-49f3-b236-056bdfbca62f` | [05-escritura.json](pruebas/e5/05-escritura.json), [mcp_escritura.jsonl](trazas/e5/mcp_escritura.jsonl) |

Los archivos JSON conservan la respuesta del host y su bloque `stats.tools`.
Por ejemplo, la consulta 1 registra exactamente una llamada a
`mcp_votoepis_estado_eleccion` con `success: 1`; la consulta 3 registra la misma
herramienta con `success: 0` y el host informa `ELECCION_NO_ENCONTRADA`. La
consulta 4 no usa herramientas: la traza demuestra que Gemini ejecutó
`prompts/list` y después `prompts/get`, que es el mecanismo de prompts MCP.

## Escritura con aprobación humana

Antes de ejecutar la consulta 5 se mostró a una persona el objeto exacto y se
pidió confirmación por una interfaz separada del host y del canal JSON-RPC. La
aprobación quedó vinculada a la huella canónica
`9026bb50084c931b161813b212ca1a0c94f5e56c5ae167f4b91fe7d05729c605`, con un
nonce de un solo uso y caducidad de 300 segundos.

Evidencias:

- [aprobacion-solicitud.json](trazas/e5/aprobacion-solicitud.json): los cuatro
  argumentos exactos.
- [aprobacion.json](trazas/e5/aprobacion.json): decisión, huella, nonce y
  alcance.
- [aprobaciones.jsonl](trazas/e5/aprobaciones.jsonl): secuencia `APROBADO` y
  después `CONSUMIDO` para la misma huella.
- [observacion-creada.json](pruebas/e5/observacion-creada.json): el registro
  persistido, con `creada: true`.

El directorio de observaciones contenía antes de la consulta un archivo de E4 y
después exactamente un archivo nuevo, `d2d08375-….json`; no se sobrescribió
ningún registro. La aprobación de Gemini (`--approval-mode yolo`) solo afecta a
la confirmación del host: no sustituye al autorizador del servidor. Sin el
permiso del buzón, la herramienta devuelve `APROBACION_REQUERIDA` y no persiste
nada, como ya demuestra E4.

## Tráfico MCP observado

Las trazas de la consulta 4 y de la consulta 5 se capturaron con
`agentes/mcp/cliente/espia.py`, que reenvía los bytes sin modificarlos:

- [mcp_prompt.jsonl](trazas/e5/mcp_prompt.jsonl): `initialize`,
  `notifications/initialized`, `prompts/list`, `tools/list`, `resources/list` y
  `prompts/get`.
- [mcp_escritura.jsonl](trazas/e5/mcp_escritura.jsonl): las mismas
  operaciones de descubrimiento y un `tools/call` a `registrar_observacion`.

Los `stderr` de ambas ejecuciones están vacíos: no se mezclaron diagnósticos con
el canal JSON-RPC.

## Comandos reproducibles

```bash
# Descubrimiento del servidor por el host.
gemini mcp list

# Consulta de lectura (repetir cambiando el texto para las consultas 2 y 3).
gemini -m gemini-3.5-flash-lite \
  -p '¿En qué estado está la elección 00000000-0000-0000-0000-000000000069? Usa la herramienta MCP estado_eleccion.' \
  --approval-mode yolo --output-format json

# Prompt publicado.
gemini -m gemini-3.5-flash-lite \
  -p '/criterios_aceptacion_v3 --historia_id="H-E5-01" --historia="Como operador quiero consultar el estado de una elección publicada"' \
  --approval-mode yolo --output-format json

# Escritura: el operador emite el permiso en otra terminal antes de lanzar la consulta.
python -m agentes.mcp.agente.aprobacion \
  --directorio-permisos agentes/mcp/datos/aprobacion-e5 \
  --solicitud agentes/mcp/trazas/e5/aprobacion-solicitud.json
```

## Limitaciones

- El host acreditado es Gemini CLI en modo headless. No se dispone de VS Code
  con Copilot autenticado, por lo que la configuración de VS Code se entrega
  probada solo como JSON y con el mismo comando de servidor que sí funcionó en
  Gemini.
- La fuente electoral sigue siendo sintética; el adaptador de producción queda
  fuera de E5.
- La cuenta gratuita de Gemini limita las peticiones por minuto. Las consultas
  se espaciaron para respetar ese límite; no afecta al resultado ni a la
  evidencia.
- El permiso humano protege la escritura, pero el buzón debe pertenecer al mismo
  operador y no ser escribible por terceros.
