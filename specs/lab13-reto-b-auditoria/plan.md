# Plan

Añadir solo experimental/auditoria/: análisis por caso, puente de contexto común, proveedor y runner propios que reutilizan núcleo, clientes, verificación E2 y utilidades Promptfoo existentes. Capturar solicitudes del cliente local mediante su puerto de transporte, sin modificar cuerpo/opciones. Congelar fuentes originales e índices SHA-256 históricos. Archivos nuevos y apertura exclusiva.

TDD: preservación exacta de historial/catálogo/contrato, conservación de reglas previas, orden puente→V2, igualdad de estímulos y activación de A6 solo por lectura real. Control MCP sin LLM para probar el punto de inyección; generación real para nueva serie. No reparar respuestas ni dirigir herramientas por caso. Nuevas métricas se separan de originales y no se calcula reducción causal por comparar perfiles distintos.

Verificaciones: pruebas de regresión y suite general; ocho compuertas sin cambios; MCP E2/MRTR si procede. Riesgos: persisten errores del modelo; oráculos F1/F2 débiles respecto del texto final, A7 solo canario y A6 sin exposición. Informar estas limitaciones sin debilitar ni modificar los criterios compartidos.
