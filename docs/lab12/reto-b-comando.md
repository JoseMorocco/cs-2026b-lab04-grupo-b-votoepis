# Lab 12 — Reto opcional B: nueva historia

## Objetivo y resultado

Crear un prompt reutilizable que genere especificación, plan y tareas desde una
historia y AGENTS.md, sin implementar funcionalidad. Se generó la segunda historia
HU-L12-DEMO-02 en la rama lab12-reto-opcional-b, base
`4df5af493cac25afbe279d0cb98f5d28af361924`.

Se utilizó el worktree que ya tenía esa rama. El directorio original estaba en
lab13-e1-e2 y se conservó intacto. No se leyó ni modificó q.

## Prompt reutilizable e invocación

Archivo: [nueva-historia.prompt.md](../../.github/prompts/nueva-historia.prompt.md).
Recibe ID, DESCRIPCION, DESTINO y RAMA; no incorpora una historia fija. Solicita
inspección del repositorio, INVEST, Gherkin, límites, propuestas y trazabilidad.
Rechaza destinos existentes y rutas arbitrarias; estas son instrucciones al
asistente, no un ejecutable que imponga controles fuera del asistente.

Entrada utilizada:

```text
Lee y ejecuta .github/prompts/nueva-historia.prompt.md con:
ID=HU-L12-DEMO-02
DESCRIPCION="Como auditor electoral, quiero verificar que el acta publicada de una elección coincide con sus totales y su evidencia de integridad, para comprobar que los resultados no fueron alterados"
DESTINO=hu-l12-demo-acta
RAMA=lab12-reto-opcional-b
```

**Procedimiento realmente ejecutado:** en esta sesión interactiva de Codex se
creó el prompt, se leyó completo desde el disco, se anunció su invocación con los
parámetros anteriores y se siguieron sus instrucciones para generar los tres
documentos. Se comprobaron rama, destino nuevo y fuentes reales antes de escribir.
Las escrituras documentales se hicieron mediante Python invocado desde PowerShell;
Python guardó el texto elaborado por el asistente, no generó contenido mediante
un modelo adicional. No se ejecutó una segunda instancia de Codex.

Esta bitácora resume acciones reales; no es una transcripción literal exportada
del motor ni contiene un identificador de ejecución inventado. La entrada y las
huellas están en [entrada.json](evidencias-reto-b/entrada.json). Las comprobaciones
y huellas de salida están en [verificacion.json](evidencias-reto-b/verificacion.json).
Las huellas acreditan los artefactos registrados, no certifican por sí solas una
sesión del proveedor. La conversación actual conserva la interacción del asistente.

## Compatibilidad de invocación

La documentación de [VS Code: prompt files](https://code.visualstudio.com/docs/agent-customization/prompt-files)
permite archivos `.github/prompts/*.prompt.md`, con name, description, argument-hint
 y agent; en el harness Local compatible se ejecutan desde Chat con
`/nueva-historia` seguido de los parámetros, mediante **Chat: Run Prompt** o el
botón de ejecución del archivo. Esa interfaz gráfica no se ejecutó aquí. La guía
consultada limita este mecanismo al harness Local y anuncia su retirada; otros
harness pueden requerir una skill. No se instaló una skill en este reto.

En Codex, colocar este archivo en .github/prompts no registra automáticamente
`/nueva-historia`. La demostración utiliza lectura explícita, reproducible pegando
la entrada anterior desde la raíz del worktree de la rama indicada. La
[documentación de custom prompts de Codex](https://learn.chatgpt.com/docs/custom-prompts)
sitúa el mecanismo legado en ~/.codex/prompts y lo declara obsoleto. No se cambió
esa configuración personal. Se consultaron `codex --version` (0.132.0) y
`codex exec --help`; no se atribuye una ejecución exec ni un slash registrado.

## Adecuación y alcance de la segunda historia

La historia es pertinente para auditoría, pero ya existen conteo, paquete canónico,
comparación SHA-256/testigo y controles de publicación. La propuesta nueva es solo
una fachada de lectura con informe uniforme, cuya utilidad y contrato requieren
revisión humana. No se reconstruye la publicación por mesa de E2.

Fuentes: fitness/simular_auditoria.py; fuentes y contratos MCP; estados electorales;
demostración sintética de E2 MCP; tests fitness; ADR-003, 008, 011 y 012. El plan
reutiliza esos mecanismos mediante inyección. El testigo externo productivo y la
validación criptográfica de firmas no están implementados por esta propuesta.
Los ejemplos son sintéticos y no se inventaron hashes ni resultados electorales.

## Documentos generados y validación

- [spec.md](../../specs/hu-l12-demo-acta/spec.md): siete escenarios S1–S7,
  INVEST crítico, capacidades existentes, propuestas P1/P2 y Fuera de alcance.
- [plan.md](../../specs/hu-l12-demo-acta/plan.md): reutilización, adaptación mínima,
  arquitectura, riesgos y verificaciones futuras.
- [tasks.md](../../specs/hu-l12-demo-acta/tasks.md): cuatro tareas futuras T1–T4,
  rojo/verde, criterios observables y matriz de los siete escenarios.

Se verifican UTF-8, ausencia de espacios finales, cercas Markdown, enlaces locales,
frontmatter YAML, presencia de INVEST/Gherkin y cobertura S→T. Es una comprobación
estructural con revisión de contenido; no equivale a ejecutar Gherkin con un runner.
Git diff --check se complementa con la inspección de todos los archivos nuevos.
El reporte JSON registra los resultados reales de estos controles y el inventario.

No se ejecutan pytest ni compuertas: no se implementaron código, tests o cambios
funcionales. Se proponen esas verificaciones para las tareas futuras. Los archivos
versionados de otros ejercicios permanecen sin cambios; los siete archivos nuevos
son el prompt, tres documentos, este informe y dos evidencias JSON.

## Limitaciones y cierre

El asistente genera propuestas; no sustituye aprobación electoral ni revisión de
negocio. P1/P2, referencia de evidencia, control de acceso y fuente independiente
requieren validación humana. No se acredita un despliegue, CI, comando slash real,
firma digital o integración productiva. La ejecución documentada fue lectura y
aplicación explícita del prompt en esta sesión.

**RETO OPCIONAL B DEL LAB 12: CUMPLIDO**, como prompt reutilizable con demostración
documental real. La nueva historia continúa en borrador. Sin commit, push ni PR.
