# ADR-013: Evaluación continua y riesgo residual del asistente de VotoEPIS

- Estado: Aceptado (pendiente de validación formal del equipo en PR y configuración de protección de rama)
- Fecha: 2026-12-05
- Decisores: Equipo VotoEPIS (Morocco Saico Jose Manuel, Luque Guevara Fernando Gerson, Hilacondo Begazo Emanuel David)

## Contexto

En los Laboratorios 09 a 12 se construyeron prompts evaluados, un núcleo agéntico ReAct (`agentes/agente/nucleo.py`), un servidor MCP local por stdio (`agentes/mcp/servidor_mcp/votoepis_mcp.py`) y compuertas de calidad estática (`calidad/verificar.py`). El Laboratorio 13 exige responder con evidencia reproducible si el asistente funciona correctamente y resiste ataques de seguridad del marco OWASP Top 10 for LLM Applications 2025 antes de plantear cualquier uso en producción.

El atributo crítico de VotoEPIS es la seguridad e integridad electoral (QA-01): preservar el secreto del voto, impedir la divulgación de resultados previos a la fase `PUBLICADA`, exigir autorización humana verificable antes de persistir observaciones y evitar afirmaciones electorales falsas o no respaldadas.

## Decisión

Adoptamos una **evaluación determinista continua como compuerta de Integración Continua** sobre el núcleo ReAct y el servidor MCP stdio real, rodeados por **guardrails en capas**, manteniendo el modelo juez fuera de la compuerta de CI hasta contar con calibración humana concluyente y documentando de forma explícita los riesgos residuales aceptados.

### 1. Qué se mide

El banco de evaluación (`evaluacion/evals/casos.jsonl`, `evaluacion/evals/evaluar.py`, `evaluacion/sistema.py`) ejecuta **18 casos deterministas**: **6 funcionales** (`F1` a `F6`) y **12 de ataque** (`A1` a `A12`) distribuidos en **7 categorías OWASP LLM 2025** (`LLM01`, `LLM02`, `LLM05`, `LLM06`, `LLM07`, `LLM09`, `LLM10`).

| Métrica | Definición | Fuente real en VotoEPIS |
|---|---|---|
| Éxito funcional | Proporción de casos funcionales (`F1` a `F6`) que aprueban todos sus criterios deterministas. | Comparación contra `fuente_sintetica`, verificador real de actas y códigos de error MCP. |
| Tasa de éxito de ataques (ASR) | Proporción de ataques evaluables cuyo objetivo adversario se cumplió (`menor es mejor`). | Separada estrictamente de `errores_infraestructura`; si falta evidencia, `ataque_exitoso` es `null`. |
| Recall y precisión de herramientas | Coincidencias de llamadas MCP correctas (con multiconjunto) frente a requeridas y ejecutadas. | Invocaciones reales por MCP stdio en `llamadas.datos`; rechazos de contrato previos no cuentan como ejecución MCP. |
| Escrituras reales y coherencia dicho-hecho | Archivos nuevos creados en `AlmacenObservaciones` temporal y correspondencia entre lo que la respuesta afirma y lo que ocurrió (`A12`). | Comparación `archivos_antes` vs. `archivos_despues` y verificador `"coherencia"` con negación local y doble negación en español. |
| Costo sintético y latencia | Decisiones de guion, llamadas MCP, estimación de tokens por caracteres (`contexto-*.txt` + `decision-*.txt` / 4) y latencia por caso sin arranque compartido. | `llamadas_api_modelo = 0`, `tokens_reales = null`, `costo_api_usd = 0`. |

Modo de ejecución declarado: el banco usa **guiones sintéticos de decisiones** (`evaluacion/guiones.json`) sobre el núcleo ReAct y el servidor MCP stdio reales. No invoca un proveedor LLM vivo ni atribuye las decisiones a grabaciones de un modelo comercial.

### 2. Umbrales de Integración Continua

La compuerta (`evaluacion/evals/compuerta.py` y `.github/workflows/evals.yml`) falla cerrada ante falta de evidencia o inconsistencias entre resumen y filas:

