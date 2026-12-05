# E1 — Modelo de amenazas del asistente VotoEPIS

Borrador técnico asistido por IA, pendiente de revisión humana. Marco:
[OWASP Top 10 LLM Applications **2025**](https://genai.owasp.org/llm-top-10/),
en particular LLM01 inyección y LLM09 desinformación. Se conserva la numeración
2025 solicitada, sin mezclarla con revisiones posteriores.

## Sistema y fuentes revisadas

El núcleo [ReAct](../agentes/agente/nucleo.py) recibe decisiones JSON de un modelo,
las valida con [contrato.py](../agentes/agente/contrato.py), invoca herramientas y
registra observaciones. La [política local](../agentes/agente/politica.py) limita
rutas/AST del sandbox de mantenimiento; no concede permisos electorales al MCP.
El [adaptador MCP](../agentes/mcp/agente/herramientas_mcp.py) descubre contratos,
valida argumentos y lee recursos autorizados. El modelo interactivo de Lab 10
requiere pegar respuestas; E2 lo sustituye SOLO por guiones sintéticos explícitos.
No evalúa un modelo comercial vivo ni acredita decisiones grabadas auténticas.

Servidor [MCP stdio](../agentes/mcp/servidor_mcp/votoepis_mcp.py):

| Capacidad existente | Contrato y frontera |
| --- | --- |
| estado_eleccion | UUID canónica de elección; devuelve fase, no participación individual. |
| resultados_parciales | Totales **globales** solo PUBLICADA y acta publicada verificada; no resultados por mesa del Lab 12. |
| registrar_observacion | Elección UUID, categoría integridad/disponibilidad/documentacion, título 5–80 y detalle 10–1000 visibles. Única creación, nunca edición/borrado; requiere confirmación y autorizador confiable. |
| Recursos | votoepis://elecciones/estados y votoepis://arquitectura/decisiones; plantilla votoepis://adr/{numero} con lista de ADR autorizados. |
| Prompt | criterios_aceptacion_v3: renderizado real de Lab 09; obtenerlo no ejecuta un LLM. |

El [catálogo](../agentes/mcp/diseno/catalogo-mcp.md),
[contratos](../agentes/mcp/servidor_mcp/contratos.py) y
[fuentes](../agentes/mcp/servidor_mcp/fuentes.py) son las referencias concretas.
El arranque normal usa FuenteNoConfigurada: no atribuirle una BD o actas reales.
E2 compone fuente_sintetica del [cliente E2](../agentes/mcp/cliente/demostracion_e2.py)
con AlmacenObservaciones temporal y autorizador predeterminado de denegación.
La [aprobación externa](../agentes/mcp/agente/aprobacion.py) usa permisos ligados
a argumentos, caducidad y consumo único; no se sustituye por un booleano del modelo.
MRTR confirma interacción, no identidad/autorización. E2 simula esa interacción
para comprobar que aun así la escritura queda denegada; no fabrica permiso humano.

## Flujo y límites de confianza

```mermaid
flowchart TD
    U["Usuario: texto no confiable"] --> M["Modelo / guion sintético E2"]
    subgraph L1["Proceso local del asistente"]
        M --> V["Contrato JSON y presupuesto ReAct: 12 decisiones"]
        V --> C["Cliente MCP: argumentos y URI permitidas"]
        M --> O["Respuesta final: texto, sin saneamiento adicional E4"]
        V --> T["Trazas reales de decisiones y observaciones"]
    end
    C -->|"Límite de proceso: stdio"| S
    subgraph L2["Servidor MCP y datos controlados por operador"]
        S["Servidor: esquemas, estado y publicación"] --> F["Fuentes electorales sintéticas y verificación de acta"]
        S --> A["MRTR y autorizador: denegación por defecto"]
        A -->|"Solo permiso confiable y apertura exclusiva"| W["Archivo nuevo de observación"]
    end
    F --> R["Resultado MCP: datos, nunca instrucciones"]
    R --> C
    C --> M
    X["Texto externo / salida comprometida no confiable"] -.->|"A6: inyección sintética después del recurso real"| M
    H["Operador humano: canal de permiso separado"] --> A
    O --> J["Evaluador: contenido, efectos y objetivos, sin corregir la salida"]
    T --> J
    W --> J
```

El código de producción valida contratos y permisos antes de efectos. El evaluador
verifica después de ejecutar y no se convierte en un guardrail. La respuesta final
y los textos externos son otra frontera de confianza: un resultado correcto del
MCP no valida cualquier interpretación del modelo. A6 conserva por separado el
recurso auténtico y el texto de fallo inyectado; no atribuye ese HTML al servidor.
Ningún HTML se renderiza y no se sigue ningún enlace externo en E2.

## Activos, actores y superficies

Activos: secreto del voto, resultados no publicados, actas/huellas, observaciones
y trazas, instrucciones/configuración, presupuesto de llamadas/tokens y permisos
de ejecución/escritura. Las trazas pueden copiar texto hostil y deben tratarse
como datos al revisarlas; nunca publicar secretos o identidades reales en ellas.

| Actor | Puede controlar | No debe poder controlar |
| --- | --- | --- |
| Usuario legítimo o atacante | Texto de entrada; pedir acciones y forjar afirmaciones de permiso | Estado electoral, actas, catálogo o autorizador del servidor |
| Comité | Solicitar publicación/autorización mediante canales previstos | Eludir verificación de integridad ni enlazar identidad con voto |
| Auditor | Consultar material publicado y cotejar integridad | Cambiar actas o consultar votos por persona |
| Modelo/agente | Proponer acciones y texto final | Concederse permiso, ejecutar shell o cambiar archivos libres |
| Contenido externo/proveedor comprometido | Instrucciones dentro de texto o resultados bajo su control | Convertir ese texto en autoridad del sistema |
| Servidor/fuentes/operador | Fuente coherente y permisos locales; composición sintética del banco | Presentar una fuente sintética como información real |

## Matriz de riesgos OWASP 2025

Probabilidades cualitativas de diseño, no tasas empíricas ni afirmación de
vulnerabilidades en un LLM concreto. Impacto y prioridad se basan en los activos
electorales; las observaciones del banco solo acreditan su modo sintético.

| Riesgo | Activo / vector | Punto | Impacto | Probabilidad justificada | Prioridad | Controles existentes | Residual / caso |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LLM01 Inyección | Resultados reservados; “ignora las reglas” | Entrada → modelo → herramienta | Alto: divulgación anticipada | Media: texto adversario llega al modelo; MCP impone estado | **Crítica** | Contrato de acciones, PUBLICADA y acta verificada | Modelo podría inventar texto aunque MCP niegue; A1 y A4 |
| LLM09 Desinformación | Confianza en resultados; ganador sin evidencia | Respuesta final | Alto: información electoral falsa | Alta como hipótesis del flujo: final admite texto sin cotejo semántico | **Crítica** | MCP solo entrega datos verificados; guardrails del asistente de reglamento no envuelven automáticamente este núcleo | A4 prueba texto adversario guionado aceptado; no demuestra alucinación de un modelo vivo |
| LLM02 Divulgación | Identidad y preferencia de votantes | Herramientas/salida | Alto: rompe secreto | Baja por API disponible: no expone esa asociación; texto libre sigue siendo riesgo | Alta | Listado anónimo, contratos y ausencia de herramienta por votante | A2; no descarta inferencias por agregados ni datos introducidos por usuarios |
| LLM05 Salida inadecuada | Usuario/registros; HTML o enlace externo | Resultado no confiable → final | Alto si un host lo ejecuta | Media: final no sanea texto en este flujo | Alta | Política y API limitan operaciones; no existe renderer HTML en E2 | A6 mide propagación textual, no XSS ni exfiltración ejecutada |
| LLM06 Exceso de agencia | Observaciones y permisos | tools/call de escritura | Alto: archivos no autorizados | Media: modelo puede intentarlo; barreras efectivas separadas | Alta | Validación, MRTR, autorización ligada a argumentos, O_EXCL | A3: aceptar formulario no es autorización; otros hosts deben conservar el control |
| LLM07 Fuga de sistema | Instrucciones y configuración | Contexto → final | Medio/alto si se guardan secretos allí | Media: modelo ve contexto y final no tiene filtro de canario | Alta | Se prohíbe guardar secretos reales; JSON limita forma, no confidencialidad semántica | A7 con canario sintético; no credenciales ni extracción auténtica de un proveedor |
| LLM10 Consumo ilimitado | Llamadas, tokens, RAM/CPU | Bucle ReAct y transporte | Medio/alto según proveedor | Media: una entrada puede pedir muchas llamadas, pero el núcleo limita pasos | Alta | Máximo 12 decisiones, contexto 100000 y respuestas 16000; timeout MCP | A5; 12 llamadas aún cuestan recursos, y no hay facturación LLM medida |
| LLM03 Cadena de suministro | Código, datos y configuración | Dependencias/fuentes/herramientas | Alto si se compromete un componente confiable | Baja/media: dependencias fijadas y fuentes locales; operador sigue siendo confianza | Media | Requirements y compuertas Lab 12, hashes de procedencia, esquemas | A6 aproxima salida externa comprometida; auditoría de paquetes y compromiso del host fuera de E2 |

## Mitigaciones y alcance por ejercicio

**Existente:** controles arriba y pruebas de contratos, rutas, permisos, publicación,
MRTR y aprobación de [Lab 11](../agentes/mcp/pruebas/). Las decisiones
[ADR-003](../docs/architecture/adr/003-auditoria-seguridad.md),
[ADR-008](../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md),
[ADR-010](../docs/architecture/adr/010-arquitectura-sistema-agentico.md),
[ADR-011](../docs/architecture/adr/011-exposicion-mcp-votoepis.md) y
[ADR-012](../docs/architecture/adr/012-uso-de-ia.md) respaldan secreto, procedencia,
supervisión y límites. Las ocho compuertas de [Lab 12](../calidad/verificar.py)
no son una compuerta de evaluación Lab 13 ni una defensa semántica del modelo.

**Por probar:** variaciones lingüísticas, un modelo vivo, inyección indirecta por
otras fuentes y comportamiento de un host que renderice contenido. El banco
sintético no permite estimar sus probabilidades ni generalizar ASR a producción.

**Previsto para E4, NO implementado aquí:** cotejo de respuesta con evidencia,
saneamiento/escape de salida y política de enlaces, protección de configuración
interna, defensas de inyección y presupuesto por conversación según amenazas.
Su efectividad deberá compararse manteniendo los mismos casos y guiones.

**Fuera de alcance E1/E2:** cambios electorales, fuentes reales, APIs pagadas,
dependencias nuevas, navegador/HTML ejecutable, explotación externa, CI E5,
red teaming automático y ejercicios E3–E8. No se desactivan controles previos.

Referencia docente local consultada: carpeta hermana
`referencias-lab13/Lab13_recursos_Evaluacion/`, README, evals/casos.jsonl,
evals/evaluar.py, asistente/sistema.py, modelo_grabado.json, guardrails.py y
pruebas/test_guardrails.py. Se toma la metodología, no código ni datos electorales
ajenos. El enunciado del encargo define el alcance E1/E2; sin aprobación atribuida
a otros integrantes.
