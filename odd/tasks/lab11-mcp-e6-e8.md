# Lab 11 MCP E6–E8
Objective: complete the VotoEPIS Lab 11 E6, E7, and E8 deliverables on a new branch, publish each stage separately, then open a collaborator-review PR.
Branch: `lab11-e6-e7-e8` from `origin/feature/lab11-e3-e5` (`ad416d6`); test runner: `python -m pytest`; delivery strategy: staged work-unit commits and pushes, one requested final PR (review-size decision pending actual diff).

## Specs

### S1 — Source and prerequisite review
User request: review the Lab 11 guide, resources, and teammates’ E1–E5 work before completing E6–E8.
Acceptance: use the local guide, resources, and current E1–E5 branch as the implementation baseline. The Google Doc requires account authentication; do not claim to have read it.

### S2 — E6 protocol and context cost
Guide: “Con la traza de E4, generen el diagrama de secuencia (python cliente/traza_mcp.py) y las métricas: mensajes, bytes, latencia por método y tokens del catálogo.” “Optimicen el catálogo (descripciones más precisas y breves, menos herramientas o herramientas fusionadas) sin perder claridad y midan cuánto se redujo el costo de contexto. ¿Siguió el agente eligiendo bien las herramientas?”
Acceptance: retain a reproducible E4 trace analysis, generate the sequence diagram, measure baseline/optimized catalog cost, and check tool choice with evidence. Commit and push E6 separately.

### S3 — E7 audit, security, log
Guide: “Ejecuten el auditor sobre su servidor y sobre terceros/clima_mcp.py. Agreguen dos reglas nuevas al auditor (por ejemplo, herramientas de escritura sin destructiveHint o parámetros de texto libre sin límite de longitud) y pruébenlas.” “Completen en seguridad.md una lista de verificación: mínimo privilegio, validación de entradas, rutas seguras en recursos, ausencia de secretos y aprobación de la escritura.” “Completen bitacora-ia.md con 5 o más interacciones con su asistente, incluyendo una sugerencia de código que tuvieron que corregir.”
Acceptance: audit the trusted local server via stdio and the untrusted teaching server through a checked-in catalog export verified against its source without executing it; two new rules and tests; verified checklist and at least five truthful interactions. Commit and push E7 separately.

### S4 — E8 ADR, README, tag, PR
Guide: “Redacten ADR-011: exposición del sistema mediante MCP: qué se expone y qué no, transporte, versión del protocolo, controles de seguridad y alternativas descartadas (API REST directa, function calling dentro del agente).” “Agreguen al README.md la sección \"Servidor MCP (Lab 11)\" con el catálogo, cómo conectarlo a un host y el diagrama de secuencia.” “Creen la etiqueta v1.1-mcp y entreguen el enlace del repositorio en el Aula Virtual hasta el sábado 28/11/2026 a las 23:59.”
User request: “luego terminas e6 pusheas el commit, luego terminas e7, e8 asi sucesivamente y ucnado termines creas el pull request y ya”.
Acceptance: ADR/README verified, E8 committed and pushed, release tag created/pushed if no collision, PR created for collaborator review; do not claim Aula Virtual submission. The guide deadline is in the past on 2026-12-03.

## Tasks
- T1 — S1 prerequisite map; route: delegated read-only explorer; status: complete; evidence: origin/main E1–E2, origin/feature/lab11-e3-e5 E3–E5; commit: N/A.
- T2 — S2 E6 analysis, optimization, tests, commit/push; route: inline; status: complete; commit: `1b8deb9`; pushed initially; rewritten for privacy and pending force-push to `origin/lab11-e6-e7-e8`.
- T3 — S3 E7 auditor, security, bitácora, tests, commit/push; route: inline; status: complete locally, push pending; commits: `8fd507b`, `aa593aa`, `2e2ec03`, `729cea3`. Risk: item 2 security controls.
- T4 — S4 E8 ADR, README, tag, PR; route: inline; status: pending; commit: pending. Risk: item 5 release delivery.

