# Tareas propuestas HU-L12-01

**Pendientes; ninguna ejecutada en E2.** Requieren revisar [spec.md](spec.md),
P1–P6, y [plan.md](plan.md). Los commits siguientes son nombres sugeridos para
autorización futura, no permiso para registrarlos ahora.

| ID | Objetivo y archivos previstos (nuevos) | Dependencias | Finalización y pruebas | Escenarios | Compuertas | Commit sugerido |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Escribir contratos de aceptación rojos en tests/test_mesas.py y tests/test_resultados_mesa.py; conservar salida real en docs/lab12/sesion-ia.md | Validación humana P1–P6 | Cada escenario tiene prueba identificable; rojo por capacidad ausente, no por fixture mal formada, dependencia faltante o error ajeno. No implementar todavía. | S1–S10 | Pytest específico; siete compuertas como diagnóstico de línea base | `E3: contratos rojos de resultados por mesa` |
| T2 | Modelo mínimo y catálogo en src/votacion/mesas.py | T1 | Pruebas de UUID, patrón ASCII, casefold, clave por elección, colisión, ceros iniciales y códigos inválidos verdes; restantes tests rojos conservados | S3, S5 | Pytest unitario; siete compuertas y comparación con base | `E3: identidad de mesas sin colisiones` |
| T3 | Fuente sintética y validación de agregados en fuentes_mesa.py y resultados_mesa.py | T2; contrato de evidencia P5 acordado | Cero explícito; ausencia distinta de cero; candidatos válidos, enteros estrictos, sumas y partición conciliada. Pruebas de datos corruptos verdes sin reconstruir identidad–voto | S2, S5, S6, S9 | Pytest de agregados; siete compuertas sin cambiar umbrales | `E3: agregados sintéticos verificables por mesa` |
| T4 | Publicación y consulta protegidas en resultados_mesa.py; composición de adaptadores en fuentes_mesa.py | T3 | Éxito solo PUBLICADA+acta válida+permiso para escritura; cuatro estados previos denegados sin cargar/divulgar desglose; fuente ausente, acta inválida y falta de permiso sin efectos. Mantener consultas MCP intactas | S1, S4, S8, S9, S10 | Pytest de seguridad y aceptación; siete compuertas | `E3: publicación de mesas con autorización y acta` |
| T5 | Repositorio inmutable en memoria y creación atómica en fuentes_mesa.py | T4 | Repetición autorizada con alias devuelve mismo ID; cambio rechazado; dos solicitudes idénticas concurrentes crean una sola publicación; instantáneas intactas tras errores | S3, S7 | Pytest de idempotencia/concurrencia; siete compuertas | `E3: publicación atómica sin duplicados` |
| T6 | Integración, revisión de privacidad, refactorización justificada y evidencias; módulos nuevos, tests nuevos y docs/lab12/sesion-ia.md | T5 | S1–S10 verdes en incremento sintético; regresiones existentes intactas; ninguna prueba debilitada; cada refactorización explica la mejora y conserva verde antes/después; resultados y límites documentados, revisión humana antes de integrar | S1–S10 | Pytest específico, `python -m pytest -q`, `python calidad/verificar.py`, diff/check de nuevos archivos | `E3: evidencia TDD y regresión por mesa` |

Cada tarea de implementación conserva evidencia de su rojo → verde y se divide
de nuevo si mezcla responsabilidades. T1 es el inicio del TDD, no una solicitud
de escribir todos los módulos de una vez. El rojo por imports nuevos ausentes es
válido si se demuestra que es la funcionalidad planificada y no un error del entorno.
La coincidencia del nombre de un commit con la rúbrica no acredita su ejecución.

T1 solo comenzará en E3, después del commit documental de E2 y la aprobación de
P1–P6. Prever una organización de pruebas que permita ejecutar por separado cada
incremento: un import de una capacidad posterior todavía ausente no debe bloquear
la recolección de las pruebas de T2. No resolverlo con skip/xfail ni implementando
por adelantado. T2–T5 conservan su rojo → implementación mínima → verde de los
casos correspondientes y prevén un commit por tarea, autorizado explícitamente.
Los escenarios de tareas posteriores pueden seguir rojos; T6 exige todos verdes.

## Matriz escenarios–tareas

| Escenario | Preparación roja | Implementación mínima prevista | Cierre/regresión |
| --- | --- | --- | --- |
| S1 Éxito | T1 | T3, T4 | T6 |
| S2 Cero votos | T1 | T3 | T6 |
| S3 Alias y colisión | T1 | T2, T5 | T6 |
| S4 Seguridad temporal | T1 | T4 | T6 |
| S5 Inexistente/inválida | T1 | T2, T3, T4 | T6 |
| S6 Inconsistencia | T1 | T3, T4 | T6 |
| S7 Duplicado/alteración | T1 | T5 | T6 |
| S8 Sin autorización | T1 | T4 | T6 |
| S9 Acta/procedencia | T1 | T3, T4 | T6 |
| S10 Mesa sin publicación | T1 | T4 | T6 |

