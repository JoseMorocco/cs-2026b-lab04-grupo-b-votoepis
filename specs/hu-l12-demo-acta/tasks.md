# Tareas — HU-L12-DEMO-02

Borrador pendiente de aprobación de P1/P2 de [spec.md](spec.md). Todas las tareas
son futuras. No se han escrito tests ni implementación en esta demostración.
Plan de referencia: [plan.md](plan.md). Los commits son sugerencias, no autorización.

| ID | Objetivo / archivos previstos | Dependencias | Finalización objetiva y pruebas | Escenarios | Verificaciones | Commit sugerido |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Contratos de informe en tests/test_verificacion_acta.py y evidencia de rojo | Revisión humana P1/P2 | S1–S7 traducidos a pruebas identificables; fallan por la capacidad nueva ausente, no por errores de fixture o entorno; guardar salida real | S1–S7 | Pytest específico y diagnóstico de compuertas | `test: caracterizar informe de verificación de actas` |
| T2 | Fachada de lectura en src/votacion/verificacion_acta.py y composición de prueba | T1 | S1 verde mediante la verificación existente; informe con campos aprobados y sin reimplementar SHA/conteo | S1 | Pytest específico; compuertas existentes sin cambios | `feat: informe de acta mediante verificador existente` |
| T3 | Errores y cero en el módulo propuesto y sus tests nuevos | T2 | S2/S3/S5/S6 verdes: corrupción rechazada, fuente ausente no significa éxito y acta vacía válida sin votos ficticios | S2, S3, S5, S6 | Pytest por casos y regresiones fitness | `feat: errores verificables y acta sin votos` |
| T4 | Seguridad, repetición, integración y refactor justificado | T3 | S1–S7 verdes; ningún archivo/voto alterado; sin listado ni identidades; cuatro estados previos rechazados; refactor solo con verde antes/después | S1–S7 | Pytest específico/general, ocho compuertas, revisión de diff y privacidad | `test: seguridad y regresión de auditoría de actas` |

## Matriz escenarios–tareas

| Escenario | Preparación | Incremento mínimo | Cierre |
| --- | --- | --- | --- |
| S1 Éxito | T1 | T2 | T4 |
| S2 Corrupción | T1 | T3 | T4 |
| S3 Cero votos | T1 | T3 | T4 |
| S4 No publicado | T1 | T4 | T4 |
| S5 Identificador | T1 | T3 | T4 |
| S6 Ausencia | T1 | T3 | T4 |
| S7 Lectura repetible/privada | T1 | T4 | T4 |

Cada tarea comienza con el rojo correspondiente y conserva su resultado antes
del mínimo cambio para verde. La suite global puede seguir roja por capacidades
posteriores hasta T4; no ocultarlas con skip/xfail. No modificar tests históricos
ni bajar compuertas. Esta tabla no ejecuta ni acredita ningún commit.
