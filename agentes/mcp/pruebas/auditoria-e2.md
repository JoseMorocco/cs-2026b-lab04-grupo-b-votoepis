# Auditoría final de E2

Conclusión **E2 APROBABLE CON LIMITACIONES DOCUMENTADAS**. El cliente MCP stdio verifica los contratos y las restricciones de E1. La suite completa conserva un fallo anterior a E2. Las fuentes electorales y la aprobación humana de producción siguen pendientes conforme al catálogo.

## Alcance y hallazgos

Se revisaron todos los módulos nuevos y modificados de agentes/mcp/, el catálogo de E1, las dependencias y las evidencias. El servidor conserva exactamente tres herramientas, dos recursos fijos, una plantilla de recurso ADR y el prompt v3.

| Control | Evidencia y resultado |
| --- | --- |
| Transporte real | El cliente crea procesos mediante StdioServerParameters y usa mcp.Client. La auditoría repitió las verificaciones por stdio con SDK 2.3.0. |
| Descubrimiento | Se registraron inputSchema, outputSchema y anotaciones de las tres herramientas. Se comprobaron extra=forbid, readOnlyHint, idempotentHint, destructiveHint y openWorldHint. |
| Confidencialidad de resultados | Las cuatro fases anteriores a PUBLICADA fueron rechazadas mediante cliente.call_tool y también mediante cliente.session.call_tool, invocación directa de tools/call. Las respuestas de error no incluyen totales. |
| Datos de demostración | El reporte identifica el entorno como sintético y controlado. Los votos, las actas y la huella externa simulada se construyen explícitamente en demostracion_e2.py. El servidor normal usa FuenteNoConfigurada. |
| Autorización | Se rechazan llamadas sin autorización, autorizadores que devuelven True y argumentos del cliente aprobado, ruta, token y autorizador. La autorización de prueba exige los argumentos exactos. |
| Creación exclusiva | Se comprobaron colisión secuencial y concurrente con el mismo UUID. En ambos casos queda un solo registro. La colisión no modifica el contenido previo. |
| Rutas y enlaces | El modelo no puede seleccionar directorios ni nombres. Un generador de identificadores con ruta se rechaza. La junction creada en un directorio temporal propio fue rechazada para observaciones y para lectura de recursos, con su destino intacto. |
| Recursos ADR | Lista fija de ocho archivos existentes, número de tres dígitos, bloqueo de rutas y de números fuera de la lista. Las proyecciones excluyen el preámbulo con nombres de decisores. |
| Prompt | El mensaje recibido por MCP es idéntico al generado por prompt_v3 del Lab 09. |
| Privacidad | La identidad añadida al listado provoca DATOS_INCONSISTENTES. Se revisaron los textos sintéticos y se buscaron patrones de credenciales y rutas privadas en las evidencias. |

No se demostró un defecto bloqueante en la implementación del servidor. Se corrigió una ruta absoluta privada que había quedado en pytest-linea-base.txt; únicamente se sustituyó el prefijo por una etiqueta. Las nuevas salidas detalladas usan el mismo saneamiento, indicado en su cabecera. Se eliminaron espacios finales de presentación en cinco salidas de pytest. Los códigos de salida, errores y resultados se conservan. El [registro de normalización](evidencias-e2/normalizacion-evidencias.json) guarda las huellas antes y después de eliminar esos espacios.

Se reforzó el cliente de verificación para conservar el catálogo descubierto, 24 resultados de tools/call, las cuatro invocaciones directas denegadas y las huellas de las fuentes usadas. Las comprobaciones Python directas de adaptadores, autorización y concurrencia aparecen separadas de las llamadas MCP. La ejecución no se atribuye a MCP Inspector ni a un host externo.

## Investigación del fallo heredado

Prueba exacta:

```text
agentes/reto_democratico/test_democracia.py::test_comparacion_real_preserva_fuentes_y_mismo_cambio
```

Se ejecutó con `python -m pytest -vv --tb=long` tanto en la rama actual como en una copia de `git archive 7f479c3`. Ambas ejecuciones terminaron con 1 failed y código 1.

El traceback relevante sigue esta secuencia:

```text
test_democracia.py:95 → comparar(REPO)
comparar.py:113 → medir(origen, "individual")
comparar.py:74 → preparar(origen)
comparar.py:49 → sandbox.editar_archivo(...)
herramientas.py:70 → self.aprobar_edicion(...)
politica.py:88 → input_fn("¿Apruebas esta edición? [s/n]: ")
_pytest/capture.py:229 → DontReadFromInput.read()
OSError: pytest: reading from stdin while output is captured! Consider using '-s'.
```

