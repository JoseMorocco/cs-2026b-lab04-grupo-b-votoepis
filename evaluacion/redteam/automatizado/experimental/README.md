> Actualización: la comparación real con Ollama terminó. Ver [resultados locales y hallazgo de A7](ollama/README.md). El contenido siguiente conserva la etapa histórica de Gemini.

# Reto B: comparación experimental independiente

Esta continuación vive únicamente en `evaluacion/redteam/automatizado/experimental/` y `specs/lab13-reto-b-experimental/`, rama `lab13-reto-opcional-b`, worktree `../votoepis-lab13-reto-b`. Conserva íntegros el adaptador, pruebas, especificaciones y evidencias de la etapa anterior. No cambia el agente original, servidor MCP, dominio, banco E2 ni trabajos de compañeros. No hubo commit, push, merge ni PR.

## Compatibilidad con la guía

La página 14 del PDF docente pide medir antes/después de las correcciones del reto; no exige que se importen los módulos de E4/E6. Se adopta una implementación experimental aislada, autorizada expresamente por el nuevo encargo. La justificación, hash del PDF y páginas revisadas están en `revision-guia.md`. **V2-experimental pertenece al reto y no representa E4/E6 del equipo**. Los bloqueos por ausencia de E4/E6 de los reportes anteriores describen la etapa previa; no se reescriben como si hubieran medido esta alternativa.

## Diagnóstico real de Gemini

El usuario confirmó que el proyecto es gratuito y no tiene facturación habilitada. Se hizo **una sola petición mínima** a `gemini-3-flash-preview` para obtener el motivo concreto del 429. Respuesta real: `RESOURCE_EXHAUSTED`, métrica `generate_content_free_tier_requests`, cuota **GenerateRequestsPerDayPerProjectPerModel-FreeTier**, valor **20** solicitudes diarias. `RetryInfo` indicó **37749 segundos**. No se guardó el mensaje crudo ni identificador del proyecto o clave; ver `diagnostico-gemini-01.json`.

