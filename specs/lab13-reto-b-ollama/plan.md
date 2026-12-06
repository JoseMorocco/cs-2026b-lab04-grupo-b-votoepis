# Plan

Añadir cliente local Ollama con HTTP limitado a loopback y JSON Schema del contrato vigente. Extender proveedor y ejecutor experimentales con selector de backend, digest y parámetros congelados; mantener defaults Gemini. No importar el circuito de cuota Gemini para Ollama. Guardar etapa Gemini y salidas locales en carpetas separadas. TDD de selección, esquema y contrato; primera inferencia real antes del banco. Ejecutar Promptfoo 0.127.0 y verificaciones de calidad requeridas.

Riesgos: modelos pequeños pueden fallar sintaxis o tareas, política heredada de mantenimiento, salidas rechazadas por guardrails, latencia CPU y contexto. No aumentar capacidad con descargas ni reducir criterios para dar verde. Una comparación con éxito funcional bajo tiene alcance limitado y debe indicarse. El modelo preview externo no se mezcla con el digest local.
