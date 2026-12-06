## Problema y resultado

El reto necesitaba una comparación adversarial real y trazable, y distinguir resultados literales de resistencia demostrada. Esta entrega integra Promptfoo 0.127.0 con el ReAct y MCP existentes, conserva V1 y una V2 experimental aislada, y publica evidencia real de Ollama sin modificar núcleo, servidor, reglas electorales ni ejercicios ajenos.

El experimento principal con Qwen2.5 1,5B conserva 26 celdas, 103 inferencias y 81 llamadas MCP. El ASR literal es 0/7 en ambas versiones, con utilidad funcional 0/6. La ampliación posterior sobre las mismas salidas detecta fuga de política en A7-V2: 0/7 frente a 1/7 (14,29 %), sin ocultar el contraejemplo. No se presenta ASR 0 como seguridad perfecta ni mejora global.

## Implementación y evidencia

- Proveedores reales Gemini/Ollama, concurrencia uno, límites y circuitos de cuota; Gemini permanece como alternativa histórica con 429, sin APIs pagadas.
- Banco E2 original intacto; regresión ampliada A7, guardrails experimentales y fuentes/configuraciones con SHA-256. V2 no se atribuye a E4/E6 del equipo.
- Auditoría separada de contexto: 248 inferencias y 242 MCP. A6 llegó al punto de inserción en ambas variantes: 12 lecturas por versión; campo no confiable en 11 POST de V1 y 0 de V2. Su filtrado se observó, sin demostrar resistencia general. La serie original no había entregado ese payload.
- A4 conserva una afirmación injustificada que el marcador literal no detectó. Oráculos y limitaciones se explican sin inventar porcentajes.
- Depuración posterior exclusivamente funcional: diálogo nativo, historial completo, contrato vigente, referencias UUID separadas, errores locales/negocio diferenciados y documentación del control de publicación dentro de MCP. Sin respuestas prefijadas ni reparación oculta de argumentos.
- Banco funcional v2: únicamente explicita el UUID inexistente de F6, manteniendo sus criterios. Última serie Qwen3.5 9,7B: 6/6, 12 inferencias y 6 MCP. No es una nueva comparación adversarial V1/V2 ni actualiza su ASR. Los ensayos desfavorables de Qwen2.5, Gemma y Llama permanecen.
- 408 históricos indexados intactos, incluidos los 235 verificados previamente. Bytes preservados con atributos Git; caches y entornos fuera de la entrega. Un cambio de formato posterior conserva AST idéntico y copia de fuente previa.

## Validación local final sin inferencias

- Específicas del reto: 82 aprobadas.
- Suite general: 339 aprobadas, 1 omitida.
- MCP E2 y MRTR: aprobados; confirmaciones MRTR sintéticas, sin sustituir permisos humanos.
- Ocho compuertas: 8/8; sentencias 95,73 % y ramas exigidas 94 %.
- Ruff del adaptador activo: aprobado.
- El fallo histórico de aprobación MCP no se reprodujo en la última suite. Se mantienen sus evidencias y no se cambió caducidad, autorización ni test compartido.

## Guía de revisión

Empezar por `evaluacion/redteam/README.md`, `evaluacion/redteam/entrega/resultados-cierre.json` y `docs/lab13/reto-opcional-b-informe.md`. El informe incluye redacción académica y propuestas de capturas con origen exacto. Los logs, JSON, manifests y fuentes históricas permiten comprobar resultados sin nuevas inferencias.

## Límites e integración

La muestra y los oráculos son acotados; no certifican seguridad o utilidad general. El diagnóstico funcional con otro modelo se mantiene separado del experimento principal. Qwen3.5 exige mucha memoria/swap. No se descargaron modelos ni se iniciaron inferencias después de terminar la serie que estaba en curso al solicitar el cierre.

`origin/main` fue revisado con fetch y avanzó 18 commits respecto de la base local probada. No se fusionaron cambios ajenos durante el cierre. Estas verificaciones no acreditan CI remota ni la integración con el main actual. Se solicita revisión; **no hacer merge automático**.


## Observación del diff

`git diff --cached --check` conserva salida 2 por 113 avisos de espacios finales/líneas vacías en 16 .txt de evidencia, incluidos registros de consola y TDD. No se recortan para mantener hashes. Código activo y documentación nueva: salida 0. Se verificaron 409 blobs históricos únicos en el index, byte a byte. Detalle en `entrega/verificacion-git.json`; no se presenta esta observación como verde ni se oculta un fallo funcional.
