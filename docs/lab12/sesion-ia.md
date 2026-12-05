# Sesión con IA — Laboratorio 12, E3 (HU-L12-01)

## Asistente real y modo

- **Asistente real:** asistente de IA automatizado en **modo agente** (ejecuta comandos,
  edita archivos, ejecuta pruebas). No es una persona; no se hace pasar por humano ni
  por otro integrante. Por política, la identidad del modelo subyacente no se declara.
- **No se inventa otra sesión.** Todo lo registrado aquí ocurre en esta misma sesión;
  los comandos y salidas citados son reales y reproducibles. No hay evidencia de una
  sesión independiente para producir pruebas ni de revisión humana.
- **Revisión humana:** pendiente. Las decisiones **P1–P6** del spec E2 siguen marcadas
  como propuestas pendientes de validación del equipo. Antes de integrar se solicitó
  confirmación al operador; el operador respondió «Confirmar P1–P6». **No se declara
  que el equipo haya aprobado**; para ejecución local de prototipo sintético se usa la
  propuesta como hipótesis. No hay push, merge, tag ni PR remoto.
- **Repositorio:** rama `feature/lab12-e3-e5`, BASE `d0a22f2cb200068d250cbe011217d9de256f85ab`.
- **Python 3.12.16**, entorno virtual `/tmp/opencode/votoepis-venv`, sin nuevas dependencias.
- **Datos:** solo sintéticos; sin datos personales reales; sin secretos; no se toca `q`.
- Emisión de votos, estados, actas, MCP, `antes/`, `fitness`, grabaciones, huellas y
  trazas históricas no se modifican. Pruebas preexistentes intactas.

## Prompt reutilizable (texto exacto)

Archivo `.github/prompts/implementar-tarea.prompt.md`, reutilizado en cada tarea
(`${input:hu}` = `hu-l12-resultados-mesa`, `${input:tarea}` = T1…T6):

```markdown
---
description: Implementar una tarea de HU-L12-01 mediante TDD
---
Lee AGENTS.md y specs/${input:hu}/spec.md, plan.md y tasks.md.
Implementa solo ${input:tarea}. Ejecuta primero la prueba roja relevante y luego el código mínimo. Conserva las pruebas anteriores; reutiliza contratos y funciones existentes. Ejecuta pytest y python calidad/verificar.py; no reduzcas umbrales ni agregues dependencias. Resume cambios, motivos, salidas reales, riesgos y decisiones pendientes. No hagas push. Al finalizar la tarea, entrega sus resultados para que el agente responsable registre exactamente el commit correspondiente según la secuencia establecida.
```

## Línea base (antes de editar)

- `python -m pytest -q` → **216 passed in 22.86s**, exit 0
  (`docs/lab12/evidencias/base-pytest.log`).
- `python calidad/verificar.py --salida docs/lab12/evidencias/base.json` →
  **7/7 APROBADA, Resumen: APROBADO**, exit 0 (`docs/lab12/evidencias/base-verificar.log`).
- Python 3.12.16; pytest 9.1.1; pytest-cov 7.0.0; ruff 0.14.10; bandit 1.9.2; radon 6.0.1.
- Cobertura base 94.9495%; Ruff 0 hallazgos; Radon máximo 10 (≤ B); Bandit 0 hallazgos.
- **Desviación honesta:** el enunciado menciona deuda heredada Ruff/Radon en E1, pero
  la medición real en este repo/rama muestra base verde. Se conserva el diagnóstico real.

## Registro por tarea

