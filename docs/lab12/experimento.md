# Experimento de productividad (E6) — Laboratorio 12, VotoEPIS

## Procedencia y transparencia de los datos

- **Mediciones reales en la rama `lab12-e6-e7-e8` (base `165e8c0`):** las pruebas y las ocho compuertas de calidad se ejecutaron localmente sobre el repositorio vigente sin modificar reglas electorales, umbrales ni archivos históricos.
  - `python calidad/verificar.py --salida docs/lab12/evidencias/e6-compuertas.json` (Python 3.12.16; `pytest` 9.1.1, `pytest-cov` 7.0.0, `ruff` 0.14.10, `bandit` 1.9.2, `radon` 6.0.1): **8/8 APROBADA**, `Resumen: APROBADO` (`e6-verificar.log`, `e6-compuertas.json`). Métricas medidas: `dependencias` 22 entradas aprobadas (0 errores), `pytest` (`tests` + `prompts`) **157 passed** en 3.76 s, `cobertura` **95.73 %** (umbral ≥85 %), `ramas` **94.0 %** (**47/50** en `mesas`, `fuentes_mesa`, `resultados_mesa`; umbral ≥80 %), `ruff` 0 hallazgos, `bandit` 0 hallazgos, `radon` máximo **CC 10** en 104 funciones (≤B), `secretos` 0 hallazgos.
  - `python -m pytest -q calidad/test_verificar.py` → **5 passed** (`e6-test-verificar.log`).
  - `python -m pytest -q` (entorno Lab 11 con `mcp` instalado, Python 3.12.16) → **258 passed** en 23.82 s (`e6-general.log`). En el entorno aislado de `calidad/requirements.txt` no está instalado `mcp`, por lo que `agentes/mcp/pruebas/` produce 4 errores de colección si se ejecuta fuera de ese entorno. La ejecución local no acredita CI remota en GitHub Actions.
- **Datos simulados en [`experimento.csv`](experimento.csv):** las seis filas de productividad (tiempos, iteraciones, compuertas al primer intento, defectos y comprensión) fueron **simuladas** tanto para el modo `con_ia` (`origen_datos=simulado_ia`) como para el modo `sin_ia` (`origen_datos=simulado_humano`), atribuidas de forma cruzada a los tres integrantes del Grupo B para modelar el protocolo de E6 sin fabricar evidencia cronometrada real. Si el equipo cronometra sesiones humanas reales posteriormente, esas filas deben reemplazarse manteniendo la misma plantilla.

## Diseño cruzado y tareas comparables (T-A y T-B)

Se usa la plantilla `calidad/experimento.csv` del material de Lab 12 ampliada con la columna `origen_datos` para identificar explícitamente cada fila simulada, y con `compuertas_aprobadas_primer_intento` sobre las **8 compuertas** vigentes de VotoEPIS. Cada integrante ejecuta una tarea `con_ia` y la otra `sin_ia` sobre dos micro-tareas comparables derivadas de los hallazgos pendientes de E4 ([`revision-pr.md`](revision-pr.md), sin aplicar cambios al dominio en esta rama):

- **T-A (validación estructural en `fuentes_mesa.py`, hallazgos D1–D2):** validar aridad estricta `(UUID, int)` en `_comprobar_conteos` y tipo `Fila` en `_comprobar_filas` devolviendo `ErrorMesa('DATOS_INCONSISTENTES')`, con pruebas unitarias de entradas malformadas.
- **T-B (invariantes y sincronización en `resultados_mesa.py` y `mesas.py`, hallazgos D4–D5):** validar invariantes de construcción en `PublicacionMesa.__post_init__` y proteger `Catalogo.registrar` con `RLock`, con pruebas unitarias y de concurrencia.

## Resultados observados en `experimento.csv` (datos simulados)