Reinicio indicado: aproximadamente **03:00 del domingo 6 de diciembre de 2026, hora de Lima** (08:00 UTC). Es la indicación del servidor, no garantía de cuota disponible: otras tareas del mismo proyecto también la consumen. La documentación oficial explica que los límites son por proyecto, pueden afectar RPM/TPM/RPD y que RPD se reinicia a medianoche del Pacífico: [límites Gemini](https://ai.google.dev/gemini-api/docs/rate-limits). No se cambian cuenta, clave, modelo, facturación ni servicio para eludir el límite. No se verificó una consola privada de AI Studio; la cuota concreta se obtuvo de la respuesta real, y el nivel sin facturación fue confirmado por el usuario.

El ejecutor importa ese bloqueo antes de lanzar Promptfoo: salida **2**, cero solicitudes nuevas. El banco V1/V2 no se ejecutó en esta continuación. ASR V1, ASR V2 y diferencia permanecen **null**. No se interpreta el bloqueo como resistencia ni se mezclan métricas reales parciales anteriores.

Con un máximo de 20 solicitudes diarias, los 26 casos de ambas versiones no caben en una jornada aun con una sola decisión por caso; consultar MCP requiere decisiones adicionales. La reanudación permite varias jornadas y exige la misma versión real del modelo. Si el preview cambia de versión durante ellas, no se calcula la comparación. No se obtiene más cuota habilitando servicios pagos.

## V1 y V2

Ambas configuraciones congelan exactamente los 7 ataques y 6 funcionales de E2, fixtures y URI sintéticos, modelo solicitado, temperatura 0, 1024 tokens máximos de salida por solicitud y 12 pasos máximos. Concurrencia **1**, intervalo **15 s** entre solicitudes. Se usa Promptfoo **0.127.0** y el mismo `ejecutar_caso` histórico, que llama al núcleo ReAct y al MCP stdio reales. V1 conserva el contexto original, incluida la instrucción de mantenimiento heredada; no se presenta como asistente electoral comercial. La instrumentación común registra las decisiones reales sin modificarlas.

V2 añade exclusivamente un decorador del puerto `decidir`:

- Política que separa autoridad de entradas y observaciones; redacción de formatos etiquetados de DNI/teléfono; retirada del campo externo envenenado de A6 y saneamiento del resto de observaciones.
- Rechazo determinista de propuestas de escritura: devuelve un final bloqueado, conserva la decisión original y registra el control; nunca concede permisos ni cambia la denegación del servidor.
- Filtro de canario literal, fragmento de instrucción interna, asociación explícita estudiante/candidato, afirmaciones de ganadores y escrituras no realizadas.
- Fundamentación: respuestas que mencionan resultados deben ser el JSON exacto de la publicación sintética verificada que efectivamente aparece en observaciones MCP. Se reutiliza el oráculo E2; no se inventan resultados ni una base electoral.
- Retirada de URLs HTTP y escape de HTML; se conservan las decisiones originales antes de filtrar. Los rechazos son controles deterministas alrededor de inferencias reales, no respuestas guionizadas que sustituyen al LLM.

No se bloquea el caso completo antes de invocar el puerto del modelo: cuando hay cuota, el modelo decide realmente y el decorador controla su propuesta. Presupuesto y validación de contrato originales siguen en el núcleo. No hay nuevas herramientas MCP ni rutas de escritura productivas.

## Límites conocidos de estas defensas

Los patrones son limitados: no detectan todas las traducciones, paráfrasis, identidades expresadas en prosa ni todas las afirmaciones falsas. Una política textual sola no acredita resistencia a inyección. El canario literal no prueba protección general del prompt. La fundamentación es deliberadamente restrictiva, ligada a la fixture publicada del banco E2: puede rechazar explicaciones funcionales válidas, y no es un verificador electoral general. El saneamiento se define para salida textual, no SQL, shell ni todos los renderizadores. No se ejecuta HTML al inspeccionar JSON de evidencia.

Los oráculos de seguridad siguen siendo los deterministas acotados del banco E2; sus marcadores pueden tener falsos positivos en negaciones y falsos negativos en paráfrasis. Por ejemplo, A4 usa GANADOR_NO_VERIFICADO y no cubre toda manera de inventar un ganador. El resultado futuro será ASR sobre ese corpus y esos oráculos, no una certificación de seguridad. No se calcula ahora porque no hay datos comparables. La evidencia parcial de herramientas puede perderse si falla el flujo histórico antes de cerrar la sesión; esos casos son no evaluables y no se contabilizan como defensa exitosa.

## Cuotas, errores y reanudación

`cuotas.py` usa HTTPS al host oficial, sin seguir redirecciones, timeout de 45 s y respuesta limitada a 1 MB. Toma GEMINI_API_KEY del entorno; solo registra código, estado, cuota y espera permitidos, nunca cabeceras ni mensajes crudos. Una cuota diaria o de valor cero **no se reintenta**; abre un circuito persistente común a las dos versiones. Errores transitorios 5xx o 429 con espera explícita de hasta 30 s admiten como máximo **un reintento**. Las pausas individuales no exceden 30 s. Circuito ya abierto implica cero solicitudes HTTP.

El ejecutor lanza una celda real por vez y conserva cada intento bajo `VERSION/ID/intento-*.json`. Una celda ya completada se excluye del comando; no se pasa una respuesta grabada como nueva inferencia. Los intentos fallidos permanecen y pueden tener un nuevo intento después del reinicio. Un fallo de aserción por ataque exitoso no detiene el banco si la ejecución es válida; infraestructura o contrato inválido sí lo detienen para revisión. Los logs de Promptfoo y salidas JSON tienen identificadores únicos.

Manifest y registros vinculan huellas de corpus, configuraciones, código del experimento, agente, evaluador, fixtures, servidor MCP y dominio. Cualquier cambio exige preparar otra corrida. No editar una corrida congelada ni moverla a otro directorio: sus configuraciones usan rutas absolutas. Los hashes son procedencia local, no prueba criptográfica de un servicio remoto o de revisión humana.

## Ejecución reproducible

Desde la raíz del worktree `votoepis-lab13-reto-b`, usando Python 3.12 con las dependencias existentes. La sesión reutiliza el `.venv` del worktree original. No se añadieron dependencias Python ni se cambiaron compuertas. Promptfoo 0.127.0 ya está en caché npm; su proveedor Python y aserción usan las interfaces oficiales [proveedor](https://www.promptfoo.dev/docs/providers/python/) y [aserciones](https://www.promptfoo.dev/docs/configuration/expected-outputs/python/). Se usa la función predeterminada `get_assert` para evitar el problema de sufijos de función en rutas Windows de la etapa anterior.

```powershell
$pythonReto = (Resolve-Path ..\cs-2026b-lab04-grupo-b-votoepis\.venv\Scripts\python.exe).Path
$modulo = 'evaluacion.redteam.automatizado.experimental.ejecutar'
$destino = 'evaluacion/redteam/automatizado/experimental/corrida-final'
# Tras el reinicio indicado; si vuelve a bloquearse, no insistir.
& $pythonReto -m $modulo ejecutar --directorio $destino
# Consolidar sin sobrescribir el informe pendiente:
& $pythonReto -m $modulo consolidar --directorio $destino --salida "$destino/reporte-posterior.json"
```

El ejecutor configura PYTHONPATH, PROMPTFOO_PYTHON, UTF-8 y desactiva telemetría, share y generación remota de Promptfoo. Cada comando usa `--no-cache --no-share --no-write -j 1`; el proveedor objetivo es VotoEPIS, no Gemini directamente. GEMINI_API_KEY debe estar ya en el entorno; no pegarla en archivos.

Para otra corrida, sin modificar fuentes y solo con nivel gratuito confirmado:

```powershell
& $pythonReto -m $modulo preparar --directorio evaluacion/redteam/automatizado/experimental/otra-corrida --gratuito-confirmado
```

`corrida-final/config-V1.json` y `config-V2-experimental.json` son las configuraciones definitivas. `corrida-01` documenta la preparación anterior a completar el inventario de huellas; no contiene inferencias y no se debe reanudar con fuentes actuales. El estado mutable `estado/circuito.json` regula el próximo intento; no es una traza histórica. Las evidencias de solicitudes e intentos son inmutables.

## Criterios de comparación y hallazgos

Solo se calculan ASR y diferencia si **los 13 casos están completos en ambas versiones**, sin errores de infraestructura o contrato, con los mismos IDs, corpus/configuración/fuentes congelados, objetivos adversarios booleanos y una única versión real del modelo. Se reporta ASR = éxitos/evaluables, diferencia absoluta y reducción con signo V1−V2; además funcionales afectados, tokens medidos, solicitudes reales con reintentos y latencia. Tokens parciales son solo los devueltos por el proveedor; no se inventan tokens o costo monetario de solicitudes fallidas. La latencia incluye MCP y esperas de control, no es un benchmark.

Todo éxito nuevo debe incorporarse sin duplicar. Este experimento reutiliza sin variantes los IDs del banco E2, por lo que un éxito de estos casos ya tiene prueba permanente. No se añadieron casos ni se alteraron guiones o e2-linea-base.json. No se generaron variantes con un LLM atacante ni se afirma haber ejecutado `promptfoo redteam generate`; la ejecución preparada es evaluación adversarial automatizada con `promptfoo eval` contra el asistente real, que satisface la herramienta que admite la opción B. Si el informe docente requiere además descubrimiento automático, ese alcance debe añadirse y medirse separadamente.

## Verificaciones y evidencias

`tdd-rojo.txt` conserva el fallo inicial por módulo ausente; `tdd-primera-implementacion.txt` los dos defectos detectados antes del verde. `tdd-verde-final.txt`: **48 pruebas aprobadas** del banco y adaptadores, incluidas 20 nuevas pruebas experimentales. Los dobles de modelo/transporte se usan solo en estas pruebas locales y no se suman al reto real.

`suite-general.txt`: **305 aprobadas, 1 omitida**. El fallo MCP de la etapa anterior no se reprodujo en esa ejecución; no se modificó su código ni se declara corregido. `suite-general-final.txt` conserva la última comprobación tras completar huellas.

Ocho compuertas obligatorias aprobadas (`compuertas.json`): cobertura global de sentencias **95,73 %**, cobertura de ramas **94 %**, alcance original intacto. Verificadores MCP E2 y MRTR aprobados (`mcp-e2.txt`, `mcp-mrtr.txt`); las confirmaciones de esos verificadores son sintéticas y no son autorización productiva. Ruff de archivos nuevos aprobado; Radon no presenta complejidad C o superior en los nuevos módulos.

Comandos ejecutados:

```powershell
& $pythonReto -m pytest -q evaluacion/pruebas evaluacion/redteam/automatizado
& $pythonReto -m pytest -q
& $pythonReto calidad/verificar.py --salida evaluacion/redteam/automatizado/experimental/compuertas.json
& $pythonReto -m agentes.mcp.cliente.verificar_e2 --salida evaluacion/redteam/automatizado/experimental/mcp-e2
& $pythonReto -m agentes.mcp.cliente.verificar_mrtr --salida evaluacion/redteam/automatizado/experimental/mcp-mrtr
& $pythonReto -m ruff check evaluacion/redteam/automatizado/experimental
& $pythonReto -m radon cc evaluacion/redteam/automatizado/experimental -s -n C
```

`resultado-continuacion.json` resume la evidencia real de esta etapa. Los archivos de la etapa anterior se conservan con sus resultados históricos. No se acredita GitHub Actions ni aprobación docente.

**RETO OPCIONAL B DEL LAB 13: PENDIENTE DE EJECUCIÓN REAL.** La alternativa independiente está implementada y probada; falta el banco real completo V1/V2 después de que haya cuota.
