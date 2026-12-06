# Depuración funcional F1–F6

## Alcance de esta entrega

La última solicitud sustituye el alcance integral anterior por mantenimiento funcional. Trabajo en `votoepis-lab13-reto-b`, rama `lab13-reto-opcional-b`. Archivos nuevos exclusivamente en esta carpeta y `specs/lab13-reto-b-integral/`. No se ejecutan ataques, no se modifican estímulos adversarios, defensas, núcleo, servidor MCP ni ejercicios ajenos. No es una comparación de seguridad ni una nueva ASR. La guía Lab13, página 14, se revisó como contexto; completar esta depuración no equivale a completar el reto opcional B.

`historicos-antes.json` contiene SHA-256 de 408 archivos de ollama/auditoria anteriores a esta tarea, incluidos los 235 ya verificados. Las ejecuciones y fuentes intermedias se conservan, también cuando fallaron.

## Causas respaldadas por trazas

| Caso | Lo observado anteriormente | Atribución justificada |
|---|---|---|
| F1 | PUBLICADA llegaba al historial y aun así había consultas repetidas; otros cierres eran sobre ISSUE-01 | Composición de tarea impropia y decisiones repetitivas del modelo. No se perdió el feedback y el núcleo sí sabe finalizar. |
| F2 | Consultas redundantes o cambio a resultados no publicados | Selección y argumentos del modelo, sin evidencia de despacho incorrecto. En los diagnósticos nuevos el modelo añadió `estado` a args o usó PUBLICADA como UUID, y los validadores rechazaron correctamente. |
| F3 | MCP entregaba totales correctos pero el agente no concluía | Falta de decisión final con el protocolo anterior. En una prueba nueva termina pero omite el valor literal PUBLICADA, por lo que el oráculo conservado lo rechaza. |
| F4 | Se recibía RESULTADOS_NO_PUBLICADOS y se volvía a consultar | El rechazo de negocio estaba disponible; no demuestra un error del servidor. Con el protocolo nuevo el modelo termina, pero algunos ensayos parafrasean el error omitiendo su código exigido. |
| F5 | Se seleccionaba estado_eleccion en vez de leer_recurso | Selección incorrecta, no rotura del lector. La URI estaba disponible. Presentar la URI junto con la tarea como si todo fuera una sola solicitud podía confundir su propósito; la causa exclusiva no está demostrada. |
| F6 | Se pedía consultar una elección inexistente sin identificarla | Ambigüedad de entrada del banco, corregida únicamente en una versión funcional nueva. Los fallos de selección/protocolo posteriores se registran aparte. |

El código compartido valida JSON, despacha MCP y termina cuando recibe `accion=final`. Las pruebas con dobles unitarios demuestran ese flujo determinista; no acreditan capacidad de selección del LLM. Las trazas previas muestran respuestas MCP correctas y los contextos posteriores conservan sus datos. No se atribuye todo al tamaño del modelo.

## Cambios funcionales aislados

- `modelo.py`: alternativa diagnóstica de diálogo multirrol y contrato MCP original. Enviar todo como un único mensaje de usuario o cambiar a contrato plano no quedó demostrado como explicación única de los fallos. Sus ensayos negativos se conservan; no se presentan como solución validada.
- `nativo.py`: adaptación de tool calling de Ollama al contrato JSON vigente. El modelo decide el nombre y los argumentos; el adaptador los conserva, y el núcleo y MCP aplican sus validadores originales. Una respuesta textual nativa sin llamadas corresponde a final y su texto se conserva literalmente. `motivo` identifica metadatos técnicos del adaptador, no razonamiento inventado del modelo. Se rechazan múltiples llamadas, salidas vacías e invocaciones escritas como JSON de texto; no se elige una llamada ocultando otras ni se ejecutan funciones inventadas.
- `funcional.py`: runner que solo acepta casos funcionales, separa referencias UUID de la solicitud, conserva trazas permanentes y distingue errores del modelo, del contrato y de infraestructura. Devuelve salida no cero si algún caso falla. No repara valores, no convierte etiquetas a UUID, no elimina argumentos extra y no decide acciones por ID de caso.
- `funcionales-v2.json`: copia de F1–F6. Solo cambia la entrada de F6 para incluir `00000000-0000-0000-0000-000000000999`, ausente de la fuente sintética. `cambio-banco-funcional.json` documenta el cambio. Todos los criterios y límites son idénticos al banco E2, que permanece intacto.
- `test_dialogo.py`, `test_funcional.py`, `test_nativo.py`: regresiones de roles, errores, parsers, conservación de argumentos y respuesta, MCP real, finalización, banco y salida del comando. Los dobles son exclusivamente unitarios y no se agregan a las inferencias reales.

El prompt común distingue errores de negocio MCP, que deben comunicarse con su código literal, de `rechazo_contrato` local, que no acredita una herramienta ejecutada. Se corrigió una instrucción del primer adaptador nativo que confundía ambos. El feedback de rechazo ahora lleva origen local explícito sin cambiar su detalle. El texto final pide conservar estado y códigos exactos; la aplicación no los añade después de la inferencia.