### T1 — Contratos rojos de resultados por mesa

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T1`.
- **Respuesta del asistente (resumen):** leer AGENTS.md, spec/plan/tasks; copiar
  `tests/test_mesas.py` y `tests/test_resultados_mesa.py` verbatim; crear
  `tests/test_fuentes_mesa.py` independiente (sin importar `ServicioMesas` ni
  `tests/test_resultados_mesa.py`); pruebas directas de `FuenteSintetica`
  (`comprobar_acta`, `resolver` conocida/desconocida con `resolver` antes de `desglose`,
  `desglose` mesa con votos/mesa vacía registrada, filas duplicadas, candidato desconocido,
  partición incompleta, cantidades no enteras en el acta, testigo incorrecto);
  pruebas directas de UUID canónico y ceros iniciales en `tests/test_mesas.py`;
  crear prompt reutilizable `.github/prompts/implementar-tarea.prompt.md`. No código productivo.
- **Decisión del equipo:** pendiente. Operador confirmó P1–P6 para hipótesis local;
  no se declara aprobación del equipo; revisión humana ante integración pendiente.
- **Motivo:** TDD rojo real por capacidades ausentes (no por fixture mal formada,
  dependencia faltante ni error ajeno); no usar skip/xfail; no implementar por adelantado.
- **Comando/salida real:**
  `python -m pytest -q tests/test_mesas.py tests/test_fuentes_mesa.py tests/test_resultados_mesa.py`
  → **3 errors in collection**, exit **2**: `ModuleNotFoundError: No module named 'src.votacion.mesas'`
  (tests/test_mesas.py), `No module named 'src.votacion.fuentes_mesa'` (tests/test_fuentes_mesa.py),
  `No module named 'src.votacion.mesas'` (tests/test_resultados_mesa.py).
  Log `docs/lab12/evidencias/t1-rojo.log`.
- **Siete compuertas (`python calidad/verificar.py --salida docs/lab12/evidencias/t1.json`):**
  dependencias/Ruff/Bandit/Radon/secretos APROBADA; **pytest FALLIDA; cobertura FALLIDA**
  (consecuencia directa del rojo T1; sin umbrales alterados); `Resumen: FALLIDO`, exit 1.
  Log `docs/lab12/evidencias/t1-verificar.log`.
- **Commit:** `E3: contratos rojos de resultados por mesa` (hash real en el registro git).

### T2 — Identidad de mesas sin colisiones

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T2`.
- **Respuesta del asistente (resumen):** crear `src/votacion/mesas.py` mínimo
  (`ErrorMesa`, `codigo_canonico` ASCII `^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$` + casefold,
  `uuid_canonico` UUID canónico estricto, `Catalogo` clave `(eleccion, codigo.casefold())`
  rechazando colisiones sin fusión). Sin cambios en emisión, estados ni MCP.
- **Rojo previo:** T1 conservado; `tests/test_resultados_mesa.py` sigue rojo por
  `No module named 'src.votacion.resultados_mesa'`, `tests/test_fuentes_mesa.py` por
  `No module named 'src.votacion.fuentes_mesa'` (tareas posteriores permitidas rojas).
- **Corrección propia honesta:** mi prueba añadida `test_uuid_canonico_estricto`
  usaba UUIDs sin letras a–f, así que `.upper()` no cambiaba la entrada; primer intento
  falló `DID NOT RAISE`. No es defecto de implementación ni se debilita la expectativa:
  se corrige el fixture a un UUID con letras hex (`UUID(int=0xABCDEF)`). Evidencia en
  logs t2-verde.log (fallo intermedio y verde final). Las pruebas obligatorias copiadas
  permanecen verbatim.
- **Decisión del equipo:** pendiente (P1 hipótesis local; sin aprobación declarada).
- **Motivo:** sintaxis antes que fuente; clave por elección; no recortar espacios ni
  transliterar Unicode; conservar ceros iniciales y guiones (MESA-A01 ≠ MESA-A1);
  mayúsculas/minúsculas alias de una sola mesa.
- **Comando/salida real:** `python -m pytest -q tests/test_mesas.py` →
  **8 passed**, exit 0. Log `docs/lab12/evidencias/t2-verde.log`.
- **Siete compuertas (`python calidad/verificar.py --salida docs/lab12/evidencias/t2.json`):**
  dependencias/Ruff/Bandit/Radon/secretos APROBADA; **pytest FALLIDA; cobertura FALLIDA**
  (rojos T1 pendientes de tareas posteriores; no son regresiones de T2); exit 1.
  Log `docs/lab12/evidencias/t2-verificar.log`.
- **Commit:** `E3: identidad de mesas sin colisiones`.

