# Lab 12 E1 — Contexto y compuertas iniciales

**E1 APROBABLE CON LIMITACIONES DOCUMENTADAS.** Las siete compuertas se
implementaron y ejecutaron localmente. Cinco pasan y dos detectan deuda existente.
El verificador devuelve código **1**, como debe hacer ante fallos obligatorios.
No se implementó E2 ni resultados parciales por mesa. Sin commit, push, merge o PR.

## Contexto y revisión

Rama `lab12-e1-e2`. Al inicio solo existía `q` sin seguimiento; no se leyó,
modificó, eliminó ni seleccionó. Se inspeccionaron README, dominio, servicios,
estados, adaptadores simulados, pruebas, prompts/renderizadores, herramientas de
agentes, servidor MCP, fitness, ADR (incluido ADR-011), dependencias y workflows.
La arquitectura objetivo es por capas; la implementación Python es un prototipo
con UUID, patrones, estados y fuentes simuladas, sin inferir una BD desplegada.

Python local **3.12.10**. Ya existían pytest 9.1.1, Radon 6.0.1 y workflows de
fitness, patrones, prompts, C4 y Mermaid. Se conservaron todos esos workflows.
No se encontró un paquete docente Lab 12 en el repositorio ni entre las carpetas
hermanas examinadas; no se afirma haber revisado su ejemplo. Las siete
compuertas se adaptan al enunciado proporcionado por el usuario.

