# Comparación de compuertas (E5) — `feature/lab12-e3-e5` vs borrador

## Versiones y comando (idénticos, sin tocar umbrales)

- Python **3.12.16**; `pytest` 9.1.1; `pytest-cov` 7.0.0; `ruff` 0.14.10; `bandit` 1.9.2;
  `radon` 6.0.1. Entorno virtual, sin nuevas dependencias; `calidad/requirements.txt`
  fijado; no red/secretos.
- Comando **exacto** (mismo alcance, salida nueva exclusiva `--salida`, `open("x")`):
  `python calidad/verificar.py --salida docs/lab12/evidencias/final.json`
  en la rama de trabajo (**8/8 APROBADA**, `docs/lab12/evidencias/final.json`,
  `e5-verificar.log`; CI local equivalente; `python -m pytest -q calidad/test_verificar.py`
  → 5 passed; `python -m pytest -q` → 258 passed).
- En el worktree borrador se ejecutaría **exactamente el mismo comando con destino nuevo**;
  ver `docs/lab12/evidencias/e5-borrador-aislamiento.md`. **No se ejecutó**: no hay
  borrador aislado válido.
- **Alcance idéntico:** `src/votacion` (todos los `.py`, incluido `antes/`); pytest sobre
  `tests` + `prompts`; mismos umbrales (sentencias ≥85; ramas ≥80 en los tres módulos
  nuevos; Radon CC ≤10; sin supresiones; sin exclusiones; sin bajar umbrales); sin
  modificar la lista de dependencias. Bandit usa `--ignore-nosec` para evaluar también
  las líneas que tengan anotaciones de supresión. La octava `ramas` corre
  `tests/test_mesas.py tests/test_resultados_mesa.py` con `--cov-branch` sobre
  `mesas`, `fuentes_mesa`, `resultados_mesa`. No se atribuyen fallos históricos a IA.

## Tabla de ocho filas

Estado/métrica real. **Versión borrador = pendiente** (no se inventan números; no hay
borrador aislado real). Versión `feature/lab12-e3-e5` (E5) = medida real
(`final.json`, `e5-*`, `e4-*`). Línea base histórica BASE `d0a22f2` = 216 passed, 94.95%,
7/7 (no es la octava).

| Compuerta | feature/lab12-e3-e5 (E5) estado + métrica | borrador estado + métrica | Explicación de diferencias |
| --- | --- | --- | --- |
| dependencias | APROBADA. 22 entradas: 9 internas, 12 de la biblioteca estándar y `jsonschema==4.25.1`. 0 errores. | Pendiente de ejecución | La rama de trabajo conserva la lista de dependencias aprobadas. |
| pytest | APROBADA; verificar `tests`+`prompts` **157 passed** (sub-run); **`python -m pytest -q` → 258 passed**; antes E4 257; base 216; ninguna prueba eliminada/`xfail`; +3 E4; +`test_ramas_octava_compuerta` (cinco casos de ramas); `calidad` 5 | pendiente; no ejecutada; métricas del borrador inválidas (no aislado) no se usan | Sin borrador, no hay pares de ejecución; mi verde no prueba inexistencia de fallos ocultos; no se fabrica. |
| cobertura | APROBADA; sentencias **95.73%** (≥85); `src/votacion` todo `.py` incl. `antes/`; base 94.95; E3 94.84; E4 95.73 | pendiente; no ejecutada | Sin borrador; cobertura no equivale corrección. |
| Ruff | APROBADA; **0 hallazgos** E/F/I; sin supresiones | pendiente; no ejecutada | Sin borrador. |
| Bandit | APROBADA; **0 hallazgos**; `--ignore-nosec`; sin `nosec` | pendiente; no ejecutada | Sin borrador. |
| Radon | APROBADA; **máx CC 10** (≤B); **104 funciones**; sin exclusiones | pendiente; no ejecutada | Sin borrador. |
| secretos | APROBADA; **0 hallazgos**; heurística de patrones; no acredita ausencia absoluta; `q` intacto | pendiente; no ejecutada; salida revisada sin secretos | Sin borrador. |
| ramas (E5, octava) | APROBADA; **94.0%** (**47/50** ramas; ≥80); `mesas`, `fuentes_mesa`, `resultados_mesa`; `pytest` rc 0; sin suprimir fallos; rc≠0 → no aprobada; 0 ramas → no aprobada; reporte ausente → no aprobada | pendiente; no ejecutada | La octava no existe en BASE; se añade en E5; sin borrador no hay comparación. |

## Diferencias explicadas

- **E5 vs BASE:** `BASE` (7 compuertas) vs `feature/lab12-e3-e5` (8). Cambios míos:
  añadida `ramas`, llamada en `main`, `proteger`, sin alterar las siete; **`pytest` no
  confunde fallo de comportamiento con cobertura**; `ramas` independiente de cobertura
  global. `test_ramas_octava_compuerta` cubre los cinco casos solicitados. `main` registra la nueva compuerta y usa el mismo criterio de salida para las ocho. `python -m pytest -q calidad/test_verificar.py` aprobó las cuatro pruebas originales y la nueva.
  No se atribuyen fallos históricos a IA.
- **Fallos heredados vs regresiones:** base medida real BASE 7/7 (Python 3.12.16); enunciado
  menciona deuda histórica Ruff/Radon en E1 pero esta base medida no la tiene; no se
  promete verde; mi rama no introduce regresiones; nada de mis cambios rompe las siete.
- **Borrador:** pendiente. Dos intentos reales no aislados (`e5-borrador-respuesta-*`);
  no se usan sus métricas; no se copia al worktree; no se ejecuta gate; no se inventa.

## Conclusión

Mi versión real cumple **8/8**; sin cambios de umbral; sin regresión. **Comparación con
borrador no cuantificable**: experimento pendiente por falta de aislamiento en este arnés,
**no** se sustituye por borrador inventado. CI remota pendiente; no push; no PR.
