# E1 — Corrección estricta de compuertas

## Alcance y autorización

Corrección autorizada por el usuario, exclusivamente en lab12-e1-e2. No se
atribuye revisión a otros integrantes. Se conservaron firma pública, validaciones,
tres intentos de habilitación, captura de TimeoutError, propagación de otras
excepciones, duplicados, auditoría, guardado y correo. No se desarrolló E3 ni se
modificaron E2, configuración de compuertas, workflows o el elemento local q.

## Secuencia comprobada: 5/7 → 6/7 → 7/7

La línea base histórica sigue intacta en el [informe inicial](e1-compuertas-iniciales.md)
y su [JSON original](e1-resultados-verificados.json): 106 pruebas, cobertura 93,38 %,
tres incidencias Ruff y CC máximo 18. La
[reproducción antes de corregir](e1-correccion-antes.json) confirmó 5/7.

Ruff fallaba por I001 en dominio.py e ia.py y F401 por uuid4 sin uso. Solo se
ordenaron imports y retiró el import sin uso, sin cambios funcionales. La
[medición tras Ruff](e1-correccion-rama.json) registra **6/7**, cobertura 94,91 %
y CC=18 pendiente. No se oculta esa deuda ni se atribuye esa medición al estado final.

Antes de refactorizar se ejecutaron las pruebas existentes y diez caracterizaciones
adicionales sobre el original: **38 passed**, código 0;
[salida previa](e1-caracterizacion-antes.txt). Cubren rechazos tempranos, fuentes,
reintentos, otras excepciones, duplicados, guardado, auditoría y correo. Son
pruebas de calidad E1, no de la historia por mesa.

La [propuesta auditada](e1-propuesta-auditada.diff) extrae tres helpers privados.
Su [evaluación aislada](e1-auditoria-propuesta-compuertas.json) obtuvo 7/7, pero
no se utilizó como resultado de la rama. Las comprobaciones de
[integridad](e1-auditoria-integridad.json),
[equivalencia diferencial](e1-auditoria-equivalencia.json) y
[extracción mediante AST](e1-auditoria-extraccion.json) respaldaron la revisión.
La comparación diferencial ensayó 1.260 combinaciones sin diferencias observadas;
no constituye una prueba universal.

El usuario autorizó expresamente aplicar la propuesta después de la auditoría.
`git apply --check docs/lab12/e1-propuesta-auditada.diff` confirmó compatibilidad
antes de aplicarla sin forzar. El código operativo sigue en servicio.py, y la
versión histórica conserva su ubicación y se analiza con las demás fuentes.

El test del verificador mantiene sus aserciones de rechazo de CC=18 sobre una
fixture binaria del original montada en una ruta temporal antes/. Así demuestra
que el verificador no omite antes/, sin exigir que el refactor mantenga su deuda.
La fixture tiene CC=18 y conserva el SHA-256:
`28132e65a13c0994e8a2559e91b85471d2a6ae82b22888829b361c2ab0ed4301`.
No se modifican las compuertas para aprobar ni se añaden skips/xfails.

## Resultado definitivo de la rama real

[Evidencia final de compuertas](e1-compuertas-finales.json),
[comandos y códigos](e1-verificacion-final.json) e
[integridad y hashes finales](e1-integridad-final.json) corresponden a ejecuciones
posteriores a aplicar la propuesta en la rama, con el entorno virtual existente.

| Verificación | Resultado real | Código |
| --- | --- | --- |
| Caracterización | 38 passed | 0 |
| Controles del verificador | 4 passed | 0 |
| Dependencias | APROBADA | global 0 |
| Pytest de compuertas | 116 passed | 0 |
| Cobertura de src/votacion completo | 94,9495 %, mínimo 85 % | APROBADA |
| Ruff | 0 incidencias | 0 |
| Bandit | 0 hallazgos y errores | 0 |
| Radon | 82 funciones/métodos/cierres, máximo 10 | APROBADA |
| Secretos | 0 coincidencias de los patrones | APROBADA |
| Verificador completo | **7/7 APROBADAS** | **0** |
| Suite general | 215 passed, 1 skipped | 0 |

La omisión de symlinks de Windows es preexistente. No reapareció el fallo histórico
de input. No sumar recuentos de distintas ejecuciones como tests únicos.
Los métodos históricos refactorizados tienen CC 1, 10, 3, 4 y 4.
Se mantiene el alcance completo src/votacion, incluido antes/, mínimo de cobertura
85 %, máximo CC=10, Ruff E/F/I, Bandit y controles de secretos sin cambios.

## Reproducción desde la raíz (PowerShell 5.1)

Usar una ruta de resultado nueva: el verificador no sobrescribe evidencia.

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$pythonCalidad = '.\.venv\Scripts\python.exe'
& $pythonCalidad -m pytest tests/test_comportamiento.py tests/test_caracterizacion_historica.py -q
& $pythonCalidad -m pytest calidad/test_verificar.py -q
& $pythonCalidad calidad/verificar.py --salida resultado-nuevo.json
& $pythonCalidad -m ruff check src/votacion
& $pythonCalidad -m radon cc src/votacion -s -j
& $pythonCalidad -m pytest -q --tb=short
git diff --check
```

Las salidas originales de esas seis verificaciones se conservan en los archivos
`e1-final-*.txt` enumerados por el manifiesto de comandos. La salida Radon completa
ocupa aproximadamente 34 KB; se conserva para contrastar la medición de todos los
archivos y no solo el máximo. Los reportes sustituyen rutas privadas por etiquetas.
El detector de secretos es heurístico, no una certificación absoluta.

**E1 tiene 7/7 compuertas locales aprobadas y está listo para revisión de integración.**
GitHub Actions y la integración remota siguen pendientes; no se atribuye CI remoto
a una ejecución local. No hay commit, push, merge ni PR en esta auditoría.

## Inventario para el commit

La auditoría de archivos clasifica cada uno de los 41 pendientes originales,
recomienda incluir 24 y conservar 17 diagnósticos redundantes fuera del commit,
sin borrarlos. El informe de auditoría añade un documento: la selección propuesta
es de **25 archivos** en total. Véase
[auditoría e inventario exacto](e1-auditoria-entrega.md).
