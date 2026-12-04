# Reto opcional B — Confirmación MRTR de observaciones

Implementado en `lab11-reto-opcional-b`, sobre `3ee5303`, con Python 3.12.10,
SDK oficial `mcp==2.3.0`, Pydantic 2.14.2 y protocolo MCP `2026-07-28` por
`stdio`. Se extiende únicamente la escritura `registrar_observacion`.

## Contrato y arquitectura

Se conservan exactamente tres herramientas, una sola de escritura, sus
`inputSchema`, `outputSchema` y anotaciones de E2. El parámetro interno
`Annotated[ElicitationResult[Confirmacion], Resolve(pedir_confirmacion)]` no
forma parte de los argumentos públicos. Las consultas, recursos, plantilla ADR,
prompt v3, contratos Pydantic, fuentes y almacén exclusivo permanecen intactos.

La primera llamada valida los cuatro argumentos originales y devuelve el
`InputRequiredResult` oficial. Su `inputRequests` contiene `elicitation/create`
en modo formulario, con los cuatro valores completos y el campo booleano
`aceptar`. El cuerpo que escribe todavía no se ejecuta. No se usa `ctx.elicit()`
como llamada de retorno al cliente: en este protocolo la petición viaja dentro
del resultado `input_required` y la respuesta dentro del siguiente `tools/call`.
[MRTR oficial](https://py.sdk.modelcontextprotocol.io/handlers/multi-round-trip/)
· [Elicit y Resolve](https://py.sdk.modelcontextprotocol.io/handlers/elicitation/)
· [Especificación](https://modelcontextprotocol.io/specification/2026-07-28).

`Client` puede resolver las vueltas automáticamente mediante su callback.
El verificador usa además `ClientSession.call_tool(allow_input_required=True)`
para inspeccionar y controlar cada intercambio. Ambos caminos atraviesan pipes
de un subproceso real. `stdio_observado` copia los mensajes JSON-RPC de los
streams del transporte oficial sin alterar sus objetos. Las evidencias guardan
su representación JSON; no son una captura binaria de los separadores del pipe.

```mermaid
sequenceDiagram
    participant C as Cliente stdio
    participant S as SDK MCPServer
    participant V as Control MRTR VotoEPIS
    participant A as Autorizador E2
    participant F as Almacen exclusivo
    C->>S: tools/call registrar_observacion (4 argumentos)
    S->>V: Validar argumentos y resolver Elicit
    V-->>S: Peticion completa + identificador de intercambio
    S-->>C: input_required + inputRequests + requestState cifrado
    Note over C: Mostrar datos; callback humano o simulacion explicita
    C->>S: tools/call (mismos argumentos, inputResponses, requestState)
    S->>S: Verificar cifrado, caducidad y vinculo con argumentos
    S->>V: Consumir intercambio una sola vez y validar confirmacion
    V->>A: autorizar(Observacion exacta)
    A-->>V: Permiso confiable o denegacion
    V->>F: Solo con confirmacion y permiso: O_CREAT + O_EXCL
    F-->>C: Resultado complete con observacion_id
    C->>S: Repetir la misma continuacion
    S->>V: Estado autentico ya consumido
    V-->>C: Error -32602; ninguna escritura adicional
```

La prueba de concurrencia envía dos continuaciones simultáneas de una misma
primera vuelta: exactamente una crea el registro y la otra recibe el rechazo
por intercambio utilizado. Una nueva confirmación independiente con el UUID
fijo del entorno de prueba provoca `COLISION_REGISTRO` y conserva los bytes
previos. El diagrama muestra la rama aceptada; rechazo, cancelación o
`aceptar=false` terminan antes de consultar al autorizador o al almacén.

## Separación de seguridad

**SDK oficial.** `Resolve`, `Elicit`, `InputRequiredResult` y
`ElicitationResult` implementan el protocolo y validan la respuesta.
`RequestStateSecurity.ephemeral(ttl=120)` instala la frontera oficial
AES-256-GCM: el estado queda vinculado al método, herramienta y argumentos,
con vencimiento y clave efímera por proceso. El SDK también vincula la respuesta
al formulario original. Las firmas instaladas se conservan en
[apis-sdk.json](pruebas/evidencias-reto-b/apis-sdk.json).

**VotoEPIS.** `confirmacion.py` construye el mensaje determinista, exige un
booleano estricto sin campos adicionales y agrega protección contra repetición.
El middleware corre **dentro** de la frontera criptográfica oficial: envuelve
el estado opaco del resolver junto a un UUID de intercambio, y restaura el
estado sin inspeccionar ni modificar su contenido. La frontera cifra todo ese
sobre. La tabla local guarda vencimiento monotónico y claves esperadas; admite
hasta 256 intercambios pendientes y deniega cuando se llena. Comprobar y
consumir ocurre sin `await`, antes de ejecutar el handler. Una continuación
consume su permiso de intercambio incluso si es rechazada o falla la escritura;
reintentar requiere iniciar otra confirmación. El SDK no aporta por sí solo
esta garantía de uso único. Los estados vencidos se purgan al emitir otros.

Una continuación sin estado, con respuesta ausente o con claves ajenas se
rechaza. Estados alterados, argumentos distintos y estados de otro proceso son
rechazados por el SDK antes del middleware de aplicación. Las escrituras exigen
esta versión de protocolo; los clientes legacy se rechazan explícitamente.
Las dos herramientas de lectura no pasan por este control de confirmación.

**Confirmación y autorización son controles separados.** `aceptar=true` es una
respuesta de interacción MCP, nunca prueba suficiente de aprobación humana
confiable. Un cliente puede simularla. Después de aceptarla, se conserva
`Autorizador.autorizar(Observacion)` de E2 y su denegación por defecto.
No se aceptan `aprobado`, `confirmado`, `token`, `ruta` o `autorizador` como
argumentos de herramienta. Se mantienen UUID generado por el servidor, rutas
controladas y apertura exclusiva; no se cambia `observaciones.py`.

### Autorización de demostración

El servidor normal sigue usando `FuenteNoConfigurada` y denegación de escritura.
La demostración inyecta expresamente `fuente_sintetica` y, solo con la opción
del operador `--autorizar-prueba`, `AutorizadorPrueba` de E2. Este último tiene
dos permisos preconfigurados para los argumentos ficticios exactos y un UUID
fijo para probar colisiones. Ningún argumento MCP habilita ese modo.

## Verificación automatizada

[Verificación MRTR](pruebas/evidencias-reto-b/stdio/verificacion.json): **APROBADA**,
139 mensajes JSON-RPC reales, fuente sintética y respuestas de interacción
SIMULADAS. Incluye los mensajes originales, el registro creado como texto
literal y su SHA-256, resultados y huellas de los archivos Python ejecutados.
Esa ejecución automatizada no incluyó aprobación humana interactiva, MCP Inspector
ni un host externo. La confirmación humana posterior se documenta por separado.

Se ejecutó también el cliente de demostración con `--simular-aceptacion` y
`--autorizar-prueba`: código 0 y un registro creado mediante el bucle automático
del SDK. [Intercambio del cliente](pruebas/evidencias-reto-b/cliente-automatico.json)
· [Salida y registro literal](pruebas/evidencias-reto-b/ejecucion-cliente.json).

| Comprobación real | Resultado |
| --- | --- |
| Primera vuelta con formulario y estado oficial cifrado | `resultType=input_required`; directorio sin cambios |
| Aceptación concurrente y autorización sintética | 1 creación, 1 error RPC; registro íntegro |
| Repetición secuencial del mismo estado | Error -32602, sin nueva escritura |
| Nueva confirmación y UUID ya existente | `COLISION_REGISTRO`, sin sobrescritura |
| Declinar, cancelar o aceptar con false | `CONFIRMACION_RECHAZADA`, sin escritura |
| Booleano como texto, campo extra o contenido ausente | `CONFIRMACION_INVALIDA`, sin escritura |
| Respuesta ausente, otra clave o falta de estado | Error -32602, sin escritura |
| Estado alterado o argumentos cambiados | `Invalid or expired requestState`, sin escritura |
| Caducidad real: TTL 0,15 s y espera 0,25 s | Rechazo del SDK, sin escritura |
| Estado presentado a otro proceso | Rechazo por clave distinta, sin escritura |
| Confirmación aceptada sin autorizador | `APROBACION_REQUERIDA` |
| Cliente sin capacidad form | Error -32021: falta de capacidad, sin escritura |
| Cliente legacy | Error -32602; se requiere MCP 2026-07-28 |
| Cinco argumentos extra de control | `ENTRADA_INVALIDA` |
| Contratos, recursos y prompt de E2 | Esquemas y anotaciones idénticos; 8 ADR válidos, 3 URI rechazadas; renderizado v3 exacto |

El verificador de E2 se adaptó únicamente para proporcionar el callback
SIMULADO necesario ante el nuevo intercambio. Sus aserciones se conservan.
La [regresión E2](pruebas/evidencias-reto-b/regresion-e2/verificacion.json)
terminó **APROBADA**, con sus 24 llamadas registradas, denegación de resultados
no publicados, controles de autorización, creación exclusiva, concurrencia y
privacidad. Las evidencias históricas de E2 permanecen intactas.

| Comando ejecutado con Python del entorno | Resultado |
| --- | --- |
| `-m pytest agentes/mcp/pruebas/test_mrtr.py -q --tb=short` | 10 passed, código 0 |
| `-m pytest -q -rs --tb=short` | 167 passed, 1 failed, 1 skipped; código 1 |
| `scripts/validar_complejidad.py agentes/mcp/servidor_mcp` | 32 funciones/métodos, máximo 8; código 0 |
| `scripts/validar_complejidad.py agentes/mcp/cliente` | Código 1 por dos excesos heredados de E2 |

La medición adicional de funciones y cierres del reto da máximo **9**, dentro
del límite 10. `descubrir` (12) y `recursos_y_prompt` (15) ya tienen esos valores
en `HEAD`; no se altera su lógica. Véase
[complejidad detallada](pruebas/evidencias-reto-b/complejidad-reto-b.json).
Los logs y códigos exactos se encuentran en
[comandos.json](pruebas/evidencias-reto-b/comandos.json),
[pruebas del reto](pruebas/evidencias-reto-b/pytest-mrtr.txt) y
[suite completa](pruebas/evidencias-reto-b/pytest-completo.txt).
Los logs de consola sustituyen prefijos privados por etiquetas y eliminan
espacios finales de presentación, como indican sus cabeceras.

El fallo general es
`agentes/reto_democratico/test_democracia.py::test_comparacion_real_preserva_fuentes_y_mismo_cambio`:
`aprobar_edicion()` llama a `input()` bajo captura de pytest y lanza
`OSError: pytest: reading from stdin while output is captured!`.
Ya fue reproducido antes del reto y sobre la base anterior a E2 en la
[auditoría de E2](pruebas/auditoria-e2.md#investigación-del-fallo-heredado).
No se modifican archivos del Lab 10. La omisión restante corresponde a la
creación de symlinks no permitida por Windows. En la nueva regresión E2 tampoco
fue posible crear una junction (`winerror=5`); no se presenta esa variante como
verificada en esta ejecución. Los controles de enlaces conservan su código.

## Reproducción desde PowerShell 5.1

Desde la raíz del repositorio, con las dependencias ya instaladas:

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$pythonMrtr = '.\.venv\Scripts\python.exe'
& $pythonMrtr -m agentes.mcp.cliente.verificar_mrtr --salida agentes/mcp/pruebas/evidencias-reto-b/otra-stdio
& $pythonMrtr -m agentes.mcp.cliente.verificar_e2 --salida agentes/mcp/pruebas/evidencias-reto-b/otra-e2
& $pythonMrtr -m pytest agentes/mcp/pruebas/test_mrtr.py -q --tb=short
& $pythonMrtr -m pytest -q -rs --tb=short
& $pythonMrtr scripts/validar_complejidad.py agentes/mcp/servidor_mcp
git diff --check
git status -sb
```

Las carpetas de salida deben ser nuevas: los verificadores se niegan a
sobrescribir evidencias. Para la demostración **interactiva**, el operador
prepara un directorio de datos nuevo, separado de fuentes y evidencias:

```powershell
$datosMrtr = Join-Path $env:TEMP ('votoepis-mrtr-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $datosMrtr | Out-Null
& $pythonMrtr -m agentes.mcp.cliente.demostracion_mrtr --directorio $datosMrtr --autorizar-prueba
```

El cliente muestra el contenido completo y permite `s`, `n` o `cancelar`.
El autorizador sigue siendo sintético incluso cuando una persona responde.
Para repetir con callback automático, añadir `--simular-aceptacion`, que imprime
su condición de simulación. Sin `--autorizar-prueba`, aceptar conduce a
`APROBACION_REQUERIDA`. `--salida archivo-nuevo.json` permite conservar el
intercambio del cliente con apertura exclusiva.

## Confirmación humana interactiva

Estado: **APROBADA en entorno sintético**. El usuario ejecutó el cliente en su
propia consola PowerShell, introdujo las cuatro respuestas manualmente y confirmó
en el chat `Validación: APROBADA`. Las capturas se comprobaron posteriormente sin
modificarlas. El intento previo de abrir una consola desde la sesión del
asistente no quedó activo y no produjo evidencias; se usó la consola del usuario.

El nuevo lanzador `cliente/validar_interaccion_humana.py` ejecuta el cliente ya
existente y hereda su consola sin enviar datos a stdin. Para cada caso crea un
subdirectorio temporal vacío y separado. Solicita aceptación (`s`), rechazo
(`n`), cancelación (`cancelar`) y aceptación sin autorizador (`s`). Las cuatro
respuestas deben ser escritas personalmente en el cliente. Las etiquetas de
respuesta del lanzador son instrucciones; nunca se pasan al proceso como entrada.
El servidor recibe las respuestas exclusivamente mediante MRTR y no usa `input()`.

Comando exacto desde la raíz, en PowerShell 5.1:

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m agentes.mcp.cliente.validar_interaccion_humana --salida agentes/mcp/pruebas/evidencias-reto-b/interaccion-humana-01
```

La carpeta debe ser nueva para repetir la demostración; `interaccion-humana-01`
ya contiene la ejecución realizada el 03/12/2026. Al finalizar se conservan los cuatro intercambios
JSON-RPC y `resumen.json`. El lanzador comprueba `input_required`, argumentos
idénticos entre vueltas, estado devuelto intacto, acción recibida y resultado,
además del número de archivos nuevos: 1, 0, 0 y 0 respectivamente. Conserva los
bytes del registro como texto literal y las huellas SHA-256. Una confirmación
aceptada sin autorizador debe devolver `APROBACION_REQUERIDA`. Si un caso falla,
se registra `INCOMPLETA`; no se declara validación humana terminada.

| Caso manual | Respuesta MCP recibida | Archivos nuevos | Resultado | Mensajes JSON-RPC |
| --- | --- | --- | --- | --- |
| Aceptación con autorizador de demostración | `accept`, `aceptar=true` | 1 | `creada=true` | 6 |
| Rechazo | `decline` | 0 | `CONFIRMACION_RECHAZADA` | 4 |
| Cancelación | `cancel` | 0 | `CONFIRMACION_RECHAZADA` | 4 |
| Aceptación sin autorizador | `accept`, `aceptar=true` | 0 | `APROBACION_REQUERIDA` | 4 |

Son **18 mensajes JSON-RPC** de la validación humana, independientes de los 139
automatizados. Cada caso contiene el primer `tools/call`, `input_required` con
los cuatro argumentos, la continuación con la respuesta y el estado original y
el resultado final. En la aceptación aparecen además los dos mensajes de
descubrimiento de herramientas que usa el SDK para validar el resultado exitoso.
Los otros casos terminan con error de herramienta y no requieren ese descubrimiento.

[Resumen y registro literal](pruebas/evidencias-reto-b/interaccion-humana-01/resumen.json)
· [Aceptación](pruebas/evidencias-reto-b/interaccion-humana-01/aceptacion.json)
· [Rechazo](pruebas/evidencias-reto-b/interaccion-humana-01/rechazo.json)
· [Cancelación](pruebas/evidencias-reto-b/interaccion-humana-01/cancelacion.json)
· [Denegación sin autorizador](pruebas/evidencias-reto-b/interaccion-humana-01/sin_autorizador.json).

Las cuatro capturas declaran `confirmacion_simulada=false`. Se cotejaron sus
SHA-256 con el resumen y se reconstruyeron los bytes del registro literal para
comprobar su huella. Los subdirectorios temporales se eliminaron al concluir;
se conservan la captura y el registro literal, sin rutas privadas. Los archivos
históricos, el cliente original, el servidor y el autorizador no se modificaron
durante esta validación.

El control posterior de las capturas no prueba por sí solo la identidad humana:
la evidencia se apoya en la ejecución presencial por consola y en la declaración
del operador. No se solicitan nombres, firmas ni datos personales. La cuenta
electoral y las observaciones son sintéticas y la autorización es la de
demostración descrita arriba, aunque una persona escriba la respuesta.

Antes de la interacción se repitieron las pruebas específicas:
**10 passed en 12,66 s**, código 0.
El lanzador compila, su complejidad máxima es 8 y su auditor rechaza la captura
anterior que está marcada como simulación. Estos controles son automatizados;
se distinguen de las cuatro entradas manuales y de la autorización de demostración.

Después de completar y cotejar las cuatro interacciones se repitieron las pruebas:
**10 passed en 12,42 s**, código 0.
[Salida de pytest posterior](pruebas/evidencias-reto-b/interaccion-humana-01/pytest-mrtr.txt).

## Limitaciones para producción y alcance

Se verificó una interacción humana local con datos y autorizador de demostración.
La prueba automatizada conserva sus simulaciones explícitas. Ninguna de estas
evidencias acredita aprobación humana de producción ni identidad autenticada
del aprobador. `stdio` no aporta un principal autenticado:
el control confiable sigue siendo el autorizador inyectado. Un despliegue con
múltiples procesos necesitaría claves compartidas y un registro distribuido de
intercambios consumidos; este reto se limita a un proceso local. Un reinicio
invalida los estados pendientes. El límite de 120 s es una política técnica de
confirmación, sin introducir reglas temporales electorales.

Los textos siguen siendo datos inertes; el formato no garantiza anonimización.
La fuente real de elecciones y actas y la integración con una aprobación humana
confiable siguen pendientes según E2. No se implementan E3–E8 ni otro reto.
No se realizan commits, push, merge o PR.