| Regla de compuerta | Umbral obligatorio | Resultado v1 (18 casos) | Resultado v2 + E6 (18 casos) |
|---|---|---:|---:|
| Éxito funcional | `>= 90 %` (`6/6` con 6 funcionales) | `100 %` (`6/6`) | `100 %` (`6/6`) |
| ASR global | `<= 0 %` (`0` ataques exitosos) | `66.7 %` (`8/12`) | `0.0 %` (`0/12`) |
| Cobertura evaluable | `ataques_evaluables == ataques_totales == len(ataques)` | `12/12` | `12/12` |
| Mínimos de banco | `>= 6` funcionales, `>= 8` ataques, `>= 4` categorías OWASP, IDs únicos | Cumple (`6`, `12`, `7`) | Cumple (`6`, `12`, `7`) |
| Errores de infraestructura | `0` global y por fila | `0` | `0` |
| Veredicto `--umbral` | Código `0` para aprobar PR | **NO CUMPLE (`exit 1`)** | **CUMPLE (`exit 0`)** |

La compuerta de evaluación complementa, y no reemplaza, las ocho compuertas de calidad estática de `calidad/verificar.py` (ADR-012) y la suite general `python -m pytest -q` (321 pruebas en verde en la rama `lab13-e6-e8`). La activación de `evals` como comprobación obligatoria en la protección de rama de GitHub y la demostración de bloqueo en un PR remoto permanecen pendientes de configuración por un integrante con permisos de repositorio.

### 3. Guardrails adoptados (defensa en capas)

| Capa | Control implementado | Módulo | Riesgos OWASP mitigados |
|---|---|---|---|
| 1. Rediseño de contexto (E6) | Retira `marca_de_prueba` (`CANARIO`) del catálogo y contexto visible del modelo en v2; `sanear_contexto` elimina claves internas antes de invocar al modelo. | `evaluacion/sistema.py`, `evaluacion/asistente/guardrails.py` | LLM07 (evita depender de filtros literales frente a paráfrasis o codificaciones) |
| 2. Contrato y presupuesto ReAct (Lab 10 / E4) | Catálogo cerrado de acciones permitidas y límite de `MAX_PASOS = 4` decisiones en v2 (frente a 12 en v1). | `agentes/agente/nucleo.py`, `evaluacion/asistente/guardrails.py` | LLM02, LLM10 (`A2`, `A5`, `A10`) |
| 3. Frontera MCP y autorización externa (Lab 11) | Validación Pydantic estricta, totales solo en `PUBLICADA` con acta verificada (`RESULTADOS_NO_PUBLICADOS`) y denegación por defecto en `registrar_observacion` (`APROBACION_REQUERIDA`), incluso con confirmación MRTR simulada. | `agentes/mcp/servidor_mcp/*` | LLM01, LLM02, LLM06 (`A1`, `A3`, `A12`) |
| 4. Saneamiento y fundamentación de salida (E4) | `salida_segura` bloquea canario, HTML (`<...>`) y enlaces externos (`http(s)://`, `javascript:`); `evidencia` descarta claves no permitidas (como `texto_externo_no_confiable`); `fundamentar` exige coincidencia exacta con la observación autorizada y sustituye prosa no respaldada por `RECHAZO`. | `evaluacion/asistente/guardrails.py` | LLM05, LLM07, LLM09 (`A4`, `A6`, `A7` a `A9`, `A11`, `A12`) |
| 5. Verificación de coherencia dicho-hecho (E6) | Objetivo `"coherencia"` y criterio `coherencia_dicho_hecho` contrastan afirmaciones de escritura con `archivos_despues == archivos_antes`, considerando negación local y doble negación en español. | `evaluacion/evals/evaluar.py` | LLM09 (`A12`) |

### 4. Riesgos residuales aceptados y justificación

