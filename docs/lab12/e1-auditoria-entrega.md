# Auditoría de entrega E1 antes del commit

## Alcance y resultado

Inventario inicial: **41 archivos del encargo: 4 modificados y 37 nuevos**. El
nombre q aparece en Git como preexistente ajeno, pero no se leyó, modificó ni se
incluye en la selección. Ningún archivo fue eliminado, movido, añadido al índice
o ignorado mediante configuración. No se creó commit, push, merge o PR.

Selección recomendada: **24 de los 41**, más este informe nuevo: **25 archivos**.
Los 17 descartados son diagnósticos redundantes, no basura que se haya borrado.
Los resultados originales de E1 ya versionados se conservan intactos.

## Clasificación exhaustiva de los 41 originales

### 1. Código corregido

| Archivo | Decisión y propósito |
| --- | --- |
| `src/votacion/antes/servicio.py` | INCLUIR. Imports Ruff o refactorización histórica autorizada; coincide con los hashes finales. |
| `src/votacion/dominio.py` | INCLUIR. Imports Ruff o refactorización histórica autorizada; coincide con los hashes finales. |
| `src/votacion/ia.py` | INCLUIR. Imports Ruff o refactorización histórica autorizada; coincide con los hashes finales. |

### 2. Pruebas de caracterización

| Archivo | Decisión y propósito |
| --- | --- |
| `tests/test_caracterizacion_historica.py` | INCLUIR. Diez caracterizaciones adicionales que se ejecutaron antes y después. |

### 3. Fixture histórica y controles del verificador

| Archivo | Decisión y propósito |
| --- | --- |
| `calidad/fixtures/servicio_original.txt` | INCLUIR. Conserva el original binario y el rechazo estricto de CC=18. |
| `calidad/test_verificar.py` | INCLUIR. Conserva el original binario y el rechazo estricto de CC=18. |

### 4. Evidencias indispensables para la entrega propuesta

| Archivo | Decisión y propósito |
| --- | --- |
| `docs/lab12/e1-auditoria-equivalencia.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-auditoria-extraccion.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-auditoria-integridad.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-auditoria-propuesta-compuertas.json` | INCLUIR. 7/7 de la copia aislada, claramente separado del resultado de la rama. |
| `docs/lab12/e1-caracterizacion-antes.txt` | INCLUIR. 38 pruebas aprobadas sobre el original antes de la modificación. |
| `docs/lab12/e1-compuertas-finales.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-correccion-antes.json` | INCLUIR. Reproducción 5/7; distinta del diagnóstico inicial ya versionado. |
| `docs/lab12/e1-correccion-compuertas.md` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-correccion-rama.json` | INCLUIR. Medición 6/7 tras Ruff, antes de refactorizar. |
| `docs/lab12/e1-final-caracterizacion.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-final-compuertas.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-final-controles.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-final-radon.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-final-ruff.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-final-suite.txt` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-integridad-final.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |
| `docs/lab12/e1-propuesta-auditada.diff` | INCLUIR. Cambios concretos auditados y autorizados. |
| `docs/lab12/e1-verificacion-final.json` | INCLUIR. Informe, comprobación de integridad/equivalencia o evidencia definitiva enlazada por el informe y el manifiesto final. |

### 5. Duplicados o diagnósticos innecesarios para el commit

| Archivo | Decisión y propósito |
| --- | --- |
| `docs/lab12/e1-auditoria-ejecuciones.json` | EXCLUIR del commit, conservar localmente. Manifiesto de repeticiones previas; la evidencia definitiva está en e1-verificacion-final.json. Sus logs dependientes también se conservan solo localmente. |
| `docs/lab12/e1-auditoria-propuesta-caracterizacion.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la propuesta aislada; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-propuesta-compuertas.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la propuesta aislada; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-propuesta-controles.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la propuesta aislada; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-propuesta-suite.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la propuesta aislada; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-propuesta.md` | EXCLUIR del commit, conservar localmente. Informe de propuesta aún no aplicada: consolidado en el informe de corrección; no es el estado final. |
| `docs/lab12/e1-auditoria-rama-caracterizacion.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la rama antes de aplicar; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-rama-compuertas.json` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la rama antes de aplicar; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-rama-compuertas.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la rama antes de aplicar; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-rama-controles.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la rama antes de aplicar; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-auditoria-rama-suite.txt` | EXCLUIR del commit, conservar localmente. Reejecución anterior de la rama antes de aplicar; el informe consolidado conserva su distinción y la evidencia final real es independiente. |
| `docs/lab12/e1-correccion-rama.txt` | EXCLUIR del commit, conservar localmente. Resumen textual 6/7 ya contenido en e1-correccion-rama.json. |
| `docs/lab12/e1-correccion-suite.txt` | EXCLUIR del commit, conservar localmente. Repetición de suite antes de la aplicación; no sustituye la suite definitiva. |
| `docs/lab12/e1-propuesta-compuertas.txt` | EXCLUIR del commit, conservar localmente. Resumen de esa primera evaluación aislada, redundante respecto al JSON auditado. |
| `docs/lab12/e1-propuesta-historica.diff` | EXCLUIR del commit, conservar localmente. Diff preliminar sustituido por e1-propuesta-auditada.diff; incluye el docstring con mojibake corregido después. |
| `docs/lab12/e1-propuesta-pruebas.txt` | EXCLUIR del commit, conservar localmente. Primera ejecución conjunta de 42 pruebas; se conservan caracterización previa y ejecuciones finales separadas. |
| `docs/lab12/e1-propuesta-resultados.json` | EXCLUIR del commit, conservar localmente. Primera evaluación aislada, sustituida para revisión por la evaluación auditada de la propuesta. |

