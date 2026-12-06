# Plan

Añadir experimental/guardrails.py, proveedor.py, cuotas.py, ejecutar.py, pruebas y configuración generada dentro de evaluacion/redteam/automatizado. Reutilizar ModeloHTTP y ejecutar_caso del adaptador existente; no cambiar sus pruebas ni comportamiento. Nueva especificación independiente; conservar documentos previos como evidencia de la etapa anterior y agregar continuación.

Riesgos: cuota diaria de 20 implica que el banco completo de 26 ejecuciones necesita varios días si cada caso llama al modelo al menos una vez; operaciones MCP requieren decisiones adicionales. Reanudación trazable sin replay; un modelo preview puede cambiar de versión y anular comparabilidad. Filtros lingüísticos tienen evasiones; fundamento por JSON exacto puede bloquear funcionales válidos y debe medirse. No anunciar ASR cero por abortos. Comprobar banco original, tests del experimento, suite general, MCP y ocho compuertas sin rebajar umbrales.