## Log

### L1 — Original request
The original request is retained in the conversation, not this public repository, because it contains a private document link and local paths. Scope: complete E6, E7, E8 in order on a new branch, push each stage, and open a PR.

### L2 — Baseline and access
Cloned `https://github.com/JoseMorocco/cs-2026b-lab04-grupo-b-votoepis.git` without credentials into a separate clean checkout. Created branch `lab11-e6-e7-e8` from `origin/feature/lab11-e3-e5`, which descends from main and contains E3–E5. The linked document could not be read without account authentication. The local guide and resource ZIP are available. No Aula Virtual session has been authorized.

### L3 — E6 implementation and checks
Added `cliente/traza_mcp.py`, a generated Mermaid sequence and JSON metrics, and `protocolo.md`; shortened only the three tool descriptions. The E4 trace yielded 18 messages, 12 098 bytes of reconstructed compact JSON, and an estimated catalog reduction of 1295 to 1282 tokens (1.00%). The method is explicitly a character-based estimate, not a model tokenizer. RED: the new E6 test could not import the absent analyzer. GREEN: 2 E6 tests and 25 focused MCP tests passed. The full suite had 183 passed and one unrelated democratic-comparison failure caused by its stdin approval prompt; the same test failed on the untouched base commit. `radon` was installed in an external venv to avoid four dependency-only failures. Complexity now stays within 10 for new `traza_mcp.py`; two pre-existing `verificar_e2.py` functions still exceed 10. Risk: none; the code changes only tool descriptions, not schemas, names, or permissions.

### L4 — E6 publication
Committed E6 as `1b8deb9` after privacy redaction (`feat(mcp): analyze E4 traffic and reduce catalog cost`) and pushed the new branch; `git ls-remote` confirmed the same remote HEAD. Native risk assessment was medium with `review_due=false`, reason `under_budget`. The rewritten E6 commit has 366 authored changed lines. The user requested one final PR, but the accumulated E6–E8 diff may exceed the review-size budget; resolve the PR exception/chain decision before opening it.

### L5 — E7 implementation and independent verification
Adapted the supplied teaching auditor to the project and copied the inspected fictitious `clima_mcp.py` fixture. Added two rules: explicit `destructiveHint` for write tools and `maxLength` for free text, including nullable union schemas. RED: new audit tests could not import the absent auditor; after the first implementation an independent verifier found that `anyOf[string,null]` bypassed the length rule. Added a regression that failed, implemented recursive union inspection, then observed 5 audit tests pass and a scoped independent recheck pass. The own server audited cleanly (exit 0); the checked-in third-party catalog yielded six findings including two ALTA (auditor exit 1), without starting the untrusted server. A static AST test binds the export to the fixture source. Added `seguridad.md`, `pruebas/auditoria-e7.md`, and six evidence-linked `bitacora-ia.md` interactions. Focused MCP suite: 29 passed before the nullable regression; the full suite then had 187 passed and the same unrelated democratic stdin failure reproduced on the base. New auditor functions meet CC<=10; two pre-existing E2 functions remain above the limit. Risk: item 2, security catalog audit behavior; independent verification completed with one scoped correction and recheck.

### L6 — E7 review, safety correction, and test repair
Native review consent was granted. The review identified a missing post-optimization model-selection check; a bounded model-facing probe selected all three current tools correctly for complete requests, and its limits are documented. A second review found that executing an untrusted server even for `tools/list` grants startup privileges; the auditor now requires a static JSON export for untrusted servers and an explicit `--trusted-local` flag for the reviewed own server. A third review flagged privacy in this task log and incomplete linkage between the export and fixture. The user authorized rewriting this feature branch; the original request and account details were removed from every new commit, and a static AST test now checks the export. The reviewed E6–E7 candidate was approved and acknowledged with two non-blocking warnings about catalog-comparison depth. The pre-existing interactive comparison test was fixed by injecting explicit approval only in the test; full suite: 192 passed. The bot-generated sequence PNG commit was preserved during the rewrite.