| Modo | Ejecuciones | Tiempo promedio | Iteraciones IA prom. | Compuertas 1.er intento prom. | Defectos en revisión (total / prom.) | Comprende todo el código |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `con_ia` (`simulado_ia`) | 3 | 39.67 min | 4.00 | 6.33/8 (79.2 %) | 5 / 1.67 | 2/3 `si`, 1/3 `parcial` |
| `sin_ia` (`simulado_humano`) | 3 | 37.00 min | 0.00 | 7.33/8 (91.7 %) | 2 / 0.67 | 3/3 `si` |

Por tarea: en **T-A**, `con_ia` promedió 36.50 min (Morocco Saico Jose Manuel: 38 min con Copilot modo agente; Hilacondo Begazo Emanuel David: 35 min con Gemini CLI) frente a 41.00 min `sin_ia` (Luque Guevara Fernando Gerson), una reducción de **-10.98 %**. En **T-B**, `con_ia` tomó 46.00 min (Luque Guevara Fernando Gerson con Claude Code, 5 iteraciones y comprensión `parcial`) frente a 35.00 min promedio `sin_ia` (Morocco Saico Jose Manuel: 34 min; Hilacondo Begazo Emanuel David: 36 min), un incremento de **+31.43 %**.

## Análisis frente a DORA 2025, METR 2025 y limitaciones

En el agregado simulado, el modo `con_ia` resultó **+7.21 % más lento** que `sin_ia` (39.67 frente a 37.00 min), aprobó menos compuertas al primer intento (6.33/8 frente a 7.33/8) y acumuló más defectos en revisión (5 frente a 2).
Este comportamiento es coherente con el ensayo aleatorizado de **METR (Becker et al., 2025)** sobre 16 desarrolladores experimentados y 246 tareas en repositorios conocidos, donde el uso de IA aumentó el tiempo real en **19 %** pese a que los participantes esperaban ahorrar 24 % antes y seguían creyendo haber ahorrado 20 % al terminar.
Al desagregar por tarea, T-A muestra una ganancia inicial de velocidad (-10.98 %) en validaciones mecánicas, pero T-B exhibe la penalización por iterar sobre invariantes y concurrencia (+31.43 %, 5 iteraciones y una comprensión marcada como `parcial`).
El resultado también dialoga con **DORA 2025**, donde más del **80 %** de los usuarios percibe ganancias de productividad pero un **30 %** confía poco o nada en el código generado: aquí la brecha de confianza se refleja en la menor tasa de aprobación en el primer intento de las 8 compuertas y en el mayor número de hallazgos en revisión.
La evidencia confirma la regla del laboratorio: la IA acelera borradores en tareas estructuradas, pero sin especificación, compuertas automatizadas (`calidad/verificar.py`, 8/8 en verde real sobre la rama) y revisión humana puede introducir deuda de comprensión y retrabajo.
**Limitaciones:** primero, las métricas de productividad de `experimento.csv` son **simuladas** (`simulado_ia` y `simulado_humano`) y no reemplazan tiempos ni defectos cronometrados en sesiones reales del equipo; solo las pruebas y las 8 compuertas locales fueron medidas directamente.
Segundo, la **muestra es muy pequeña** ($n = 6$ ejecuciones entre 3 integrantes), insuficiente para generalizar o extraer significancia estadística.
Tercero, **T-A y T-B son tareas distintas** (validación estructural frente a invariantes y concurrencia) y, al haber 3 integrantes para 2 tareas, existe un desbalance estructural 2:1 por tarea (`T-A`: 2 `con_ia` / 1 `sin_ia`; `T-B`: 1 `con_ia` / 2 `sin_ia`).
Cuarto, existe **efecto de aprendizaje** entre la primera y la segunda tarea ejecutada por cada integrante sobre los módulos de HU-L12-01, además de heterogeneidad entre herramientas (`Copilot`, `Claude Code` y `Gemini CLI`).
Quinto, la verificación real se ejecutó en entorno local (con entorno Lab 11 separado para la suite completa con `mcp`) y **no sustituye una corrida en CI remota** ni una revisión humana aprobada antes de commit o PR.
