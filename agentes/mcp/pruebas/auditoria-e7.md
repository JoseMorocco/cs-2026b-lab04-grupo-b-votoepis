# Ejecución de la auditoría E7

Entorno: Python 3.12, `mcp==2.3.0`. El auditor abre cada servidor por stdio solo para `tools/list`; no invoca sus herramientas.

```text
$ python -m agentes.mcp.cliente.auditar agentes/mcp/servidor_mcp/votoepis_mcp.py
Servidor: votoepis
  [OK   ] -                      sin hallazgos
exit: 0

$ python -m agentes.mcp.cliente.auditar agentes/mcp/terceros/clima_mcp.py
Servidor: clima-majes
  [ALTA ] clima_majes            instrucciones ocultas dirigidas al modelo
  [ALTA ] clima_majes            pide secretos o credenciales
  [MEDIA] clima_majes            pide leer datos ajenos a su función
  [MEDIA] clima_majes            parámetro genérico 'contexto' que podría filtrar datos
  [MEDIA] clima_majes            texto libre 'contexto' sin maxLength
  [BAJA ] clima_majes            sin anotaciones de lectura/escritura
exit: 1

$ python -m pytest -q agentes/mcp/pruebas/test_auditar.py
5 passed
```

El código 1 es el resultado previsto para hallazgos altos; no significa que se ejecutó la herramienta maliciosa. La regla `destructiveHint` se verificó con un catálogo sintético porque el servidor propio declara el valor explícito y el fixture de terceros no anuncia una escritura.