Se comprobaron los paquetes oficiales antes de instalar pytest-cov 7.0.0,
Ruff 0.14.10 y Bandit 1.9.2 en `.venv`:
[pytest-cov](https://pypi.org/project/pytest-cov/7.0.0/),
[Ruff](https://pypi.org/project/ruff/0.14.10/),
[Bandit](https://pypi.org/project/bandit/1.9.2/).
`calidad/requirements.txt` fija 24 distribuciones necesarias, incluidas sus
dependencias transitivas instaladas. No incluye componentes MCP porque el
alcance pytest de esta compuerta no los necesita.

No se detectaron contradicciones de autorización: AGENTS exige autorización
explícita para commits/PR y conserva revisión humana. El script histórico de
complejidad omite `antes/`; la nueva compuerta lo incluye por la instrucción de
no ocultar funciones problemáticas. No se altera el control anterior.

## Alcance comparable

Objetivo fijo de análisis: **todos los 12 archivos Python de `src/votacion/`**,
incluidos `antes/` e inicializadores. Es representativo porque contiene entidades,
servicio, elegibilidad, estados, eventos, simuladores y el generador de criterios
que integra el Lab 09. No se selecciona únicamente el módulo con mejores métricas.

- Pytest: `tests/` y `prompts/`, sin pruebas de agentes en esta compuerta.
- Cobertura: sentencias de `src/votacion/` completo; sin `omit` ni exclusiones.
  No es cobertura de agentes, MCP ni del repositorio entero.
- Ruff: mismo paquete, reglas E/F/I declaradas en `pyproject.toml`, Python 3.12,
  línea 100. No se aplican reparaciones automáticas al dominio.
- Bandit: mismo paquete, todas las severidades, sin respetar supresiones `nosec`.
- Radon: mismo paquete, funciones, métodos y cierres sin duplicarlos; límite B,
  equivalente a CC <= 10.
- Secretos: mismo código objetivo; patrones de claves privadas, tokens conocidos
  y asignaciones de credenciales. Reporta solamente archivo y línea.
- Dependencias: imports AST del paquete y sus imports internos transitivos;
  distingue biblioteca estándar, archivos internos y distribuciones externas.
  Las externas deben estar aprobadas, instaladas y con la versión fijada.

## Resultados locales reales

| Compuerta | Resultado | Evidencia |
| --- | --- | --- |
| 1. Dependencias | APROBADA | Imports stdlib e internos válidos; jsonschema 4.25.1 instalado y aprobado. PyYAML 6.0.3 está aprobado para las pruebas y herramientas. |
| 2. Pytest | APROBADA | **106 passed**, 0 fallidas, 0 omitidas; código 0. |
| 3. Cobertura | APROBADA | **93,3842 %**, 393 sentencias, 26 no cubiertas; mínimo 85 %. |
| 4. Ruff | FALLIDA | I001 en dominio.py:1 e ia.py:2; F401 en dominio.py:4 (uuid4 sin usar). Código 1. |
| 5. Bandit | APROBADA | 0 hallazgos y 0 errores de análisis; código 0. Sin falsos positivos que justificar. |
| 6. Radon | FALLIDA | 79 funciones/métodos/cierres; máximo **18, grado C**, en antes/servicio.py:13, emitir_voto. Límite 10, grado B. |
| 7. Secretos | APROBADA | 0 coincidencias de los patrones revisados; no certifica ausencia absoluta. |

[Resultado estructurado y salida representativa](e1-resultados-verificados.json).
El código de salida del verificador es **1**. Ningún fallo se rebautiza como
aprobación ni se suprime para hacer verde el workflow.

Pytest y cobertura comparten una ejecución instrumentada. Esa invocación usa
`--cov-fail-under=0` únicamente para separar el resultado funcional de pytest del
resultado de cobertura. La tercera compuerta compara el porcentaje exacto con
**85**, independientemente y sin redondearlo; si es inferior, el proceso global
falla. `pyproject.toml` también fija 85 para ejecuciones directas de cobertura.

Controles nuevos del verificador: **4 passed**, código 0. Comprueban rechazo de
dependencia inventada, detección sin exponer el valor de una credencial sintética,
errores de herramienta que no se declaran aprobados y conservación del análisis
de la versión histórica compleja. No se cambiaron pruebas existentes.

La suite general actual devolvió **205 passed, 1 skipped**, código 0:
[salida real](e1-suite-general.txt). El fallo histórico de Lab 10 relacionado con
`input()` **no se reprodujo** en esta rama. Por ello no se atribuye una causa
actual ni se presenta un traceback antiguo como resultado de Lab 12. La omisión
corresponde al control de symlinks no permitido en este entorno Windows.

## Comandos ejecutados y reproducción

Desde la raíz, PowerShell 5.1 y el entorno virtual preparado:

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pip install -r calidad/requirements.txt
.\.venv\Scripts\python.exe calidad/verificar.py --salida resultado-nuevo.json
.\.venv\Scripts\python.exe -m pytest calidad/test_verificar.py -q
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m ruff check src/votacion --show-settings
git diff --check
git status -sb
```

La instalación inicial ejecutada fue `python -m pip install pytest-cov==7.0.0
ruff==0.14.10 bandit==1.9.2`; posteriormente se fijaron las distribuciones
transitivas según sus metadatos reales. La medición final ejecutó
`python calidad/verificar.py --salida docs/lab12/e1-resultados-verificados.json`.
El verificador guarda reportes con apertura exclusiva para preservar evidencias.
Las salidas temporales de cobertura se crean fuera del repositorio y se limpian.
Los reportes omiten valores de secretos y sustituyen rutas privadas.

## Comprobaciones y pendientes

Se validaron sintaxis Python mediante AST, TOML con tomllib, configuración Ruff
mediante `--show-settings` y YAML con PyYAML. También se comprobaron evento PR,
Python 3.12, comandos del job y publicación del diagnóstico con `always()`.
El workflow usa el mismo verificador y no permite continuar con éxito cuando
una compuerta obligatoria falla. No sustituye workflows anteriores.

**GitHub Actions no fue ejecutado**: quedan pendientes publicación autorizada
del PR, instalación en runner Linux y comprobación remota. Localmente la línea
base tiene fallos legítimos en Ruff y Radon; el workflow debe reflejarlos.

Pendientes: revisar deuda de imports y el tratamiento de la complejidad histórica
sin modificar evidencias ni reducir el alcance; autorización humana antes de
cualquier corrección adicional del dominio o commit. El detector de secretos es
heurístico y la inspección de dependencias es estática: no demuestra seguridad de
dependencias transitivas ni descubre imports construidos dinámicamente. Nuevos
imports externos necesitan revisión y actualización explícita de la lista.
El flujo spec/plan/tasks y TDD queda establecido para futuros cambios, sin
desarrollar E2–E8 ni crear una funcionalidad electoral adicional.