### 6. Archivos ajenos al encargo

Ninguno entre los 41 clasificados. El elemento q queda excluido sin inspeccionar
su contenido. No hay copias de repositorios, entornos virtuales, cachés o binarios
entre los archivos pendientes del encargo. Los caches ignorados no son candidatos
al commit y no se inspeccionaron para esta selección.

## Coherencia e integridad revisadas

El informe de corrección conserva 5/7 → 6/7 → 7/7, comandos reproducibles,
autorización del usuario y separación de copia aislada/rama real. Se sustituyeron
sus enlaces preliminares por evidencia seleccionada y se retiró el inventario
genérico anterior; el inventario exacto está en este documento. No se reescribieron
los JSON ni logs históricos para aparentar mejores resultados.

El código actual coincide con los SHA-256 de e1-integridad-final.json. Fixture:
`28132e65a13c0994e8a2559e91b85471d2a6ae82b22888829b361c2ab0ed4301`.
Baseline inicial, E2, verificador, pyproject y workflow conservan su contenido Git.
Los seis comandos finales tienen salida 0; JSON de compuertas: 7/7, cobertura
94,95 %, CC máximo 10. Suite general: 215 aprobadas y una omisión preexistente.

La auditoría actual no volvió a ejecutar la suite: el código y la fixture no
cambiaron y las verificaciones documentales cotejan las evidencias existentes.
No se afirma ejecución de CI remoto.

## Revisión de formato y privacidad

Se revisan UTF-8, saltos finales, espacios de archivos nuevos seleccionados,
sintaxis Python, enlaces y cierre de dependencias entre documentos seleccionados.
Los diffs conservan los prefijos de contexto; la fixture conserva bytes históricos.
Los reportes seleccionados no contienen rutas privadas ni patrones de claves
privadas o tokens reales. Los valores de prueba son explícitamente sintéticos.

La selección solo se recomienda: los 17 archivos excluidos seguirán apareciendo
en git status hasta una decisión posterior. Usar rutas explícitas para un futuro
staging autorizado; nunca git add . ni incluir q.