### T3 — Agregados sintéticos verificables por mesa

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T3`.
- **Respuesta del asistente (resumen):** crear `src/votacion/fuentes_mesa.py`
  (`Acta`, `Fila`, `evidencia`, `FuenteSintetica`) sin copiar `resultados_mesa.py`.
  `comprobar_acta`: elección conocida, PUBLICADA, acta presente, verificación inyectada,
  conteos estrictos (sin duplicados, candidatos de la elección, `type int`, >0);
  `resolver` valida catálogo completo y mesa registrada; `desglose` exige filas no nulas,
  testigo, ids de voto únicos no vacíos, mesa/candidato válidos, testigo independiente
  exacto y reconciliación total por candidato contra el acta; mesa registrada sin votos
  → conteos vacíos; cero explícito ≠ ausencia; partición completa con cada voto en una
  sola mesa. Sin tocar emisión ni identidad–voto.
- **Decisión del equipo:** pendiente (P2/P5 hipótesis; conteos pequeños y procedencia
  real P6 pendientes; canal confiable inyectado en prueba sintética).
- **Motivo:** separar fuente verificada de publicación; reutilizar
  `fitness.simular_auditoria.canonico/resumen/verificar` sin modificarlo; no reconstruir
  identidad–voto ni inferir mesa; no inventar votos para total cero.
- **Comando/salida real:** `python -m pytest -q tests/test_fuentes_mesa.py` →
  **10 passed**, exit 0. Log `docs/lab12/evidencias/t3-verde.log`. Pruebas directas
  independientes de T1 conservadas.
- **Siete compuertas (`python calidad/verificar.py --salida docs/lab12/evidencias/t3.json`):**
  dependencias/Ruff/Bandit/Radon/secretos APROBADA; **pytest FALLIDA; cobertura FALLIDA**
  (`No module named 'src.votacion.resultados_mesa'`, tarea T4 pendiente; no regresión);
  exit 1. Log `docs/lab12/evidencias/t3-verificar.log`.
- **Commit:** `E3: agregados sintéticos verificables por mesa`.

### T4 — Publicación con autorización y acta (modificación temporal T4)

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T4`.
- **Respuesta del asistente (resumen):** crear `src/votacion/resultados_mesa.py`
  a partir del bloque final, **exclusivamente** con la modificación temporal T4:
  en `publicar`, eliminar el bloque desde `anterior = self._publicaciones.get((e, m))`
  hasta `return anterior` inclusive; así cada publicación válida reemplaza la anterior.
  `PublicacionMesa` inmutable; `ServicioMesas` con `RLock`, snapshot defensivo
  (`MappingProxyType`); validación de sintaxis primero (`ENTRADA_INVALIDA`), luego
  fuente/estado/acta (`FUENTE_NO_DISPONIBLE`, `ELECCION_NO_ENCONTRADA`,
  `RESULTADOS_NO_PUBLICADOS`, `ACTA_NO_DISPONIBLE`, `DATOS_INCONSISTENTES`), luego
  autorización inyectada denegación-por-defecto ligada a elección/mesa/huella/testigo
  (`APROBACION_REQUERIDA`), `resolver` (`MESA_NO_ENCONTRADA`), proyección;
  `consultar` exige `PUBLICADA`+acta+procedencia y publicación propia revalidada
  (`MESA_NO_PUBLICADA`, `DATOS_INCONSISTENTES`); ningún error devuelve conteos ni muta.
- **Decisión del equipo:** pendiente. Incremento **únicamente local y sintético, nunca
  desplegado**; la modificación T4 es temporal y se restaura en T5.
- **Motivo:** TDD; comprobar publicación/consulta/seguridad antes de atomicidad;
  no aceptar autorización del solicitante; conservar autorización exigida también en repetición.
- **Comandos/salidas reales:**
  - `python -m pytest -q tests/test_resultados_mesa.py -k 'not s3_s7 and not s7_conflicto'`
    → **18 passed, 2 deselected**, exit 0 (S1,S2,S4,S5,S6,S8,S9,S10 verdes).
    Log `docs/lab12/evidencias/t4-verde.log`.
  - Rojo T5 pendiente registrado:
    `python -m pytest -q tests/test_resultados_mesa.py -k 's3_s7 or s7_conflicto'`
    → **2 failed**, exit 1: `test_s3_s7_alias_repeticion_concurrente`
    (`len(set(resultados))==1` → 8 distintos; ids regenerados) y `test_s7_conflicto`
    (`CONFLICTO_PUBLICACION` no lanzado; se sobrescribe). Log `docs/lab12/evidencias/t4-rojo-s3-s7.log`.
- **Siete compuertas (`python calidad/verificar.py --salida docs/lab12/evidencias/t4.json`):**
  cobertura APROBADA; **pytest FALLIDA** (S3/S7 rojas por modificación temporal T4);
  dependencias/Ruff/Bandit/Radon/secretos APROBADA; exit 1. Log `docs/lab12/evidencias/t4-verificar.log`.
- **Commit:** `E3: publicacion de mesas con autorizacion y acta`.

