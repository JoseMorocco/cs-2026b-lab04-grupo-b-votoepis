# E3 — Pruebas de contrato e Inspector

Las pruebas de contrato viven en [test_servidor_mcp.py](test_servidor_mcp.py) y
usan el cliente oficial del SDK `mcp==2.3.0` contra la misma fábrica
`crear_servidor`. No intervienen un LLM, la red externa, elecciones reales ni
credenciales. Los datos provienen de `cliente/demostracion_e2.py`, que construye
elecciones, candidatos, votos, actas y huellas exclusivamente sintéticos.

## Versiones y transporte

| Elemento | Valor comprobado |
| --- | --- |
| Python | 3.12.16 |
| SDK | `mcp==2.3.0` |
| Transporte de negocio | stdio en E4/E5; el cliente oficial usa el transporte en memoria para las pruebas de contrato |
| Versión moderna | `2026-07-28`, negociada con `Client(..., mode="auto")` y `mode="2026-07-28"` |
| Cliente heredado | `2025-11-25`, negociada con `mode="legacy"` mediante `initialize` |
| Inspector | 2.17.0, interfaz web real |

Una prueba dedicada comprueba las tres negociaciones. El servidor anuncia el
catálogo completo en ambos modos. Las capturas de Inspector muestran la sesión
heredada `MCP 2025-11-25`, porque Inspector usa `initialize`.

## Resultado de pytest

Salida real en [pytest-e3.txt](pytest-e3.txt): 15 pruebas aprobadas. Cubren
catálogo determinista, descripciones y esquemas, exactamente una escritura y sus
anotaciones, salida estructurada de estado, totales publicados y huella, las
cuatro fases no publicadas sin fuga de conteos, UUID inválido y elección
inexistente recuperables, argumentos extra y observaciones inválidas, ADR válido
y traversal, prompt v3, escritura denegada sin archivos y escritura con
autorizador explícito, creación exclusiva y colisión sin sobrescritura.

```powershell
.\.venv\Scripts\python.exe -m pytest -q agentes/mcp/pruebas/test_servidor_mcp.py
```

La línea base antes de E3 fue 1 fallida y 158 aprobadas. Después de añadir las
15 pruebas de contrato la suite completa queda en 1 fallida y 173 aprobadas. El
único fallo es el heredado
`agentes/reto_democratico/test_democracia.py::test_comparacion_real_preserva_fuentes_y_mismo_cambio`,
que llama a `input()` bajo la captura de pytest. No se modificó ni se ocultó.
Salida completa en [pytest-e3-completo.txt](pytest-e3-completo.txt).

## Inspector

Arranque reproducible desde la raíz del repositorio. Se usa el arranque
sintético de solo lectura, no el servidor normal sin fuente electoral.

```powershell
npx -y @modelcontextprotocol/inspector --web --transport stdio -- `
  .\.venv\Scripts\python.exe -m agentes.mcp.cliente.demostracion_e2
```

En Linux se sustituye el intérprete por `.venv/bin/python`. Inspector imprime
una URL local con `MCP_INSPECTOR_API_TOKEN`; el token no se versiona. La sesión
se conectó con el interruptor del servidor `python` y se navegó por las pestañas
`Tools` y `Resources`.

### 1. Catálogo

![Catálogo de las tres herramientas](img/01-catalogo.png)

`Tools (3)` muestra `estado_eleccion`, `registrar_observacion` y
`resultados_parciales`. Las descripciones se entienden sin leer el código:
indican qué consulta realiza cada herramienta y que la escritura exige
autorización externa vinculada a los argumentos.

### 1b. Escritura anotada

![Detalle de la única herramienta de escritura](img/06-escritura-anotada.png)

Al seleccionar `registrar_observacion`, Inspector muestra su descripción
(«Crea una observación nueva solo con autorización externa vinculada a estos
argumentos») y sus cuatro campos obligatorios: `Eleccion Id`, `Categoria`,
`Titulo` y `Detalle`. Es la única herramienta que no es de lectura. La prueba de
contrato comprueba los valores exactos de las anotaciones:
`readOnlyHint=false`, `destructiveHint=false`, `idempotentHint=false` y
`openWorldHint=false` para la escritura; las otras dos son de lectura e
idempotentes.

### 2. Llamada correcta

![Consulta de estado de la elección publicada](img/02-llamada-correcta.png)

Argumentos exactos: `{"eleccion_id": "00000000-0000-0000-0000-000000000069"}`.
La elección es la PUBLICADA sintética de los fixtures. La respuesta muestra
`Arguments` y `Structured Output` con el mismo objeto
`{"eleccion_id": "...69", "estado": "PUBLICADA"}`. La herramienta aparece
anotada como `READ-ONLY` e `IDEMPOTENT`. El mensaje `TOOLS/CALL` termina en `OK`.

### 3. Llamada con error

![UUID inválido devuelto como error recuperable](img/03-llamada-error.png)

Argumento exacto: `{"eleccion_id": "no-uuid"}`. Inspector muestra `Tool Error`
con `{"error": {"codigo": "ENTRADA_INVALIDA", "mensaje": "Los argumentos no
cumplen el contrato."}}` y el mismo objeto en `Structured Output`. El mensaje no
expone la ruta, la traza Python ni el valor recibido. La conexión permanece
activa y puede ejecutarse otra llamada.

### 4. Recurso ADR válido

![Lectura del ADR-003 por la plantilla](img/04-adr-valido.png)

La plantilla `votoepis://adr/{numero}` con `numero=003` devuelve el título, el
estado y las secciones técnicas del ADR-003. La proyección no incluye nombres de
decisores. La respuesta es `text/markdown` y `RESOURCES/READ` termina en `OK`.

### 5. Recurso ADR inválido

![Número de ADR fuera de la lista permitida](img/05-adr-invalido.png)

`numero=004` produce `Read Error: Número de ADR no permitido.` No se abre ningún
archivo fuera de la lista fija. Las pruebas cubren además `004`, `000`, `../`,
`..%2F`, `%2e%2e%2f` y rutas con segmentos intermedios, todas rechazadas antes
de leer el sistema de archivos.

## Incidencia de compatibilidad encontrada y corregida

Inspector 2.17.0 reveló que el esquema de salida de unión generado por Pydantic
no incluía `type: "object"` en la raíz. El SDK aceptaba el resultado en Python,
pero la validación de cable de un cliente con `initialize` rechazaba
`tools/list` con `Handler returned an invalid result`. Se corrigió en
`ServidorMCP.list_tools` añadiendo `type: "object"` al `outputSchema` sin quitar
`anyOf` ni `$defs`. Las pruebas de E3 y las capturas se repitieron después del
cambio. La corrección mantiene los contratos de éxito y error de E2.

## Límites de la evidencia

Inspector es un cliente de pruebas, no un host de usuario. Sus capturas
acreditan el contrato y la interfaz, pero no sustituyen la aprobación humana ni
la ejecución en un host real. E4 y E5 cubren esas responsabilidades por
separado.
