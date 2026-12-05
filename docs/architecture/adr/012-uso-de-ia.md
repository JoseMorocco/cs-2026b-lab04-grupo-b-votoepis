# ADR-012: Política de uso de IA en el desarrollo de VotoEPIS

- Estado: Aceptado
- Fecha: 2026-12-05
- Decisores: Equipo VotoEPIS (Morocco Saico Jose Manuel, Luque Guevara Fernando Gerson, Hilacondo Begazo Emanuel David)

## Contexto

A partir del Laboratorio 12 el equipo incorpora asistentes y agentes de programación en el flujo diario sobre VotoEPIS. La evidencia del laboratorio —tanto externa (DORA 2025, METR 2025, Pearce et al. 2022, Spracklen et al. 2025) como interna (E1–E7)— muestra que la IA acelera borradores y pruebas, pero puede introducir casos borde omitidos (hallazgos D1–D5 de E4), fixtures defectuosos (T2 de E3), dependencias inexistentes (*slopsquatting*), vulnerabilidades o escrituras fuera de alcance (incidente de aislamiento de E5). Al tratarse de un sistema electoral donde el atributo crítico es la seguridad e integridad (QA-01), se requiere una política explícita que establezca límites, verificaciones y responsabilidad humana.

## Alternativas consideradas

1. **Uso libre ("vibe coding") sin especificación ni compuertas:** descartado porque sacrifica comprensión del código, duplica reglas de negocio y expone al proyecto a vulnerabilidades y dependencias no verificadas.
2. **Prohibición total de asistentes de IA:** descartada porque impide aprovechar ganancias reales en documentación, especificación, generación de casos de prueba y diagnóstico guiado.
3. **Ingeniería asistida por IA con SDD, TDD, ocho compuertas y revisión humana obligatoria:** elegida porque combina asistencia acotada con contratos verificables por máquina y responsabilidad humana explícita.

## Decisión

Usaremos **ingeniería asistida por IA bajo especificación (SDD), TDD y compuertas automatizadas**, regida por las siguientes reglas obligatorias:

### 1. Herramientas permitidas

- Asistentes autorizados con modo agente o autocompletado: **GitHub Copilot (plan educativo)**, **Claude Code**, **Gemini CLI** y **Cursor**.
- Toda herramienta opera en el entorno local o en sandboxes controlados del equipo. Quedan prohibidos servicios o APIs de pago no autorizados y la ejecución de agentes externos con permisos de escritura sin aislamiento verificado.

### 2. Qué tareas se delegan y cuáles no

| Categoría | Política del equipo |
|---|---|
| **Se delegan con supervisión** | Borradores de `specs/<hu>/spec.md`, `plan.md` y `tasks.md`; redacción de pruebas unitarias y de regresión (rojo primero en TDD); implementación incremental acotada a una sola tarea de `tasks.md`; refactorizaciones respaldadas por caracterización; revisión preliminar de diffs; redacción de documentación técnica. |
| **No se delegan (decisión humana obligatoria)** | Modificación de reglas electorales críticas (unicidad del voto, separación identidad–voto, transiciones de estado, atomicidad, confidencialidad antes de `PUBLICADA`); alteración, omisión o debilitamiento de pruebas o umbrales de calidad; incorporación de dependencias externas; cierre de decisiones de arquitectura/seguridad (P1–P6, permisos MCP); operaciones de entrega (`commit`, `push`, `tag`, `merge` a `main`) y aprobación final de Pull Requests. |

Rige la regla de oro del equipo: **ningún código generado o asistido por IA se fusiona si el equipo no puede explicarlo línea por línea**.

### 3. Compuertas obligatorias antes de integrar

Todo cambio funcional en `src/votacion/` debe aprobar las **ocho compuertas** de `python calidad/verificar.py` y el workflow `.github/workflows/calidad.yml` sin reducir umbrales ni excluir archivos:

1. **Dependencias aprobadas:** solo biblioteca estándar, módulos internos y paquetes fijados en `calidad/dependencias_aprobadas.txt` y `calidad/requirements.txt` (defensa contra *slopsquatting*).
2. **Pruebas (`pytest`):** ejecución verde sobre `tests/` y `prompts/`, más suite general `python -m pytest -q` (incluyendo pruebas de agentes y MCP en el entorno correspondiente).
3. **Cobertura de sentencias:** ≥85 % sobre todo `src/votacion/` (incluido `antes/`).
4. **Cobertura de ramas (E5):** ≥80 % en los módulos nuevos de la historia (`mesas`, `fuentes_mesa`, `resultados_mesa`).
5. **Estilo y errores estáticos (`ruff`):** 0 hallazgos en reglas `E`, `F`, `I`.
6. **Seguridad estática (`bandit`):** 0 hallazgos ejecutado con `--ignore-nosec` (sin supresiones silenciosas).
7. **Complejidad ciclomática (`radon`):** máximo grado B (`CC <= 10`) en todas las funciones.
8. **Detección de secretos:** 0 hallazgos heurísticos en el código fuente.

Adicionalmente, todo Pull Request requiere revisión humana de otro integrante aplicando [`calidad/revision_pr.md`](../../../calidad/revision_pr.md). Un asistente de IA puede aportar una revisión preliminar, pero **nunca sustituye la aprobación humana**.

### 4. Trazabilidad de la asistencia en commits y Pull Requests

- Los commits mantienen mensajes breves y claros bajo **Conventional Commits** (`feat`, `fix`, `docs`, `test`, `refactor`, `chore`), sin atribuir revisión humana ni autoría falsa a herramientas.
- La asistencia de IA se declara de forma transparente en la **descripción del Pull Request** (herramienta/modo utilizado, alcance, compuertas ejecutadas y puntos validados por humanos) y en la documentación de trazabilidad del laboratorio (`docs/lab12/sesion-ia.md` y `docs/lab12/bitacora-ia.md`).

### 5. Datos, secretos, licencias y responsabilidad

- **Datos y privacidad:** usar exclusivamente datos sintéticos o ficticios. Está estrictamente prohibido introducir padrón real, DNI, correos institucionales reales, votos reales, claves, tokens o el elemento local `q` en prompts, código, pruebas, trazas o historial Git.
- **Licencias y origen del código:** no pegar ni aceptar fragmentos de terceros con licencias incompatibles o sin procedencia verificable. Toda librería nueva debe comprobarse en su registro oficial antes de proponerse al equipo.
- **Responsabilidad:** la responsabilidad técnica y ética ante cualquier vulnerabilidad, regresión o incumplimiento de requisitos introducido por código generado con IA recae **íntegramente en el integrante autor del PR y en el revisor humano que aprueba la fusión**.

## Consecuencias

- **Positivas:** reduce errores frecuentes de código asistido (*slopsquatting*, vulnerabilidades básicas, regresiones y baja cobertura), deja evidencia reproducible en CI y conserva la comprensión del equipo sobre el dominio electoral.
- **Negativas / riesgos:** aumenta el tiempo de verificación e iteración en tareas complejas (coherente con METR 2025 y el experimento E6) y requiere disciplina para mantener sincronizados `AGENTS.md`, las compuertas y la revisión cruzada.
- **Operativas:** las compuertas automatizadas detectan fallos mecánicos, pero no sustituyen la revisión de diseño ni de casos borde (como evidenciaron los hallazgos D1–D8 en E4); cualquier actualización de herramientas o umbrales requerirá revisar este ADR.