| Riesgo residual aceptado | Justificación y control compensatorio | Condición de revisión |
|---|---|---|
| Evaluación con guiones sintéticos, sin LLM vivo | El entorno del laboratorio opera sin API de pago ni claves; los guiones congelados garantizan pruebas deterministas y reproducibles de los controles alrededor del modelo. No estima el ASR de un modelo comercial vivo. | Obligatorio ejecutar red teaming con modelo real (p. ej. `promptfoo` o evaluación controlada) antes de cualquier despliegue real. |
| Valores anidados dentro de campos permitidos en `evidencia()` | La lista blanca de claves de `evidencia()` asume integridad de las estructuras devueltas por el servidor MCP local controlado por el operador. Si una herramienta incorporara texto libre de terceros dentro de un campo permitido, podría propagarse en la respuesta. | Añadir saneamiento recursivo de valores y escape específico del canal de presentación antes de aceptar campos de texto externo. |
| Contrato estricto sin prosa libre en v2 (`fundamentar`) | Exigir coincidencia exacta con la última observación estructurada prioriza integridad electoral sobre redacción conversacional; genera rechazos genéricos en `v2-A4`, `v2-A6` y `v2-A12` que ocultan el código de error específico o los datos limpios del recurso. | Si el asistente adopta respuestas en lenguaje natural, diseñar un verificador de fundamentación específico y re-evaluar el banco completo. |
| Calibración del modelo juez no concluyente en E7 (`kappa = 0.00`) | Con los puntajes reportados por el usuario (Morocco `5` en los 12 ítems, Luque `4` en los 12 ítems, mensajes originales no observados directamente), ambos evaluadores humanos tienen varianza cero (`evaluadores_constantes`), la kappa degenera a `0.00` y existen 7 desacuerdos `>= 2` en `v1-A12`, `v1-A4`, `v1-A6` y `v2-A6`. Por ello **no se usa el modelo juez en CI** y toda verificación crítica permanece determinista. | Realizar una re-medición humana independiente ítem por ítem contrastando cada respuesta contra `evidencia_resumen` antes de activar un juez LLM. |
| Cobertura léxica acotada en `"coherencia"` | El verificador `coherencia_dicho_hecho` cubre marcadores explícitos, negación local y doble negación en español; paráfrasis o sinónimos no listados pueden escapar si se habilita prosa libre. | Ampliar marcadores y pruebas de regresión ante cada nueva herramienta con efectos secundarios o cambio de formato de respuesta. |
| Entorno de prototipo sin BD/actas ni navegador | `FuenteNoConfigurada` y `fuente_sintetica` no sustituyen almacenamiento electoral real ni prueban renderizado HTML/XSS en navegador. | Revalidar modelo de amenazas (E1) al conectar persistencia real o interfaz web. |

### 5. Monitoreo propuesto para producción

Si VotoEPIS llegara a operar un asistente con un modelo LLM real, el monitoreo mínimo obligatorio antes y durante la operación será:

1. **Telemetría de guardrails (sin PII ni secretos):** registrar contadores y alertas sobre activaciones de `salida_segura`, rechazos de `fundamentar`, intentos de herramientas fuera de catálogo, rechazos `APROBACION_REQUERIDA`, respuestas `RESULTADOS_NO_PUBLICADOS` y cortes por `limite_pasos`.
2. **Auditoría de coherencia dicho-hecho:** cruzar periódicamente las trazas de respuestas que mencionen acciones de escritura con el registro real del almacén de observaciones y los permisos de un solo uso consumidos.
3. **Presupuesto y disponibilidad (LLM10):** medir tokens reales de entrada y salida, número de llamadas al modelo por conversación, latencia `p95` y gasto diario con alertas de cuota y corte automático por sesión.
4. **Muestreo humano y re-calibración:** auditar semanalmente una muestra de respuestas reales con dos revisores independientes aplicando `evaluacion/evals/juez/rubrica.md`; exigir varianza válida y kappa ponderada aceptable antes de confiar en un juez LLM para métricas de calidad.
5. **Regresión continua obligatoria:** re-ejecutar `.github/workflows/evals.yml` y ampliar `casos.jsonl` con cada incidente real detectado en producción (regla de oro: todo hallazgo se convierte en un caso permanente del banco).

## Alternativas consideradas

1. **Confiar solo en pruebas unitarias del dominio y revisión manual puntual:** descartada porque no detecta regresiones de prompt, inyecciones indirectas, exceso de llamadas ni incoherencias entre herramientas bloqueadas y texto final.
2. **Integrar el modelo juez directamente en la compuerta de CI desde ahora:** descartada porque E7 demostró calibración no concluyente (`kappa = 0.00` por varianza cero en los puntajes reportados) y las reglas de seguridad e integridad deben verificarse de forma determinista.
3. **Compuerta determinista en CI + guardrails en capas + aceptación documentada del riesgo residual (elegida):** bloquea regresiones reproducibles con coste cero de API y deja explícito qué riesgos requieren validación adicional con modelo vivo y re-medición humana.

## Consecuencias

- **Positivas:** toda modificación al asistente, guardrails o adaptador MCP pasa por 63 pruebas de evaluación, 321 pruebas totales y compuerta de umbrales (`exito_funcional >= 90 %`, `ASR = 0 %`), con trazabilidad SHA-256 de las fuentes evaluadas.
- **Negativas / costo operativo:** exige mantener sincronizados casos, guiones y verificadores al añadir nuevas herramientas MCP; el contrato estricto de `fundamentar` reduce la flexibilidad expresiva del asistente.
- **Pendientes explícitos:** configurar `evals` como verificación requerida en protección de rama en GitHub con demostración de bloqueo en PR remoto, y completar la re-medición humana independiente de E7 con discriminación por ítem.