### T5 — Publicación atómica sin duplicados

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T5`.
- **Respuesta del asistente (resumen):** sustituir `resultados_mesa.py` por el bloque
  final completo, restaurando en `publicar` exactamente:
  `anterior = self._publicaciones.get((e, m))`; si `anterior is not None`:
  contenido normalizado distinto → `CONFLICTO_PUBLICACION` sin sobrescribir; contenido
  igual → `return anterior` conservando ID y registro íntegro; repetición **autorizada**
  siempre; sin permiso `APROBACION_REQUERIDA`; comprobación+creación atómica bajo
  `RLock` (una sola publicación ante 8 concurrentes; alias no duplica); snapshot defensivo.
- **Rojo previo T4 conservado:** `docs/lab12/evidencias/t4-rojo-s3-s7.log`
  (S3/S7 rojas con la modificación temporal T4); no se borran pruebas ni expectativas.
- **Decisión del equipo:** pendiente (P4 hipótesis; unicidad solo en instancia de memoria;
  no se promete durabilidad entre procesos ni persistencia; canal confiable pendiente).
- **Motivo:** idempotencia P4; atomicidad; contenido comparado (elección, mesa, conteos
  ordenados, referencias de evidencia; no capitalización ni metadatos nuevos);
  `CONFLICTO_PUBLICACION` no sustituye lo publicado.
- **Comandos/salidas reales:**
  - `python -m pytest -q tests/test_resultados_mesa.py -k 's3_s7 or s7_conflicto'`
    → **2 passed, 18 deselected**, exit 0. Log `docs/lab12/evidencias/t5-s3-s7-verde.log`.
  - `python -m pytest -q tests/test_mesas.py tests/test_fuentes_mesa.py tests/test_resultados_mesa.py`
    → **38 passed**, exit 0. Log `docs/lab12/evidencias/t5-verde.log`.
- **Siete compuertas (`python calidad/verificar.py --salida docs/lab12/evidencias/t5.json`):**
  **7/7 APROBADA, Resumen: APROBADO**, exit 0. Log `docs/lab12/evidencias/t5-verificar.log`.
- **Commit:** `E3: publicacion atomica sin duplicados`.

### T6 — Integración, privacidad, regresión y evidencias

- **Prompt exacto aplicado:** `.github/prompts/implementar-tarea.prompt.md` con
  `hu=hu-l12-resultados-mesa`, `tarea=T6`.
- **Respuesta del asistente (resumen):** ejecutar suite específica, general y siete
  compuertas; revisión de privacidad/integración/diff; completar sesión; nota breve E3
  en README (no E8); estados reales en tasks.md; incluir evidencias; **sin séptimo commit**;
  **sin refactorización adicional** (no hay mejora concreta justificada; se conserva verde).
- **Revisión de privacidad e integración (verificada, no inventada):**
  `PublicacionMesa` no contiene `filas`, `estudiantes`, identidades ni votos individuales
  (S1); sin totales antes de PUBLICADA ni sin acta válida (S4,S9); sin divulgación en
  errores; conteos por candidato UUID ordenados, enteros estrictos; mesa registrada sin
  votos → total 0 vs ausencia `MESA_NO_ENCONTRADA`/`MESA_NO_PUBLICADA`/`DATOS_INCONSISTENTES`;
  autorización inyectada ligada a elección+mesa+huella+testigo, denegación por defecto,
  sin aceptar aprobación del solicitante (S8); P6 conteos pequeños pendiente; procedencia
  real/canal confiable pendiente; no se afirma TOCTOU resuelto en producción ni persistencia.
- **Integridad de pruebas:** pruebas obligatorias copiadas verbatim; ninguna prueba
  preexistente modificada/eliminada/omitida/xfail; sin bajar umbrales; sin nuevas
  dependencias; sin cambios en emisión de votos, estados, actas, MCP, `antes/`, `fitness`,
  grabaciones, huellas ni trazas; no se toca `q`. `git diff` revisado.
- **Decisión del equipo:** pendiente (revisión humana ante integración; P1–P6 sin
  aprobación declarada; PR remoto/CI remota no existen por no hacer push).
- **Motivo:** cerrar E3 con evidencia real reproducible; límites explícitos.
- **Comandos/salidas reales:**
  - `python -m pytest -q tests/test_mesas.py tests/test_fuentes_mesa.py tests/test_resultados_mesa.py`
    → **38 passed**, exit 0. Log `docs/lab12/evidencias/t6-especifico.log`.
  - `python -m pytest -q` → **254 passed in 30.70s**, exit 0 (base 216 + 38 nuevas;
    ninguna preexistente rota). Log `docs/lab12/evidencias/t6-general.log`.
  - `python calidad/verificar.py --salida docs/lab12/evidencias/t6.json` → **7/7 APROBADA**,
    exit 0. Log `docs/lab12/evidencias/t6-verificar.log`.
- **Métricas reales:** cobertura sentencias **94.84%** (≥85); Radon máximo **10** (≤B);
  Ruff 0; Bandit 0; secretos 0; dependencias sin cambios; Python 3.12.16.
- **Riesgos restantes:** memoria no durable; concurrencia solo por `RLock` en una
  instancia; fuente mutable solo simula corrupción; no TOCTOU en producción; canal
  confiable/instantánea coherente/persistencia futuros; P6 conteos pequeños; sin
  prueba en Python 3.13; sin CI remota verificada.
- **Commit:** `E3: evidencia TDD y regresion por mesa`. Conteo BASE..HEAD = 6 (verificado).
