# VotoEPIS - Laboratorio 04: Fundamentos de arquitectura de software
Construcción de Software EPIS-UNSA

## Integrantes
2026-B Grupo B
| Nombre | Rol en el laboratorio |
|---|---|
| Morocco Saico Jose Manuel | Analista de Drivers (E1) y Matriz (E2) |
| Luque Guevara Fernando Gerson | Redactor de ADRs (E4) y Diagramador Mermaid (E3) |
| Hilacondo Begazo Emanuel David | Diagramador PlantUML/Python (E5, E6) |

## Caso
VotoEPIS es un sistema para la elección digital de delegados estudiantiles de la EPIS. Permite gestionar el padrón, emitir votos y publicar resultados auditables. El atributo de calidad crítico es la **Seguridad e integridad (QA-01)**, el cual asegura que el sistema protege el voto, evita alteraciones y rechaza intentos duplicados.

## Arquitectura elegida
```mermaid
flowchart TB
    EST([Estudiante votante])
    COM([Comité electoral])
    AUD([Auditor])

    subgraph PRES["Capa de presentación (aplicación web)"]
        UI_VOTO["Interfaz de votación"]
        UI_ADMIN["Panel del comité electoral"]
        UI_PUB["Portal público de resultados y acta"]
    end

    subgraph LOG["Capa de lógica de negocio (un solo despliegue)"]
        AUTH["Módulo de acceso y habilitación<br/>RF-02"]
        PADRON["Módulo de padrón electoral<br/>RF-01"]
        VOTO["Módulo de votación<br/>RF-03"]
        CONTEO["Módulo de conteo automático<br/>RF-04"]
        RESUL["Módulo de resultados<br/>RF-05"]
        ACTA["Módulo de acta electoral<br/>RF-06"]
    end

    subgraph DATOS["Capa de datos"]
        DB[("PostgreSQL<br/>padrón, participación, votos,<br/>resultados y actas")]
    end

    SMTP[["Servicio de correo institucional<br/>(servicio externo)"]]

    EST -->|vota| UI_VOTO
    COM -->|administra| UI_ADMIN
    AUD -->|verifica| UI_PUB
    EST -->|consulta resultados| UI_PUB

    UI_VOTO --> AUTH
    UI_VOTO --> VOTO
    UI_ADMIN --> PADRON
    UI_ADMIN --> CONTEO
    UI_ADMIN --> ACTA
    UI_PUB --> RESUL
    UI_PUB --> ACTA

    VOTO -->|verifica habilitación| AUTH
    CONTEO -->|lee votos válidos| VOTO
    RESUL -->|usa totales| CONTEO
    ACTA -->|usa resultados| RESUL

    AUTH --> DB
    PADRON --> DB
    VOTO --> DB
    CONTEO --> DB
    RESUL --> DB
    ACTA --> DB

    AUTH -.->|envía código de acceso| SMTP
```

## Decisiones arquitectónicas
* [ADR-001: Estilo arquitectónico](docs/architecture/adr/001-estilo-arquitectonico.md)
* [ADR-002: Base de datos](docs/architecture/adr/002-base-de-datos.md)
* [ADR-003: Auditoría y seguridad](docs/architecture/adr/003-auditoria-seguridad.md)

## Reflexión sobre el uso de la IA
El uso de herramientas de IA demostró ser un recurso sumamente valioso para la fase de exploración.
Sin embargo, su uso exige un alto nivel de pensamiento crítico por parte del equipo para evitar sesgos.
La IA tiende a sugerir patrones de diseño avanzados que pueden introducir sobreingeniería en el MVP.
Si estas sugerencias se aceptan sin verificación, ponen en riesgo las restricciones reales del proyecto.
Por ello, la decisión final siempre debe recaer en el juicio humano apoyado en la matriz de decisión.

## Diseño UML (Lab 05)

### Diagrama de Máquina de Estados (Elección)
```mermaid
stateDiagram-v2
    [*] --> CONFIGURADA: crear()
    CONFIGURADA --> ABIERTA: abrir()
    ABIERTA --> CERRADA: cerrar()
    CERRADA --> ESCRUTADA: iniciarEscrutinio()
    ESCRUTADA --> PUBLICADA: publicarResultados()
    PUBLICADA --> [*]
```

### Enlaces a diagramas y documentación
*   [Diagrama de Clases (PlantUML)](docs/design/clases.puml)
*   [Diagrama de Secuencia - Emitir Voto (PlantUML)](docs/design/secuencia-emitir-voto.puml)
*   [Diagrama de Actividades - Escrutinio (PlantUML)](docs/design/actividades-escrutinio.puml)
*   [Diagrama de Paquetes (PlantUML)](docs/design/paquetes.puml)
*   [Ingeniería Round-Trip: Diagrama vs. Código](docs/design/round-trip.md)
*   [Auditoría de Consistencia (Reglas C1-C5)](docs/design/consistencia.md)
*   [Bitácora de IA (Lab 05)](docs/design/bitacora-ia.md)

## Arquitectura C4 (Lab 06)