No se exige ocultar fallos iniciales de Ruff/Radon ni se habilita un merge con
compuertas fallidas por esta planificación. El equipo resolverá su tratamiento
en el ejercicio autorizado correspondiente, sin alterar E1 durante E2.

## Estados reales (E3, rama `feature/lab12-e3-e5`, BASE `d0a22f2cb200068d250cbe011217d9de256f85ab`)

Requisitos sin alterar; se registra solo el estado verificado real. P1–P6 siguen
pendientes de validación del equipo (operador confirmó hipótesis local; sin aprobación
de equipo declarada). Revisión humana ante integración pendiente. Sin push/merge/PR.

- **Línea base:** `python -m pytest -q` → 216 passed; siete compuertas 7/7 APROBADA
  (`docs/lab12/evidencias/base.json`, `base-pytest.log`, `base-verificar.log`).
- **T1 — rojo verificado:** pruebas escritas antes del código; 3 errores de colección
  por módulos ausentes (`src.votacion.mesas`, `src.votacion.fuentes_mesa`,
  `src.votacion.resultados_mesa`), no por fixture mal formada ni dependencia faltante.
  `docs/lab12/evidencias/t1-rojo.log`; siete compuertas ejecutadas con `t1.json`
  (pytest/cobertura FALLIDA por rojo T1; resto APROBADA). Prompt reutilizable
  `.github/prompts/implementar-tarea.prompt.md`. Sesión `docs/lab12/sesion-ia.md`.
  Commit `E3: contratos rojos de resultados por mesa`.
- **T2 — verde:** `src/votacion/mesas.py`; `python -m pytest -q tests/test_mesas.py`
  → 8 passed; UUID canónico, ASCII+casefold, clave por elección, colisión sin fusión,
  ceros iniciales; restantes rojos conservados; siete compuertas ejecutadas (`t2.json`;
  pytest/cobertura FALLIDA solo por tareas posteriores pendientes). Commit
  `E3: identidad de mesas sin colisiones`.
- **T3 — verde:** `src/votacion/fuentes_mesa.py`; `python -m pytest -q tests/test_fuentes_mesa.py`
  → 10 passed; cero explícito vs ausencia; candidatos válidos; enteros estrictos;
  sumas/partición reconciliada; testigo independiente; mesa vacía registrada;
  `resultados_mesa.py` no copiado; siete compuertas ejecutadas (`t3.json`; pytest/
  cobertura FALLIDA solo por T4 pendiente). Commit `E3: agregados sintéticos verificables por mesa`.
- **T4 — verde (con modificación temporal T4):** `src/votacion/resultados_mesa.py`
  (sin bloque `anterior … return anterior` en `publicar`, solo local/sintético);
  `python -m pytest -q tests/test_resultados_mesa.py -k 'not s3_s7 and not s7_conflicto'`
  → 18 passed, 2 deselected; S1/S2/S4/S5/S6/S8/S9/S10 verdes; **rojo T5 registrado**
  `-k 's3_s7 or s7_conflicto'` → 2 failed (S3/S7); siete compuertas (`t4.json`;
  pytest FALLIDA por S3/S7; cobertura y resto APROBADA). Commit
  `E3: publicacion de mesas con autorizacion y acta`.
- **T5 — verde:** `resultados_mesa.py` bloque final restaurado exacto;
  `-k 's3_s7 or s7_conflicto'` → 2 passed; `tests/test_mesas.py tests/test_fuentes_mesa.py
  tests/test_resultados_mesa.py` → 38 passed; siete compuertas **7/7 APROBADA** (`t5.json`);
  idempotencia con alias, ID conservado, conflicto sin sobrescritura, atomicidad bajo
  `RLock`, sin duplicados concurrentes; sin persistencia prometida. Commit
  `E3: publicacion atomica sin duplicados`.
- **T6 — verde:** específico 38 passed; general `python -m pytest -q` → **254 passed**;
  siete compuertas **7/7 APROBADA** (`t6.json`); cobertura 94.84%; Radon máx 10;
  privacidad e integración revisadas; S1–S10 verdes; regresiones intactas; ninguna prueba
  debilitada; sin refactorización adicional; sesión `docs/lab12/sesion-ia.md`; README E3;
  revisión humana ante integración pendiente. Commit `E3: evidencia TDD y regresion por mesa`.
