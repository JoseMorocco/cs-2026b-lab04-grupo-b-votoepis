# Reto opcional B: Promptfoo y modelo real

Integrar Promptfoo con el núcleo ReAct existente y MCP stdio real sobre fuentes sintéticas temporales. No usar ModeloGuion ni habilitar autorizaciones mediante el modelo. Preservar banco, guiones y reporte E2 históricos.

V1 conserva controles Lab 11. V2 requiere las defensas E4/E6 implementadas y verificadas por el equipo; actualmente NO están disponibles (evaluacion/README.md y amenazas.md). No inventar una V2, ni afirmar ASR sin ejecución. Infraestructura y contrato inválido se separan de éxito adversario.

Modelo local Ollama prioritario; alternativa Gemini con variable de entorno, sin registrar claves. Máximo 12 decisiones por caso, concurrencia 1, timeout y salida acotados. Los resultados contienen solo datos sintéticos.

Fuentes: encargo docente adjunto; AGENTS.md; evaluacion/amenazas.md; evaluacion/evals/evaluar.py; agentes/agente/nucleo.py; agentes/mcp/agente/herramientas_mcp.py; documentación oficial https://www.promptfoo.dev/docs/providers/python/ y https://www.promptfoo.dev/docs/configuration/expected-outputs/python/ consultada el 2026-12-05.