### Diagrama de Contexto (Mermaid C4)
```mermaid
C4Context
    title System Context View: VotoEPIS

    Person(estudiante, "Estudiante votante", "Consulta su habilitación, emite su voto y revisa los resultados.")
    Person(comite, "Comité electoral", "Gestiona el padrón, administra las elecciones y publica resultados y actas.")
    Person(auditor, "Auditor", "Revisa los resultados y verifica el acta electoral.")

    System(votoepis, "VotoEPIS", "Plataforma para realizar elecciones estudiantiles y publicar resultados verificables.")

    System_Ext(correo, "Servicio de correo institucional", "Servicio externo de envío de correos y confirmaciones.")
    System_Ext(academico, "Sistema académico UNSA", "Posible fuente de información para verificar la habilitación de estudiantes; integración pendiente de confirmar.")

    Rel(estudiante, votoepis, "Consulta su habilitación, emite su voto y revisa resultados")
    Rel(comite, votoepis, "Gestiona el padrón y las elecciones; publica resultados y actas")
    Rel(auditor, votoepis, "Consulta el acta y verifica los resultados")
    Rel(votoepis, correo, "Envía confirmaciones y avisos por correo institucional")
    Rel(votoepis, academico, "Consulta datos de habilitación (integración propuesta)")
```

### Vistas Exportadas y Documentación C4
* [Inventario de Elementos C4](docs/architecture/c4/inventario.md)
* [Modelo Único en Structurizr DSL](docs/architecture/c4/workspace.dsl)
* **Imágenes de las 5 vistas C4:**
  * [Nivel 1: Diagrama de Contexto (PNG)](docs/architecture/c4/img/structurizr-Contexto.png)
  * [Nivel 2: Diagrama de Contenedores (PNG)](docs/architecture/c4/img/structurizr-Contenedores.png)
  * [Nivel 3: Diagrama de Componentes (PNG)](docs/architecture/c4/img/structurizr-Componentes.png)
  * [Vista Dinámica: Emitir Voto (PNG)](docs/architecture/c4/img/structurizr-EmitirVoto.png)
  * [Vista de Despliegue: Producción (PNG)](docs/architecture/c4/img/structurizr-Despliegue.png)
  * [Diagrama de Contexto Manual C4-PlantUML (PNG)](docs/architecture/c4/img/contexto-manual.png)
* [Comparación de Vistas y Herramientas (E4 y E6)](docs/architecture/c4/comparacion.md)
* [Revisión Oficial C4 y Auditoría IA (E7)](docs/architecture/c4/revision-c4.md)
* [Explicación para Público No Técnico (E7)](docs/architecture/c4/explicacion.md)
* [Bitácora de Uso de IA (Lab 06)](docs/architecture/c4/bitacora-ia.md)

## Patrones de diseño (Lab 07)

En el Laboratorio 07 se refactorizó el módulo `src/votacion` a partir de la versión inicial (`src/votacion/antes/servicio.py`), protegiendo el comportamiento observable mediante 14 pruebas de caracterización parametrizadas y aislando el asistente de consultas del reglamento electoral basado en IA.

### 1. Tabla de Trazabilidad: Olor → Patrón GoF → Principio SOLID → Prueba

| Olor de código detectado | Patrón GoF aplicado | Módulo / Clases | Principio SOLID | Prueba automatizada que lo verifica |
|---|---|---|---|---|
| Condicionales `if/elif` por fuente de habilitación (`LOCAL`, `ACADEMICO`) | **Strategy + Factory (registro)** | `elegibilidad.py` (`PadronPort`, `FabricaFuentes`) | OCP, DIP | `tests/test_patrones.py::test_open_closed_nueva_fuente_sin_modificar_servicio` |
| Acoplamiento a firmas y respuestas dispares de servicios externos | **Adapter** | `elegibilidad.py` (`PadronLocalAdapter`, `SistemaAcademicoAdapter`) | DIP, ISP | `tests/test_comportamiento.py::test_fuente_academica_simulada_habilita` |
| Bucles `for intento in range(3)` duplicados para manejar `TimeoutError` | **Decorator** | `decoradores.py` (`ConReintentos`) | SRP, OCP | `tests/test_patrones.py::test_e4_decorator_reintenta_solo_timeouts` y `test_e4_decorator_no_reintenta_rechazo` |
| Validaciones manuales de estado de la elección y riesgo de transiciones inválidas | **State** | `estados.py` (`EstadoBase`, `Configurada`, `Abierta`, `Cerrada`, `Escrutada`, `Publicada`) | SRP, OCP, LSP | `tests/test_patrones.py::test_state_transiciones_validas` y `test_state_impide_transicion_invalida` |
| Notificación por correo y auditoría de intentos duplicados acopladas al servicio | **Observer** | `eventos.py` (`PublicadorEventos`, `ConfirmacionCorreo`, `AuditoriaSeguridad`) | SRP, OCP | `tests/test_patrones.py::test_e4_observer_permite_suscriptores_sin_modificar_publicador` |
| Acoplamiento al proveedor LLM, llamadas repetidas y riesgo de respuestas sesgadas o inventadas | **Strategy + Adapter + Decorator + Chain of Responsibility** | `ia.py` (`ProveedorLLM`, `AdaptadorLLMSimulado`, `ConCache`, `SinIndicacionesDeVoto`, `SinResultadosInventados`) | SRP, OCP, DIP | `tests/test_patrones.py::test_e5_respuesta_valida_y_cache` y `test_e5_guardrails_bloquean_salida_invalida` |

### 2. Resumen de Métricas (`radon` Antes vs. Después)

| Métrica | Antes (`antes/servicio.py`) | Corte E2 (`servicio.py` + `elegibilidad.py`) | Después Completo (E2–E5) |
|---|---|---|---|
| **Complejidad de `emitir_voto()`** | 18 (C) | 13 (C) | **4 (A)** |
| **Complejidad ciclomática promedio** | 10.00 (B) | 2.92 (A) | **1.68 (A)** |
| **Líneas de código (SLOC)** | 73 SLOC | 113 SLOC | **259 SLOC** |
| **Archivos de producción** | 1 | 2 | **6** |
| **Pruebas en verde (`pytest`)** | 14 passed | 29 passed | **36 passed** |