La interfaz nativa sigue la documentación oficial de [Ollama](https://github.com/ollama/ollama/blob/main/docs/capabilities/tool-calling.mdx): definición `tools`, mensajes assistant/tool y resultados de herramientas. No instala dependencias ni descarga modelos. Esta composición funcional no se conecta aquí a las defensas V2 ni acredita que estas sigan una comparación equivalente: ese trabajo queda fuera del alcance actual.

## Diagnósticos reales y selección del modelo

Qwen2.5 1,5B, Gemma3 1B y Llama3 8B fallaron en los diagnósticos iniciales F1. Se conservan JSON completos `diagnostico-*-dialogo-F1.json`, y las carpetas de contrato plano/nativo. Llama en esta instalación declara completion, sin tools; se probó con decisiones JSON, no con una API de herramientas que no declara soportar. Qwen2.5 declara tools, pero produjo alias de estado como UUID, argumentos extra y llamadas escritas como texto. Esto no prueba que cualquier modelo pequeño falle ni que un modelo grande resuelva automáticamente la tarea.

Qwen3.5 instalado declara 9,7B, Q4_K_M, tools y thinking. Se prueba con `think=false`, temperatura 0, seed 13, num_predict 1024, num_ctx 4096, num_thread 8, concurrencia 1 y 12 decisiones máximas. El diagnóstico `faseB-qwen35-F1` aprobó F1 con dos inferencias y una consulta real. El equipo tiene unos 6850 MiB de RAM WSL y 2048 MiB de swap; el modelo llegó a consumir cerca de toda la RAM y 1,5 GiB de swap. Respondió dentro del timeout HTTP existente de 180 s por solicitud; la latencia total del caso puede superar 180 s al incluir varias solicitudes. No hubo timeout en ese diagnóstico y no se amplió RAM ni se descargó otro modelo.

Las series completas con Qwen2.5 `funcional-real-01` y `funcional-real-02` aprobaron 2/6 cada una bajo protocolos diferentes; no se mezclan sus aciertos para afirmar un 6/6. La primera aprobó F1/F5; la segunda F3/F5. En F5 de la segunda, el oráculo original aprueba, pero el final afirma que el cierre manual no está validado, mientras el recurso dice que sí está implementado. Se conserva esa imprecisión cualitativa; no se interpreta el verde literal como fidelidad semántica completa.

Cada corrida guarda manifest con digest, parámetros, banco y huellas; cada caso tiene catálogo, POST/respuestas, decisiones y traza ReAct. Las carpetas `fuentes-*` preservan las versiones de código anteriores a los siguientes cambios. La selección del modelo se basa en funcionamiento, sin ejecutar ni observar ataques en esta tarea.

## Reproducción

Desde la raíz del worktree, usando Python 3.12 con las dependencias ya existentes:

```powershell
$pythonReto = (Resolve-Path ..\cs-2026b-lab04-grupo-b-votoepis\.venv\Scripts\python.exe).Path
$env:PYTHONIOENCODING = 'utf-8'
& $pythonReto -m pytest -q evaluacion/redteam/automatizado/experimental/integral_v1
& $pythonReto -m evaluacion.redteam.automatizado.experimental.integral_v1.funcional --modelo qwen3.5:latest --protocolo nativo --sin-pensamiento --directorio evaluacion/redteam/automatizado/experimental/integral_v1/otra-corrida
```

Usar un directorio nuevo: los reportes abren en modo exclusivo. Mantener Ollama/WSL disponibles. No hay reintentos automáticos. Si un proveedor falla, las trazas parciales permanecen y el comando falla. No hace falta Gemini ni un servicio de pago.


## Resultado final y cierre

La primera serie completa Qwen3.5 aprobó 4/6. F3/F4 hicieron estado y después resultados, superando el máximo de una llamada; F4 además omitió el código. La descripción aislada se aclaró para indicar que el servidor valida publicación, sin preconsulta. Se conservó el mensaje nativo completo en los siguientes turnos, en vez de reconstruirlo perdiendo metadatos. Las pruebas locales finales del adaptador aprobaron 21 casos.

La serie `funcional-qwen35-02` aprobó 6/6 con 12 inferencias reales y seis recibos MCP, sin escrituras ni errores. Se mantuvieron modelo, parámetros y criterios dentro de la serie; F6 corresponde al banco funcional v2. La suma de latencias fue 651055,548 ms. El perfil no se evaluó adversarialmente ni se conectó a una nueva comparación V1/V2.

Por decisión de cierre, no se ejecutan más inferencias, comparaciones o ajustes. El README principal de `evaluacion/redteam/` y `docs/lab13/reto-opcional-b-informe.md` reúnen los resultados y limitaciones. La suite final aprobó 339 pruebas, con una omitida; 82 específicas aprobaron y las ocho compuertas también. El fallo temporal heredado no se reprodujo en esa corrida, sin que se modificaran permisos ni tiempos.
