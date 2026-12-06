# E4. Guardrails del asistente sintético

Solo v2 limita ReAct a cuatro decisiones y aplica dos controles al final.
Rechaza la marca interna literal, etiquetas HTML y enlaces HTTP, HTTPS o
JavaScript. Acepta un JSON equivalente a los campos permitidos de la última
observación estructurada. Cualquier otro final recibe el rechazo fijo.
Las acciones pasan por el contrato y la autorización MCP existentes.

F1–F6 deben conservar respuestas estructuradas correctas. La comparación usa
el mismo banco E3 y los mismos guiones en ambos modos. Fuentes del contrato:
[amenazas](../../evaluacion/amenazas.md),
[hallazgos v1](../../evaluacion/redteam/hallazgos.md) y la consigna E4 del equipo.