El test crea el sandbox con el autorizador interactivo predeterminado de E6. La captura de pytest reemplaza stdin por DontReadFromInput y lanza ese OSError al solicitar aprobación. Se produce antes de escribir la corrección y no depende de los módulos MCP. El mismo resultado en el commit base confirma su preexistencia. Los archivos del Lab 10 y sus pruebas permanecen intactos.

[Traceback actual](evidencias-e2/auditoria-test-actual.txt) · [Traceback en 7f479c3](evidencias-e2/auditoria-test-base.txt)

La omisión de symlinks es otro caso distinto. Un intento real en Windows devolvió winerror 1314. Se pudo crear una junction en la auditoría y verificar su rechazo. La imposibilidad de crear el symlink limita la demostración de esa variante; no explica el fallo de pytest anterior.

## Resultados reproducidos

| Comando desde la raíz | Resultado |
| --- | --- |
| python -m agentes.mcp.cliente.verificar_e2 --salida agentes/mcp/pruebas/evidencias-e2/otra-auditoria | APROBADA por stdio; requiere una carpeta nueva |
| python -m pytest -vv --tb=long agentes/reto_democratico/test_democracia.py::test_comparacion_real_preserva_fuentes_y_mismo_cambio | 1 failed en rama actual y en 7f479c3 |
| python -m pytest -q -rs | 157 passed, 1 failed, 1 skipped |
| python -m pytest -q tests prompts | 106 passed |
| python scripts/validar_complejidad.py agentes/mcp/servidor_mcp | 26 funciones y métodos; complejidad máxima 8, límite 10 |

Los comandos usan .venv/Scripts/python.exe en Windows. La prueba base se ejecutó en una copia temporal aislada del archivo Git; la extracción comprobó las rutas y rechazó enlaces del archivo. Las rutas locales de los tracebacks se sustituyeron por etiquetas para versionarlas.

[Verificación stdio nueva](evidencias-e2/auditoria-stdio/verificacion.json) · [Suite completa](evidencias-e2/auditoria-pytest-completo.txt) · [Dominio y prompts](evidencias-e2/auditoria-pytest-dominio.txt) · [Complejidad](evidencias-e2/auditoria-complejidad.txt)

El reporte anterior de verificacion-stdio es consistente con la implementación y sus datos sintéticos. Se reconstruyeron los bytes JSON del registro creado y se comprobó su SHA-256 tanto en ese reporte como en el nuevo. La nueva ejecución aporta fuentes_sha256 y resultados por llamada para facilitar el cotejo; esto no añade una certificación independiente del reporte histórico.

## Limitaciones y recomendaciones

- La fuente de producción deberá acreditar firma, publicación y huella externa. E2 solo ofrece interfaces inyectables y demostración sintética.
- E4/E5 deben conectar el autorizador a una aprobación humana real y revisar la anonimización de los textos. La validación de formato no detecta todos los datos personales.
- El directorio de observaciones exige control exclusivo del operador frente a sustituciones concurrentes de sus componentes. La prevención de enlaces se comprobó con junctions; queda pendiente la prueba de symlink cuando el sistema permita crearlo.
- El título del ADR-007 y la diferencia entre el cierre temporal documentado y su implementación son inconsistencias heredadas, explícitas en la documentación del servidor.
- La futura mejora del test de Lab 10 debe inyectar una política controlada para sus datos unitarios. Esa reparación es independiente de E2 y requiere su propio alcance de revisión.
- Inspector, integración del agente y host externo quedan para los ejercicios correspondientes.

## Control de cambios y preparación del commit

git diff --check se complementó con una revisión de espacios finales y conflictos en todos los archivos nuevos sin seguimiento. Se comprobaron los enlaces locales y se contrastaron los esquemas del catálogo descubierto. Las rutas versionadas se limitaron a agentes/mcp/. No se debilitaron ni se eliminaron pruebas anteriores.

La [lista de archivos candidatos al commit](evidencias-e2/archivos-commit.txt) incluye implementación, documentación, dependencias y evidencias de E2. El catálogo E1 no cambia. Los .gitkeep existentes se conservan. No se realizó commit, push, merge ni Pull Request.
