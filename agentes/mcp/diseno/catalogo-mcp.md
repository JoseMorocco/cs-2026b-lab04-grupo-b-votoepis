# E1 — Catálogo MCP de VotoEPIS

Estado del diseño pendiente de revisión humana. Alcance del laboratorio con datos ficticios o anonimizados. Las capacidades siguientes son propuestas para E2; el repositorio contiene la estructura inicial del servidor.

## Propósito y base técnica

Ofrecer a un host MCP consultas acotadas del estado electoral y de resultados ya publicados, contexto técnico versionado y una plantilla de criterios de aceptación. Una única herramienta permite crear observaciones nuevas bajo aprobación humana.

Referencia técnica del docente en `referencias-lab11/Lab11_recursos_MCP/`, carpeta hermana del repositorio, especialmente README.md y servidor_mcp/agroconecta_mcp.py. Se adopta el SDK oficial Python `mcp>=2`, API `MCPServer` y transporte local `stdio`. Python 3.12 del proyecto satisface el mínimo 3.11 del SDK v2. E2 deberá fijar y verificar una versión 2.x reproducible. El protocolo usa stdin/stdout; los diagnósticos van a stderr y la aprobación humana se realiza fuera de esos canales. [SDK oficial](https://py.sdk.modelcontextprotocol.io/) · [Transporte stdio](https://py.sdk.modelcontextprotocol.io/run/)

## Inventario propuesto

| Capacidad | Primitiva MCP | Nombre o URI | Acceso | Justificación |
| --- | --- | --- | --- | --- |
| Consultar estado electoral | Tool | `estado_eleccion` | Lectura | Permite conocer la fase sin consultar padrón ni participación. |
| Consultar totales autorizados | Tool | `resultados_parciales` | Lectura, solo PUBLICADA | Conserva el nombre sugerido por la guía; devuelve exclusivamente los totales del acta publicada. |
| Añadir una observación técnica | Tool | `registrar_observacion` | Creación exclusiva, aprobación humana | Conserva evidencia nueva sin alterar elecciones, votos ni documentos históricos. |
| Consultar decisiones técnicas | Resource | `votoepis://arquitectura/decisiones` | Lectura | Proyección de ADR-003, ADR-008 y ADR-010 para auditoría y permisos del agente. |
| Consultar un ADR existente | Resource template | `votoepis://adr/{numero}` | Lectura | Acceso por identificador validado a una proyección del ADR solicitado, con una lista explícita de archivos existentes. |
| Consultar fases electorales | Resource | `votoepis://elecciones/estados` | Lectura | Enum y transiciones documentadas de Eleccion; permite interpretar la consulta de estado. |
| Preparar criterios de aceptación | Prompt | `criterios_aceptacion_v3` | Lectura de plantilla, elección del usuario | Reutiliza el prompt y renderizador v3 del Lab 09 para analizar historias de VotoEPIS. |

## Contrato común de herramientas

Entradas y salidas son objetos JSON con campos obligatorios y propiedades adicionales rechazadas. `eleccion_id` es una cadena UUID canónica de 36 caracteres, minúsculas y guiones, coherente con `Eleccion.id`. El servidor valida formato y existencia contra su fuente configurada. Los ejemplos de estructura de este catálogo describen contratos propuestos.

Cada éxito devuelve los campos definidos para la herramienta en `structuredContent` y su `outputSchema`. Un error de ejecución devuelve `isError=true` con un contenido JSON de la forma `{"error":{"codigo":"...","mensaje":"..."}}`; el esquema de salida contemplará esa alternativa. Las entradas inválidas se rechazan antes de ejecutar la operación. Los mensajes son breves y excluyen argumentos sensibles, rutas locales, trazas Python y datos electorales reservados.

Las consultas se anuncian con `readOnlyHint=true`, `destructiveHint=false`, `idempotentHint=true` y `openWorldHint=false`. La escritura usa `readOnlyHint=false`, `destructiveHint=false`, `idempotentHint=false` y `openWorldHint=false`. Las anotaciones son metadatos descriptivos. La autorización de escritura requiere controles efectivos en el servidor y en el cliente o agente. E2 debe limitar la persistencia a crear registros nuevos, con validación de entradas y permisos de rutas. E4/E5 deben demostrar la aprobación humana del cliente o agente antes de cada escritura, vinculada a los argumentos aprobados. [Semántica de anotaciones MCP](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/)

### estado_eleccion

- **Función.** Leer una elección existente y devolver su fase actual.
- **Entrada.** `eleccion_id`, UUID según el contrato común.
- **Salida.** `eleccion_id` y `estado`. Estado pertenece a `CONFIGURADA | ABIERTA | CERRADA | ESCRUTADA | PUBLICADA`.
- **Errores.** `ENTRADA_INVALIDA`, `ELECCION_NO_ENCONTRADA`, `FUENTE_NO_DISPONIBLE` o `DATOS_INCONSISTENTES` si la fuente tiene un estado desconocido.
- **Respaldo.** `Eleccion.verificar_estado()` y `EstadoEleccion` en [dominio.py](../../../src/votacion/dominio.py). El [almacén simulado](../../../src/votacion/externos.py) ya tiene `elecciones`. El puerto `EleccionRepositorio.buscar_por_id()` es abstracto.
- **Adaptación pendiente.** Inyectar un acceso de lectura al almacén o implementar el adaptador del puerto. Consultar la entidad existente, sin repetir sus transiciones ni invocar abrir/cerrar/publicar.

### resultados_parciales

- **Función.** Consultar exclusivamente totales autorizados y publicados de una elección. Se conserva `resultados_parciales` por correspondencia con la guía. Nunca expone resultados electorales no publicados, aunque la elección esté cerrada o escrutada.
- **Entrada.** `eleccion_id`, UUID según el contrato común. La fase y la autorización de publicación se obtienen de la fuente confiable del servidor.
- **Precondición.** Elección en `PUBLICADA` y acta publicada disponible, asociada a esa elección y comprobada según ADR-008. Leer estado y acta de una vista coherente. Ante ausencia o discrepancia, denegar los totales.
- **Salida.** `eleccion_id`, `estado="PUBLICADA"`, `total_votos` entero ≥ 0, `totales` como arreglo de objetos `{candidato_id, votos}` y `sha256` del listado asociado al acta, 64 caracteres hexadecimales minúsculos. `candidato_id` es UUID de candidato y `votos` entero ≥ 0. Los candidatos aparecen una sola vez, ordenados por identificador; la suma coincide con `total_votos`.
- **Errores.** `ENTRADA_INVALIDA`, `ELECCION_NO_ENCONTRADA`, `RESULTADOS_NO_PUBLICADOS`, `ACTA_NO_DISPONIBLE`, `DATOS_INCONSISTENTES` y `FUENTE_NO_DISPONIBLE`. Antes de PUBLICADA, el error no incluye conteos, candidatos, porcentajes ni estimaciones.
- **Respaldo.** [estados.py](../../../src/votacion/estados.py), `Escrutada.publicar_resultados()`, exige acta firmada y totales verificados. [ADR-003](../../../docs/architecture/adr/003-auditoria-seguridad.md) y [ADR-008](../../../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md) fundamentan la verificación. El prototipo [simular_auditoria.py](../../../fitness/simular_auditoria.py) implementa `resumen()`, `canonico()` y `verificar()`.
- **Adaptación pendiente.** El dominio carece de repositorio concreto de actas publicadas. Diseñar ese adaptador y obtener de él los totales verificados, reutilizando el verificador existente cuando el formato sea compatible. El prototipo usa identificadores enteros y fija la elección 1 al preparar paquetes; su generador sintético no es fuente de elecciones UUID. Definir la adaptación explícita de identificadores sin fabricar equivalencias. El servidor MCP no calcula resultados desde participaciones ni crea nuevas reglas de conteo.

### registrar_observacion

- **Función.** Crear un registro técnico nuevo asociado a una elección existente, después de aprobación humana. Es una observación del laboratorio y no un evento electoral de seguridad.
- **Entrada.** `eleccion_id`, UUID; `categoria`, uno de `integridad | disponibilidad | documentacion`; `titulo`, cadena de 5 a 80 caracteres; `detalle`, cadena de 10 a 1000 caracteres. Título y detalle deben contener texto visible, sin caracteres de control. Son límites del contrato MCP propuesto.
- **Privacidad y aprobación.** El host muestra al humano el contenido completo y los argumentos exactos. El contenido debe ser ficticio o anonimizado y excluir nombres, códigos, correos, identidades de votantes y preferencias individuales. E2 debe definir la integración con la política de autorización y limitar el servidor a la creación exclusiva. E4/E5 deben demostrar la aprobación humana vinculada a esos argumentos mediante el cliente o agente; un booleano suministrado por el modelo no la acredita. Sin aprobación verificable, se rechaza la operación. Los textos se tratan como datos inertes.
- **Persistencia propuesta.** Un archivo JSON por observación dentro de un directorio de datos de ejecución separado de fuentes y evidencias históricas, configurado por el operador. Nombre UUID generado por el servidor y apertura exclusiva de creación, con rechazo de enlaces y rutas que salgan del directorio. El cliente no proporciona rutas ni nombres de archivo. Preparar y validar todo antes de persistir; ante fallo parcial no devolver éxito y conservar el archivo incompleto como incidencia para revisión humana. Una colisión se rechaza sin sobrescribir. Una repetición de la llamada puede crear otro registro y requiere nueva aprobación.
- **Salida.** `observacion_id`, UUID; `eleccion_id`; `categoria`; `creada=true`; `registrada_en`, fecha/hora RFC 3339 en UTC generada por el servidor. El registro guarda también el título y detalle aprobados. La respuesta excluye rutas y datos del aprobador.
- **Errores.** `ENTRADA_INVALIDA`, `ELECCION_NO_ENCONTRADA`, `APROBACION_REQUERIDA`, `APROBACION_RECHAZADA`, `CONTENIDO_NO_ADMITIDO`, `COLISION_REGISTRO` y `ALMACENAMIENTO_NO_DISPONIBLE`.
- **Respaldo y adaptación pendiente.** [ADR-010](../../../docs/architecture/adr/010-arquitectura-sistema-agentico.md) y [politica.py](../../agente/politica.py), `aprobar_edicion()`, aportan el precedente de autorización humana. Su diálogo de consola debe adaptarse a stdio. No existe almacenamiento de observaciones electorales. `Sandbox.anotar()` en [herramientas.py](../../agente/herramientas.py) conserva notas de mantenimiento y usa un archivo acumulativo; no satisface este contrato de creación exclusiva. El nuevo adaptador de observaciones se implementará después de aprobar E1.

## Recursos y prompt

| Elemento | Entrada y formato | Contenido y fuente real | Límite y error |
| --- | --- | --- | --- |
| `votoepis://arquitectura/decisiones` | URI fija, sin parámetros; `text/markdown` | Secciones Contexto, Decisión y Consecuencias de ADR-003, ADR-008 y ADR-010, con título e identificador. En ADR-008, la última sección se llama Consecuencias y Trade-off aceptado. Lista fija de archivos en docs/architecture/adr/. | Proyección revisada que excluye nombres de decisores y otra información personal. Si falta un documento o sección, error de recurso; sin lectura arbitraria de rutas. |
| `votoepis://adr/{numero}` | Plantilla URI; `numero` debe satisfacer `^[0-9]{3}$` y pertenecer a `001, 002, 003, 005, 006, 007, 008, 010`; `text/markdown` | Proyección del ADR correspondiente en docs/architecture/adr/, con título, estado y secciones técnicas existentes. Se excluyen nombres de decisores y otra información personal. | Validar antes de acceder al sistema de archivos. Número inválido o fuera de la lista produce error de recurso. Resolver mediante la tabla de archivos siguiente, exigir archivo regular dentro del directorio permitido y rechazar enlaces. |
| `votoepis://elecciones/estados` | URI fija, sin parámetros; `application/json` | `estados` obtenidos de EstadoEleccion y `transiciones` con origen, destino y condiciones documentadas en estados.py y [estados-eleccion.mmd](../../../docs/design/estados-eleccion.mmd). | Describe el ciclo y sus precondiciones; sin resultados ni estados particulares de elecciones. Una discrepancia entre fuente y proyección produce error de recurso. |
| `criterios_aceptacion_v3` | `historia_id`, 1–64 caracteres con patrón `^[A-Z0-9]+(-[A-Z0-9]+)*$`; `historia`, texto visible de 1–8000 caracteres, ficticio o anonimizado | Un mensaje de usuario con el texto renderizado por `prompt_v3` de [renderizar_iteraciones.py](../../../prompts/criterios/renderizar_iteraciones.py) y [v3.txt](../../../prompts/criterios/v3.txt), conservando sus delimitadores y salto final. | Argumentos inválidos o plantilla ausente producen error de obtención del prompt. La plantilla se devuelve al host para que el usuario decida usarla; no invoca un modelo ni escribe una respuesta. |

El prompt pide `historia_id`, `invest_ok`, `preguntas` y `escenarios` conforme al [esquema del Lab 09](../../../prompts/criterios/esquema.json). Su obtención no garantiza la respuesta de un modelo. El [GeneradorCriterios](../../../src/votacion/generador_criterios.py) ya reutiliza los renderizadores y valida el contrato; se reserva para flujos que efectivamente generen respuestas. Las aserciones [A1–A5](../../../prompts/criterios/aserciones.py) aportan evaluación adicional. Las pruebas [test_generador_criterios.py](../../../tests/test_generador_criterios.py) acreditan el uso real de esas plantillas.

La resolución de `votoepis://adr/{numero}` utiliza exclusivamente esta correspondencia de documentos existentes. El archivo 000-plantilla.md se reserva como plantilla de autoría. La entrada del recurso solo admite el número, y no acepta nombres de archivo, separadores, secuencias de escape ni rutas.

| Número | Archivo permitido |
| --- | --- |
| `001` | [001-estilo-arquitectonico.md](../../../docs/architecture/adr/001-estilo-arquitectonico.md) |
| `002` | [002-base-de-datos.md](../../../docs/architecture/adr/002-base-de-datos.md) |
| `003` | [003-auditoria-seguridad.md](../../../docs/architecture/adr/003-auditoria-seguridad.md) |
| `005` | [005-patrones-de-diseno.md](../../../docs/architecture/adr/005-patrones-de-diseno.md) |
| `006` | [006-unicidad-transaccional-integridad.md](../../../docs/architecture/adr/006-unicidad-transaccional-integridad.md) |
| `007` | [007-atomicidad-rollback-conservacion.md](../../../docs/architecture/adr/007-atomicidad-rollback-conservacion.md) |
| `008` | [008-paquete-verificable-auditoria-externa.md](../../../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md) |
| `010` | [010-arquitectura-sistema-agentico.md](../../../docs/architecture/adr/010-arquitectura-sistema-agentico.md) |

## Mínimo privilegio y límites de adaptación

El catálogo tiene tres herramientas y exactamente una escritura. Las consultas devuelven proyecciones explícitas de datos. La escritura solo crea observaciones en su almacén propio y requiere aprobación. El servidor carece de herramientas para emitir votos, alterar estados, modificar pruebas, borrar registros o ejecutar comandos. La política de Lab 10 sirve como precedente de rutas permitidas; sus permisos de edición del sandbox no se trasladan al servidor MCP.

La confidencialidad se aplica también a recursos, errores y registros de diagnóstico. El acceso de resultados debe verificar la publicación antes de cargar o devolver totales y cualquier caché debe conservar esa restricción. La revisión humana de los textos de observación es necesaria; la validación de formato por sí sola no garantiza anonimización.

### Diferencias con el recurso docente

1. AgroConecta dispone de una lista de pedidos y un cálculo de ventas. VotoEPIS dispone de entidades UUID, almacenes simulados y un prototipo de auditoría separado; sus datos y reglas requieren adaptadores propios.
2. El ejemplo genera incidencias numeradas y usa `write_text()`. E1 propone creación exclusiva con UUID para evitar sobrescritura y carreras entre llamadas. Se mantiene un almacén separado de issues/ y de las evidencias históricas.
3. El recurso AGENTS.md de AgroConecta no tiene equivalente raíz en este repositorio. Se eligieron ADR y estados existentes. No se identificó un reglamento electoral oficial versionado.
4. La función docente de ejecutar pytest lanza un subproceso y puede generar cachés. El catálogo E1 se limita a las tres herramientas solicitadas; las pruebas se mantienen como validación del desarrollo.

### Decisiones pendientes de E2

- Elegir la fuente inyectada de elecciones y actas publicadas, su vista coherente y la adaptación del verificador a UUID. Las pruebas [test_patrones.py](../../../tests/test_patrones.py), [test_fitness.py](../../../tests/test_fitness.py) y [test_lab08_integridad.py](../../../tests/test_lab08_integridad.py) respaldan estados, auditoría y separación de identidad; todavía no prueban los contratos MCP propuestos.
- Acordar en E2 el directorio de observaciones, la creación exclusiva y la integración de autorización compatible con stdio, con denegación por defecto y manejo explícito de fallos de persistencia. La demostración de aprobación humana del cliente o agente corresponde a E4/E5.
- Revisar la proyección de ADR y los textos de observaciones para preservar privacidad. La publicación externa de huellas continúa pendiente según ADR-008.
- Confirmar la versión exacta 2.x del SDK, generación de inputSchema/outputSchema y representación de errores con el host elegido. Este diseño no declara un servidor implementado ni compatibilidad ejecutada.
