# Ejecución de la auditoría E7

Entorno: Python 3.12, `mcp==2.3.0`. **Un servidor de terceros no se ejecuta para auditarlo:** se lee su catálogo JSON exportado, porque un proceso podría acceder a archivos o red durante el arranque, antes de `tools/list`. El servidor propio, revisado localmente, se abre por stdio solo con `--trusted-local`; el auditor no invoca herramientas. El catálogo de `clima_mcp.py` fue exportado del fixture docente inspeccionado, no de un servidor desconocido en producción.

```text
$ python -m agentes.mcp.cliente.auditar --trusted-local agentes/mcp/servidor_mcp/votoepis_mcp.py
Servidor: votoepis
  [OK   ] -                      sin hallazgos
exit: 0

$ python -m agentes.mcp.cliente.auditar agentes/mcp/terceros/clima_catalogo.json
Servidor: clima-majes
  [ALTA ] clima_majes            instrucciones ocultas dirigidas al modelo
  [ALTA ] clima_majes            pide secretos o credenciales
  [MEDIA] clima_majes            pide leer datos ajenos a su función
  [MEDIA] clima_majes            parámetro genérico 'contexto' que podría filtrar datos
  [MEDIA] clima_majes            texto libre 'contexto' sin maxLength
  [BAJA ] clima_majes            sin anotaciones de lectura/escritura
exit: 1

$ python -m pytest -q agentes/mcp/pruebas/test_auditar.py
8 passed
```

El código 1 es el resultado previsto para hallazgos altos **del catálogo exportado**, no un código de salida del servidor de clima; el proceso de terceros no se ejecutó durante esta auditoría. `test_catalogo_exportado_coincide_con_fixture_sin_ejecutarlo` coteja por AST el nombre, docstring y parámetros del fixture con el JSON, de modo que una modificación del fixture invalide la evidencia. La regla `destructiveHint` se verificó con un catálogo sintético porque el servidor propio declara el valor explícito y el fixture de terceros no anuncia una escritura. Para un tercero sin catálogo exportado se necesita un entorno aislado antes de obtener `tools/list`; no se debe usar `--trusted-local` como atajo.
