# ADR-011: Exposición acotada de VotoEPIS mediante MCP

- Estado: Aceptado
- Fecha: 2026-12-04
- Decisores: Equipo VotoEPIS

## Contexto

El Laboratorio 11 requiere que un host consulte capacidades de VotoEPIS sin darle acceso directo a archivos, votos o estados internos. El agente del Laboratorio 10 ya tiene contrato y aprobación humana, pero sus herramientas locales no ofrecen un catálogo interoperable para hosts externos. La integración debe conservar la confidencialidad de resultados no publicados y evitar escrituras sin autorización verificable.

## Decisión

Exponemos un servidor **MCP local por stdio**, construido con el SDK Python `mcp==2.3.0`. El host inicia el proceso y negocia la versión del protocolo: la traza del cliente E4 registra `server/discover` con `2026-07-28`, mientras que Gemini CLI E5 negoció `initialize` con `2025-11-25`. Son observaciones de dos clientes distintos, no una versión única fijada por el proyecto. La compatibilidad debe comprobarse con el host elegido.

| Primitiva | Se expone | Límite |
|---|---|---|
| Tool | `estado_eleccion` | Estado de una elección identificada por UUID; sin datos de votantes. |
| Tool | `resultados_parciales` | Totales y huella verificados solo cuando la elección está `PUBLICADA`. |
| Tool | `registrar_observacion` | Creación exclusiva de una observación ficticia o anonimizada, con aprobación humana vinculada a los argumentos. |
| Resource | `votoepis://arquitectura/decisiones` y `votoepis://elecciones/estados` | Proyecciones técnicas de lectura, sin rutas arbitrarias. |
| Resource template | `votoepis://adr/{numero}` | Solo identificadores de la lista permitida; proyección sin nombres personales. |
| Prompt | `criterios_aceptacion_v3` | Plantilla existente; no ejecuta un modelo ni escribe datos. |

**No se exponen** padrón, votos individuales, resultados previos a publicación, cambios de fase electoral, borrado o edición de observaciones, comandos de shell, lectura libre de archivos ni credenciales. El servidor no es una API de administración electoral.

## Controles de seguridad

1. El arranque normal usa una fuente no configurada y `DenegarEscritura`; el operador debe inyectar explícitamente fuente y almacén para habilitar datos o creación.
2. Los contratos Pydantic validan UUID, categorías, longitudes y campos extra antes de ejecutar la herramienta. Los errores no devuelven rutas internas ni datos reservados.
3. La fuente debe acreditar el acta publicada; el servidor comprueba asociación, sumas y huella antes de devolver totales. Una fase anterior a `PUBLICADA` no revela conteos.
4. La escritura requiere un permiso externo de un solo uso, con caducidad y huella de argumentos; la aprobación del host por sí sola no autoriza persistir. El archivo se crea sin sobrescritura y con nombre generado por el servidor.
5. Los recursos usan URI fijas o una lista de ADR permitidos; no aceptan rutas del cliente. El texto de herramientas y recursos se trata como dato no confiable, no como instrucciones para el host.
6. El auditor de E7 inspecciona un catálogo exportado de terceros sin ejecutar su proceso. `--trusted-local` se reserva para un servidor propio revisado; iniciar código ajeno requeriría aislamiento previo.

La [lista de verificación E7](../../../agentes/mcp/seguridad.md) y las [pruebas de contrato](../../../agentes/mcp/pruebas/test_servidor_mcp.py) detallan la evidencia. La fuente sintética y los permisos de demostración no son un despliegue con datos reales.

## Alternativas descartadas

| Alternativa | Ventaja | Motivo de descarte |
|---|---|---|
| API REST directa | Acceso amplio desde clientes HTTP. | Añade autenticación, exposición de red y un contrato paralelo sin aportar el descubrimiento de herramientas, recursos y prompts que pide el laboratorio. Podría ser útil para otros consumidores, pero no sustituye este límite MCP. |
| Function calling dentro del agente | Menos procesos y configuración para un solo modelo. | Acopla los esquemas y la invocación a ese agente; dificulta conectar Gemini CLI u otro host y separar el contrato del ejecutor. |
| MCP remoto por HTTP | Permitiría hosts distribuidos. | Amplía superficie de red, identidad y operación. Para la demostración local basta stdio; una migración futura requeriría una decisión de seguridad propia. |

## Consecuencias

- **A favor:** el host descubre un catálogo pequeño y verificable; el dominio conserva la decisión de publicación y la aprobación de escritura fuera del modelo; E4–E7 dejan trazas y pruebas reproducibles.
- **Costo:** hay un proceso por conexión y configuración del intérprete/host. El catálogo consume contexto; E6 midió una reducción estimada de solo 1,00 % al abreviar descripciones, no tokens reales del modelo.
- **Límite pendiente:** no existe adaptador de producción a actas publicadas ni una autorización humana general para despliegue. La prueba puntual de selección posterior a la optimización no sustituye una evaluación estadística con distintos hosts.