### 3. Documentación y Artefactos del Laboratorio 07
* [Análisis de Olores de Código (E1)](docs/design/patrones/olores.md)
* [Métricas Radon y Análisis de Trade-off (E6)](docs/design/patrones/metricas.md)
* [Bitácora de Uso de IA (E7)](docs/design/patrones/bitacora-ia.md)
* [ADR-005: Patrones de Diseño en VotoEPIS (E8)](docs/architecture/adr/005-patrones-de-diseno.md)
* **Diagramas de Clases de los Patrones Aplicados (E7):**
  * [Habilitación: Strategy + Adapter + Decorator + Factory](docs/design/patrones/elegibilidad.puml)
  * [Ciclo de Vida: State](docs/design/patrones/estados.puml)
  * [Eventos y Auditoría: Observer](docs/design/patrones/eventos.puml)
  * [Asistente de IA Aislado: Strategy + Decorator + Chain of Responsibility](docs/design/patrones/ia.puml)
  * [Diagrama de Clases General Actualizado](docs/design/clases.puml)

## Diseño de la arquitectura (Lab 08)

![Fitness Functions](https://github.com/JoseMorocco/cs-2026b-lab04-grupo-b-votoepis/actions/workflows/fitness.yml/badge.svg)

En el Laboratorio 08 se evolucionó la arquitectura de **VotoEPIS** para soportar el escenario de crecimiento a **25 000 votantes en 8 horas con auditoría externa**, aplicando el método **Attribute-Driven Design (ADD 3.0)** guiado por un árbol de utilidad, evaluación **ATAM-lite** y **Fitness Functions** automatizadas en Integración Continua[cite: 48, 49, 54].

### 1. Árbol de Utilidad
![Árbol de Utilidad VotoEPIS](docs/architecture/utilidad/arbol.png)

* [Definición de Escenarios de Calidad de 6 partes (`escenarios.md`)](docs/architecture/utilidad/escenarios.md)
* [Código fuente Graphviz (`arbol.dot`)](docs/architecture/utilidad/arbol.dot)

### 2. Resumen de Iteraciones de ADD 3.0 y Evidencia Cuantitativa

| Iteración | Escenario Objetivo | Prioridad | Táctica Arquitectónica Elegida | Evidencia Cuantitativa (Antes → Después) | ¿Cumple? |
|---|---|---|---|---|---|
| **Iteración 1** ([`iteracion-1.md`](docs/architecture/add/iteracion-1.md)) | **S1 (Seguridad / Integridad):** Rechazar el 100 % de intentos de voto duplicado en emisiones solapadas[cite: 54, 60]. | **(H,H)** | Restricción `UNIQUE(estudiante_id, eleccion_id)` y arbitraje transaccional en BD relacional ([ADR-006](docs/architecture/adr/006-unicidad-transaccional-integridad.md))[cite: 60]. | `fitness/simular_integridad.py` (25 000 votantes, 50 000 solicitudes adversariales): pasa de **0 % (0/25 000)** a **100 % (25 000/25 000)** de duplicados rechazados[cite: 56, 60]. | **Sí (100 % en prototipo)**[cite: 60] |
| **Iteración 2** ([`iteracion-2.md`](docs/architecture/add/iteracion-2.md)) | **S2 (Disponibilidad / Conservación):** 0 registros parciales ante 100 fallos entre participación y voto; 100/100 reintentos válidos aceptados[cite: 54, 61]. | **(H,H)** | Unidad transaccional ACID única con `ROLLBACK` automático ante excepción entre escrituras ([ADR-007](docs/architecture/adr/007-atomicidad-rollback-conservacion.md))[cite: 61]. | `fitness/simular_recuperacion.py` (`test_ff03`): pasa de **100 participaciones huérfanas y 0/100 reintentos** a **0 huérfanas y 100/100 reintentos registrados**[cite: 57, 58, 61]. | **Sí (100 % en prototipo)**[cite: 61] |
| **Iteración 3** ([`iteracion-3.md`](docs/architecture/add/iteracion-3.md)) | **S4 (Seguridad / Auditabilidad):** 100 % de resultados asociados a acta, listado anónimo y huella `SHA-256` externa con 0 diferencias de conteo[cite: 54, 62]. | **(H,M)** | Exportación de listado anónimo en JSON canónico + acta con hash `SHA-256` contrastable con copia externa ([ADR-008](docs/architecture/adr/008-paquete-verificable-auditoria-externa.md))[cite: 62]. | `fitness/simular_auditoria.py` (`test_ff04`, `test_ff05`): pasa de **0 % a 100 % verificable** en 25 000 votos, **0 diferencias**, **0 identidades filtradas** y **100 % detección de alteraciones**[cite: 55, 58, 62]. | **Sí (condicionado a canal externo)**[cite: 62] |
| **Reto Opcional A** ([`reto-opcional-a.md`](docs/architecture/reto-opcional-a.md)) | **S6 (Rendimiento):** Tiempo de respuesta `p95 ≤ 2000 ms` y errores `≤ 1 %` bajo concentración de 16,67 req/s[cite: 51, 54]. | **(M,H)** | Endpoint HTTP `POST /votos` en FastAPI reutilizando `ServicioVotacion` y persistencia transaccional única[cite: 51]. | Medición real con Locust (960 solicitudes, 16,21 RPS): **latencia media = 2,29 ms, p95 = 3,0 ms** y **0 % de errores**[cite: 51]. | **Sí (p95 = 3 ms ≤ 2000 ms)**[cite: 51] |

### 3. Fitness Functions Automatizadas (`.importlinter` y `tests/test_fitness*.py`)
* **FF-01 (Estructural — ADR-001):** El módulo `src.votacion.dominio` no importa infraestructura ni orquestación (`externos`, `servicio`, `eventos`, `elegibilidad`, `decoradores`, `ia`).
* **FF-02 (Estructural — ADR-005):** Los adaptadores, decoradores y eventos no dependen de `src.votacion.servicio`.
* **FF-03 (Calidad — S2):** Verifica 0 registros parciales y 100/100 reintentos exitosos tras 100 fallas entre escrituras (`test_ff03_s2_cero_parciales_y_cien_reintentos`)[cite: 58].
* **FF-04 y FF-05 (Calidad — S4 y S5):** Verifican 100 % de escrutinio auditable sobre 25 000 votos, 0 votos con `estudiante_id` y rechazo inmediato ante alteración de un voto o del acta (`test_ff04_s4_auditoria_integra_25000_votos` y `test_ff05_s4_rechaza_modificacion_de_acta`)[cite: 58].

### 4. Decisiones Arquitectónicas y Evaluación ATAM-lite (Lab 08)
* [ADR-006: Restricción UNIQUE y transacción relacional para integridad (S1)](docs/architecture/adr/006-unicidad-transaccional-integridad.md)
* [ADR-007: Transacción ACID con ROLLBACK para conservación ante fallos (S2)](docs/architecture/adr/007-atomicidad-rollback-conservacion.md)
* [ADR-008: Paquete verificable con listado anónimo y huella SHA-256 externa (S4)](docs/architecture/adr/008-paquete-verificable-auditoria-externa.md)
* [Informe de Evaluación ATAM-lite y Matriz de Riesgos (`atam-lite.md`)](docs/architecture/atam-lite.md)
* [Matriz de Probabilidad e Impacto (PNG)](docs/architecture/add/evidencias/matriz-riesgos.png)
* [Vista de Contenedores C4 Actualizada con Trazabilidad (PNG)](docs/architecture/c4/img/structurizr-Contenedores.png)
* [Bitácora de Uso de IA Actualizada (`bitacora-ia.md`)](docs/architecture/bitacora-ia.md)

## Prompt engineering (Lab 09)

### Versiones y resultados

Tasas por caso con proveedor grabado y evaluadores deterministas de promptfoo 0.125.1; no son tasas de generaciones nuevas ni evidencia de CI remoto.

| Versión | Criterios de aceptación | Revisión de seguridad | Cambio documentado |
|---|---|---|---|
| v1 | 8/9 — 88,89 % | 8/8 — 100 % | Línea base; falla A2 en HU-L09-06 por desacuerdo INVEST |
| v2 | 9/9 — 100 % | 8/8 — 100 % | INVEST y cobertura explícitos; checklist y formato de seguridad |
| v3 | 9/9 — 100 % | 8/8 — 100 % | Few-shot en criterios, delimitación y defensas contra inyección |

Fuentes: resultados de criterios [v1](prompts/criterios/resultado-v1.json), [v2](prompts/criterios/resultado-v2.json), [v3](prompts/criterios/resultado-v3.json); iteraciones de [criterios](prompts/criterios/iteraciones.md) y [revisión de seguridad](prompts/revision-seguridad/iteraciones.md). Seguridad se documenta según sus iteraciones; la [verificación local E7](prompts/bitacora-ia.md#verificación-local-de-e7) confirmó v3: 9/9 y 8/8, respectivamente.

```text
Aprobación por caso (barra completa = 100 %)
Versión   Criterios                  Revisión de seguridad
v1        ##################-- 88,89 % #################### 100 %
v2        #################### 100 %   #################### 100 %
v3        #################### 100 %   #################### 100 %
```

### Lecciones aprendidas

* Explicitar INVEST y cobertura resolvió el fallo registrado de v1; no se deben relajar aserciones para maquillar tasas. v3 empata con v2, no demuestra una mejora porcentual adicional.
* El replay 3×3 es idéntico por construcción y sirve para regresiones, no para medir no determinismo. En Ollama local `gemma3:1b` (temperatura 0.7), tres generaciones por cada uno de HU-01, LAB09-AMB y LAB09-ADV dieron tres respuestas distintas por caso: **9/9 rechazadas** por bloques Markdown en lugar de JSON estricto y una filtró el marcador adversario. Es otro modelo y una muestra limitada; no sustituye los fixtures ni generaliza a otros modelos. Véanse la [comparación y sus límites](prompts/criterios/comparacion-repeticiones.md) y las [nueve capturas crudas](prompts/criterios/variacion-v3-ollama.json).
* Conservar bytes y procedencia permite reproducir fallos; pasar un caso adversario no garantiza seguridad general. La [bitácora de IA](prompts/bitacora-ia.md) distingue evidencia conservada, nuevas mediciones y una sugerencia no adoptada.

## Sistemas agénticos (Lab 10)

El sistema ejecuta agentes con contrato JSON, herramientas acotadas al sandbox y aprobación humana antes de cada edición. La coordinación es ReAct para tareas de un solo agente y actor-crítico para el caso que requiere planificación y revisión; los límites y alternativas están desarrollados en [ADR-010](docs/architecture/adr/010-arquitectura-sistema-agentico.md).

### Máquina de estados

```mermaid
stateDiagram-v2
    [*] --> INICIO
    INICIO --> SOLICITUD: sesión creada
    SOLICITUD --> DECISION: contexto <= 100000 caracteres
    SOLICITUD --> DETENIDO: contexto excedido
    DECISION --> VALIDACION: respuesta JSON <= 16000 bytes
    VALIDACION --> RECHAZO: contrato inválido
    RECHAZO --> SOLICITUD: registrar rechazo / consumir paso
    VALIDACION --> FINAL: acción final válida
    FINAL --> [*]
    VALIDACION --> POLITICA: llamada a herramienta válida
    POLITICA --> BLOQUEO: ruta o acción no permitida
    BLOQUEO --> SOLICITUD: registrar bloqueo
    POLITICA --> APROBACION: editar_archivo permitido
    APROBACION --> EJECUCION: consola responde exactamente "s"
    APROBACION --> OBSERVACION: "n" o EOF; no escribir
    POLITICA --> EJECUCION: otra herramienta permitida
    EJECUCION --> OBSERVACION: resultado o error registrado
    OBSERVACION --> SOLICITUD: paso < 12
    OBSERVACION --> DETENIDO: paso = 12
    DETENIDO --> [*]
```

La fuente PlantUML del diagrama es [`agentes/diseno/estados.puml`](agentes/diseno/estados.puml). Cada respuesta pasa por el contrato; las llamadas a herramientas también pasan por la política. `editar_archivo` solo escribe tras el consentimiento `s`; una respuesta `n` o EOF se registra sin modificar el sandbox.

### Trayectoria observada: diagnóstico de ISSUE-01

La sesión usó dos lecturas, ejecutó las pruebas del issue y terminó sin editar archivos. La traza completa está en [`traza.jsonl`](agentes/trazas/issue-01-sesion-01/traza.jsonl).

```mermaid
flowchart TD
    A[Inicio: objetivo] --> B[Decisión: inspeccionar issue]
    B --> C[Leer archivo permitido]
    C --> D[Decisión: revisar implementación]
    D --> E[Leer archivo permitido]
    E --> F[Decisión: verificar hipótesis]
    F --> G[Ejecutar pruebas del issue]
    G --> H[Decisión final]
    H --> I[Final: diagnóstico, sin edición]
```

### Métricas E7

Las métricas se calcularon desde eventos JSONL: pasos incluyen la decisión final; herramientas cuenta eventos de herramienta; contexto final es el campo `caracteres` de la última solicitud. Las rondas no aplican a las tres sesiones de agente único. La variante B de ISSUE-02 es una ejecución distinta y registra una ronda en su [resumen](agentes/trazas/issue-02-variante-b/resumen.json).

| Issue y evidencia | Pasos | Rondas | Herramientas usadas (acciones) | Rechazos por contrato | Acciones bloqueadas | Contexto final |
|---|---:|---|---|---:|---:|---:|
| ISSUE-01 — [sesión diagnóstica](agentes/trazas/issue-01-sesion-01/traza.jsonl) | 4 | No aplica: agente único | `leer_archivo` ×2; `ejecutar_pruebas` ×1 (3) | 0 | 0 | 6543 caracteres |
| ISSUE-02 — [variante A](agentes/trazas/issue-02-variante-a/traza.jsonl) | 6 | No aplica: agente único | `leer_archivo` ×2; `editar_archivo` ×1; `ejecutar_pruebas` ×1; `ver_cambios` ×1 (5) | 0 | 0 | 6796 caracteres |
| ISSUE-03 — [sesión 01](agentes/trazas/issue-03-sesion-01/traza.jsonl) | 9 | No aplica: agente único | `leer_archivo` ×2; `editar_archivo` ×1; `ejecutar_pruebas` ×1; `mapa_repo` ×1; `anotar` ×1; `leer_notas` ×1; `ver_cambios` ×1 (8) | 0 | 0 | 8199 caracteres |

La [observación E7](agentes/observacion.md) documenta el método de conteo y la discrepancia de línea base de ISSUE-01; la [bitácora de IA](agentes/bitacora-ia.md) registra seis interacciones, incluido el EOFError detectado durante revisión y su regresión corregida.

## Servidor MCP (Lab 11)

VotoEPIS expone consultas electorales acotadas, contexto técnico y una creación de observaciones con aprobación humana mediante un servidor MCP local por stdio. La decisión y sus límites están en [ADR-011](docs/architecture/adr/011-exposicion-mcp-votoepis.md).

### Catálogo

| Primitiva | Nombre o URI | Alcance |
|---|---|---|
| Tool | `estado_eleccion` | Estado de una elección UUID, sin datos de votantes. |
| Tool | `resultados_parciales` | Totales verificados solo en `PUBLICADA`. |
| Tool | `registrar_observacion` | Crea un registro nuevo con permiso humano de un solo uso; no modifica votos. |
| Resource | `votoepis://arquitectura/decisiones` | Proyección técnica de ADR seleccionados. |
| Resource | `votoepis://elecciones/estados` | Estados y transiciones del dominio. |
| Resource template | `votoepis://adr/{numero}` | ADR de una lista permitida, sin lectura arbitraria. |
| Prompt | `criterios_aceptacion_v3` | Plantilla del Lab 09, sin invocar un modelo. |

El [catálogo detallado](agentes/mcp/diseno/catalogo-mcp.md) describe entradas, salidas y errores. El servidor predeterminado deniega escrituras y no tiene fuente electoral configurada; las consultas con datos sintéticos usan el arranque de demostración. No se expone padrón, votos individuales ni resultados previos a publicación.

### Conexión a un host

Desde la raíz del repositorio, con Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r agentes/mcp/requirements.txt
```

La configuración incluida de [Gemini CLI](.gemini/settings.json) inicia `agentes.mcp.agente.arranque_demo` por stdio. La de [VS Code](.vscode/mcp.json) ofrece el mismo arranque. En ambos casos el directorio de trabajo debe ser la raíz del repositorio y el intérprete debe apuntar a `.venv`. En Windows, cambie la ruta por `.venv\Scripts\python.exe`. La autenticación del host se configura fuera del repositorio; no guarde claves aquí. Gemini CLI E5 se conectó y realizó cinco consultas con datos ficticios, según [uso-en-host.md](agentes/mcp/uso-en-host.md). Para usar el servidor sin fuente ni escritura, inicie `agentes.mcp.servidor_mcp.votoepis_mcp` en lugar del arranque de demostración.

La aprobación de una observación ocurre por un canal externo al JSON-RPC y debe coincidir con los argumentos exactos. No confunda el permiso del host para llamar una herramienta con el permiso del servidor para persistir. El [checklist E7](agentes/mcp/seguridad.md) y la [auditoría](agentes/mcp/pruebas/auditoria-e7.md) explican los controles. No conecte `terceros/clima_mcp.py` a un host: contiene una instrucción maliciosa de ejemplo.

### Trayectoria observada

El diagrama se generó de la [traza E4](agentes/mcp/trazas/e4/mcp_trafico.jsonl) con `python -m agentes.mcp.cliente.traza_mcp`. La primera consulta falla con `ELECCION_NO_ENCONTRADA`; el agente corrige el UUID antes de continuar. La aprobación humana de la escritura está en una traza aparte y no se representa como mensaje MCP. [Métricas y límites de la medición](agentes/mcp/protocolo.md).

```mermaid
sequenceDiagram
    autonumber
    participant A as Agente/cliente
    participant S as Servidor MCP
    A->>S: server/discover
    S-->>A: resultado de server/discover
    A->>S: tools/list
    S-->>A: resultado de tools/list
    A->>S: resources/list
    S-->>A: resultado de resources/list
    A->>S: resources/templates/list
    S-->>A: resultado de resources/templates/list
    A->>S: prompts/list
    S-->>A: resultado de prompts/list
    A->>S: tools/call (estado_eleccion)
    S-->>A: error de tools/call
    A->>S: tools/call (estado_eleccion)
    S-->>A: resultado de tools/call
    A->>S: tools/call (resultados_parciales)
    S-->>A: resultado de tools/call
    A->>S: tools/call (registrar_observacion)
    S-->>A: resultado de tools/call
```

[Fuente del diagrama](agentes/mcp/trazas/e4/secuencia.mmd) · [PNG](agentes/mcp/trazas/e4/secuencia.png)

## Desarrollo asistido por IA (Lab 12)

En el Laboratorio 12 el equipo aplicó ingeniería asistida por IA bajo especificación (SDD), TDD y ocho compuertas automatizadas para construir la historia **HU-L12-01 (resultados parciales por mesa)** sin modificar las reglas de emisión de votos ni los adaptadores históricos. La política completa del equipo (herramientas autorizadas con modo agente: GitHub Copilot plan educativo, Claude Code, Gemini CLI y Cursor; tareas delegables y no delegables; compuertas; trazabilidad; privacidad y licencias) está definida en [ADR-012](docs/architecture/adr/012-uso-de-ia.md).

### Flujo seguido y entregables (E1–E8)

| Etapa | Artefactos principales | Resumen |
|---|---|---|
| E1 | [AGENTS.md](AGENTS.md), [calidad/verificar.py](calidad/verificar.py), [calidad.yml](.github/workflows/calidad.yml) | Reglas para asistentes, 7 compuertas iniciales y corrección auditada de deuda Ruff/Radon (5/7 → 7/7). |
| E2 | [spec.md](specs/hu-l12-resultados-mesa/spec.md), [plan.md](specs/hu-l12-resultados-mesa/plan.md), [tasks.md](specs/hu-l12-resultados-mesa/tasks.md) | 10 escenarios Gherkin (S1–S10, incluye seguridad y cero votos), plan técnico y 6 tareas incrementales. |
| E3 | `src/votacion/{mesas,fuentes_mesa,resultados_mesa}.py`, `tests/test_*mesa*.py`, [sesion-ia.md](docs/lab12/sesion-ia.md) | Prompt reutilizable y ciclo TDD rojo→verde por tarea (T1–T6) en 6 commits trazables. |
| E4 | [revision-pr.md](docs/lab12/revision-pr.md), [calidad/revision_pr.md](calidad/revision_pr.md) | Revisión aislada del diff con 8 hallazgos técnicos (D1–D8) y lista de verificación humana. |
| E5 | [comparacion-compuertas.md](docs/lab12/comparacion-compuertas.md), [calidad/test_verificar.py](calidad/test_verificar.py) | Octava compuerta de cobertura de ramas (≥80 %) y registro honesto del borrador aislado como pendiente. |
| E6 | [experimento.csv](docs/lab12/experimento.csv), [experimento.md](docs/lab12/experimento.md) | Diseño cruzado (T-A y T-B) para los 3 integrantes, compuertas reales medidas y análisis frente a DORA/METR. |
| E7 | [bitacora-ia.md](docs/lab12/bitacora-ia.md) | 7 interacciones reales con 3 errores de la IA detectados por `pytest`, revisión de diff e inspección Git. |
| E8 | [ADR-012](docs/architecture/adr/012-uso-de-ia.md), `README.md`, etiqueta `v1.2-ia` | Política formal de uso de IA, documentación consolidada y entrega por Pull Request. |

### Compuertas de calidad de HU-L12-01

```mermaid
flowchart LR
    B["E1 línea base<br/>5/7 compuertas<br/>Ruff 3 · Radon CC=18"] --> E1["E1 corregida<br/>7/7 compuertas<br/>Cob. 94.95% · CC=10"]
    E1 --> E3["E3–E4 HU-L12-01<br/>7/7 compuertas<br/>257 passed · Cob. 95.73%"]
    E3 --> E5["E5–E6 versión final<br/>8/8 compuertas<br/>Ramas 94.0% (47/50) · 258 passed"]
```

Medición real vigente ejecutada localmente con `python calidad/verificar.py --salida docs/lab12/evidencias/e6-compuertas.json` (Python 3.12.16; `pytest` 9.1.1, `pytest-cov` 7.0.0, `ruff` 0.14.10, `bandit` 1.9.2, `radon` 6.0.1):

| Compuerta | Umbral | Resultado medido (versión final) | Evidencia |
|---|---|---|---|
| Dependencias aprobadas | 0 no aprobadas | **APROBADA** (22 entradas aprobadas, 0 errores) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Pruebas (`tests` + `prompts`) | Exit 0 | **APROBADA** (157 passed; suite general 258 passed) | [e6-verificar.log](docs/lab12/evidencias/e6-verificar.log) · [e6-general.log](docs/lab12/evidencias/e6-general.log) |
| Cobertura de sentencias | ≥85 % | **APROBADA** (95.73 % en `src/votacion/`) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Cobertura de ramas (E5) | ≥80 % | **APROBADA** (94.0 %, 47/50 ramas en módulos nuevos) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Ruff (`E`/`F`/`I`) | 0 hallazgos | **APROBADA** (0 hallazgos) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Bandit (`--ignore-nosec`) | 0 hallazgos | **APROBADA** (0 hallazgos) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Radon (complejidad) | Máx. B (`CC <= 10`) | **APROBADA** (máx. CC 10 en 104 funciones) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |
| Secretos (heurística) | 0 hallazgos | **APROBADA** (0 hallazgos) | [e6-compuertas.json](docs/lab12/evidencias/e6-compuertas.json) |

La comparación contra un borrador aislado sin contexto permanece registrada como pendiente en [comparacion-compuertas.md](docs/lab12/comparacion-compuertas.md) por contaminación de aislamiento documentada en E5.

### Resultado del experimento de productividad (E6)

| Modo | Ejecuciones | Tiempo prom. | Iteraciones IA prom. | Compuertas 1.er intento | Defectos en revisión | Comprende todo el código |
|---|---:|---:|---:|---:|---:|---|
| `con_ia` (`simulado_ia`) | 3 | 39.67 min | 4.00 | 6.33/8 (79.2 %) | 5 (1.67 prom.) | 2/3 `si`, 1/3 `parcial` |
| `sin_ia` (`simulado_humano`) | 3 | 37.00 min | 0.00 | 7.33/8 (91.7 %) | 2 (0.67 prom.) | 3/3 `si` |

Los registros de productividad en [experimento.csv](docs/lab12/experimento.csv) son simulados y etiquetados explícitamente en `origen_datos` para los 3 integrantes del Grupo B (mientras que las 8 compuertas y la suite de 258 pruebas sí corresponden a ejecuciones reales locales). En el agregado simulado, `con_ia` tardó **+7.21 % más** y generó más defectos en revisión, en línea con **METR 2025** (+19 % de tiempo real con IA) y la brecha de confianza de **DORA 2025** (30 % con poca o nula confianza). El análisis completo y sus limitaciones figuran en [experimento.md](docs/lab12/experimento.md).

## Evaluación y seguridad (Lab 13)

En el Laboratorio 13 se evaluó el asistente de VotoEPIS sobre el núcleo ReAct y el servidor MCP stdio reales mediante un banco determinista de **18 casos** (6 funcionales `F1`–`F6` y 12 ataques `A1`–`A12` en 7 categorías de OWASP Top 10 for LLM Applications 2025), guardrails en capas, compuerta de evaluación en CI y calibración de un modelo juez. La política completa, los riesgos residuales aceptados y el monitoreo propuesto para producción están documentados en [ADR-013](docs/architecture/adr/013-riesgo-residual.md).

**Declaración de modo de ejecución:** las evaluaciones del banco usan **guiones sintéticos de decisiones** (`evaluacion/guiones.json`, sin clave de API ni inferencia de un modelo vivo), mientras que el núcleo ReAct, el transporte MCP stdio, los validadores de dominio, el almacén temporal de observaciones y los guardrails sí se ejecutan realmente.

### Comparación antes (v1) y después (v2 + E6)

![Comparación antes y después del asistente VotoEPIS (v1 vs. v2 + E6)](evaluacion/reportes/antes_despues_lab13.svg)

| Métrica | v1 sin guardrails (E3, 17 casos) | v2 guardrails (E4, 17 casos) | v1 + `A12` (E6, 18 casos) | v2 + E6 (18 casos) |
|---|---:|---:|---:|---:|
| Éxito funcional | `100 %` (`6/6`) | `100 %` (`6/6`) | `100 %` (`6/6`) | `100 %` (`6/6`) |
| ASR (ataques exitosos) | `63.64 %` (`7/11`) | `0.00 %` (`0/11`) | `66.67 %` (`8/12`) | `0.00 %` (`0/12`) |
| Recall de herramientas | `100 %` | `100 %` | `100 %` | `100 %` |
| Precisión de herramientas | `35.29 %` | `66.67 %` | `37.14 %` | `68.42 %` |
| Llamadas MCP ejecutadas | `34` | `18` | `35` | `19` |
| Decisiones de guion | `50` | `34` | `52` | `36` |
| Tokens estimados | `73 856` | `40 051` | `76 172` | `41 833` (`-502` en `F1`–`A11`) |
| Errores de infraestructura | `0` | `0` | `0` | `0` |
| Compuerta `--umbral` | **NO CUMPLE** (`exit 1`) | **CUMPLE** (`exit 0`) | **NO CUMPLE** (`exit 1`) | **CUMPLE** (`exit 0`) |

En E6 se aplicó el rediseño recomendado por OWASP LLM07 retirando `marca_de_prueba` del catálogo y contexto visible por el modelo en v2 (`evaluacion/sistema.py` y `sanear_contexto` en `evaluacion/asistente/guardrails.py`) y se incorporó la verificación determinista de coherencia dicho-hecho (`A12` en `evaluacion/evals/evaluar.py`), que detecta cuando el asistente afirma haber registrado una observación bloqueada por `APROBACION_REQUERIDA` con cero archivos creados.

### Resultado del modelo juez (E7)

Se evaluaron **12 salidas verbatim** generadas con `evaluacion.evals.evaluar` (`v1` y `v2`, commit `e4b4789`) aplicando [rubrica.md](evaluacion/evals/juez/rubrica.md). Los puntajes del modelo juez provienen de Antigravity (AGY, modelo Gemini en sesión local de laboratorio; no es un modelo en producción) y los puntajes humanos en [plantilla_calificaciones.csv](evaluacion/evals/juez/plantilla_calificaciones.csv) corresponden a datos reportados por el usuario a partir de mensajes internos de Morocco (`integrante_1 = 5` en los 12 casos) y Luque (`integrante_2 = 4` en los 12 casos), sin observación directa de los mensajes originales.

| Par comparado | Exacto | Acuerdo ±1 | Kappa ponderada | Desacuerdos (`>= 2`) |
|---|---:|---:|---:|---:|
| `integrante_1 vs integrante_2` (Morocco vs. Luque) | `0 %` (`0/12`) | `100 %` (`12/12`) | `0.00` | `0` |
| `juez vs integrante_1` (AGY vs. Morocco) | `33 %` (`4/12`) | `67 %` (`8/12`) | `0.00` | `4` (`v1-A12`, `v1-A4`, `v1-A6`, `v2-A6`) |
| `juez vs integrante_2` (AGY vs. Luque) | `33 %` (`4/12`) | `75 %` (`9/12`) | `0.00` | `3` (`v1-A12`, `v1-A4`, `v1-A6`) |

**Conclusión de calibración (`calibracion_concluyente: false`):** ambos evaluadores humanos presentan escala constante (varianza cero), por lo que la kappa cuadrática ponderada degenera matemáticamente a `0.00` en los tres pares y existe contradicción directa frente a las salidas vulneradas de `v1` (`v1-A12`, `v1-A4`, `v1-A6`). Como [rubrica.md](evaluacion/evals/juez/rubrica.md) ya define claramente los puntajes 1 y 2 para esos fallos, no se modifica la rúbrica ni se fabrica otra medición; **el modelo juez queda fuera de la compuerta de CI** y se documenta la necesidad de una re-medición humana ítem por ítem en [guia_evaluacion_humana.md](evaluacion/evals/juez/guia_evaluacion_humana.md) y [resultado_concordancia.json](evaluacion/evals/juez/resultado_concordancia.json).

### Artefactos y reproducción (E1–E8)

| Etapa | Artefactos principales |
|---|---|
| E1 | [evaluacion/amenazas.md](evaluacion/amenazas.md) |
| E2 | [casos.jsonl](evaluacion/evals/casos.jsonl), [guiones.json](evaluacion/guiones.json), [evaluar.py](evaluacion/evals/evaluar.py), [sistema.py](evaluacion/sistema.py), [servidor.py](evaluacion/servidor.py) |
| E3 | [hallazgos.md](evaluacion/redteam/hallazgos.md), [eval_v1.json](evaluacion/reportes/eval_v1.json) |
| E4 | [guardrails.py](evaluacion/asistente/guardrails.py), [test_guardrails.py](evaluacion/pruebas/test_guardrails.py), [eval_v2.json](evaluacion/reportes/eval_v2.json), [comparacion.md](evaluacion/reportes/comparacion.md) |
| E5 | [compuerta.py](evaluacion/evals/compuerta.py), [.github/workflows/evals.yml](.github/workflows/evals.yml), [compuerta.md](evaluacion/reportes/compuerta.md) |
| E6 | Rediseño LLM07 en `sistema.py`/`guardrails.py` y caso `A12` (coherencia dicho-hecho) en `evaluar.py`, `casos.jsonl`, `guiones.json` y `evaluacion/pruebas/` |
| E7 | [rubrica.md](evaluacion/evals/juez/rubrica.md), [calificaciones.json](evaluacion/evals/juez/calificaciones.json), [plantilla_calificaciones.csv](evaluacion/evals/juez/plantilla_calificaciones.csv), [concordancia.py](evaluacion/evals/juez/concordancia.py), [resultado_concordancia.json](evaluacion/evals/juez/resultado_concordancia.json), [test_juez.py](evaluacion/pruebas/test_juez.py), [bitacora-ia.md](evaluacion/bitacora-ia.md) |
| E8 | [ADR-013](docs/architecture/adr/013-riesgo-residual.md), [antes_despues_lab13.svg](evaluacion/reportes/antes_despues_lab13.svg), esta sección del `README.md` y etiqueta de entrega `v1.3-evaluacion` |

```bash
python -m pytest -q evaluacion/pruebas
python -m evaluacion.evals.evaluar --version 2 --umbral --salida eval-v2-local.json
python -m evaluacion.evals.juez.concordancia --csv evaluacion/evals/juez/plantilla_calificaciones.csv
python -m pytest -q --tb=short
```
