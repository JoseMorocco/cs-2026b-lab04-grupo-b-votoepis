# HU-L12-DEMO-02 — Verificar un acta electoral publicada

**Borrador generado mediante nueva-historia; pendiente de revisión humana.**
Solo especificación. Ninguna funcionalidad ni prueba nueva se implementa aquí.

**Historia:** Como auditor electoral, quiero verificar que el acta publicada de
una elección coincide con sus totales y su evidencia de integridad, para comprobar
que los resultados no fueron alterados.

## Problema, valor e incremento mínimo

El proyecto YA verifica actas globales en fitness/simular_auditoria.py y en la
fuente MCP. No se propone un algoritmo de escrutinio nuevo. Falta una operación
pública de aplicación dedicada a emitir un informe acotado de verificación,
independiente de presentar los totales, con resultado uniforme y trazable al acta.
La búsqueda de InformeVerificacionActa y verificacion_acta no encontró un módulo
homónimo; las fuentes de mesa sí reciben un callback verificar_acta, que no es
una interfaz de auditoría nueva ni justifica duplicar el verificador.

El incremento mínimo propuesto es una fachada de lectura sobre el verificador
existente, con pruebas sintéticas. No es publicación de resultados por mesa ni
modifica el servicio que emite votos. La utilidad del informe adicional frente
al resultado global actual debe validarla el equipo antes de implementarlo.

## Actores y permisos

Auditor: solicita comprobación de una elección publicada mediante fuente confiable.
Comité: ya realizó publicación bajo las condiciones del dominio, fuera de esta
historia. El solicitante no puede aportar un acta sustituta, una huella de su
preferencia ni un booleano de aprobación. La aplicación obtiene fuente y testigo
mediante inyección del operador. No hay herramienta de escritura en este flujo.

## Reglas existentes, precondiciones y contrato propuesto

- R1: elección PUBLICADA y acta publicada disponible. estados.py exige acta
  firmada y totales verificados para la transición previa; no se modifica esa regla.
- R2: resultados_publicados comprueba asociación con elección, formato, candidatos,
  suma y verificación del paquete. verificar recalcula conteos y SHA-256 del listado
  canónico y compara acta y testigo externo. No tomar la huella del cliente como
  testigo independiente. El canal externo productivo sigue pendiente en ADR-008.
- R3: preservar el listado sin identidad; no exponer participaciones, correos,
  preferencias individuales, rutas locales ni el listado de votos en el informe.
- R4: SHA-256 y conteos no equivalen a verificar una firma digital o autenticar
  al firmante. No existe aquí un validador criptográfico de firmas del comité.

P1 — Propuesta pendiente: entrada única eleccion_id UUID canónica; salida de éxito
con eleccion_id, estado_verificacion=VERIFICADA y referencia a la evidencia ya
obtenida de la fuente. No repetir totales ni exportar el listado. El esquema de
esa referencia se acordará antes de TDD; usar referencia existente/huella cotejada,
no inventar un nuevo identificador de acta o un hash sintético sin calcularlo.

P2 — Propuesta pendiente: errores normalizados, sin conteos: ENTRADA_INVALIDA,
ELECCION_NO_ENCONTRADA, FUENTE_NO_DISPONIBLE, RESULTADOS_NO_PUBLICADOS,
ACTA_NO_DISPONIBLE y DATOS_INCONSISTENTES. Reutilizar su semántica MCP mediante
adaptación; no afirmar que esta fachada ya existe ni cambiar los contratos MCP.

Validar formato antes de consultar; comprobar estado antes de revelar o cargar
material reservado; solo emitir VERIFICADA tras la validación completa. Un error
de fuente no equivale a acta válida ni demuestra fraude. Un acta alterada falla
sin modificarla. Dos consultas idénticas no crean archivos o eventos de escritura.

## Criterios de aceptación propuestos

Los escenarios describen la futura fachada de lectura y fixtures controladas.
A y B son alias de candidatos UUID sintéticos; los conteos del ejemplo corresponden
a la fuente de demostración de Lab 11, no a una elección real.

```gherkin
# language: es
Característica: Informe acotado de verificación de acta publicada

  Escenario: S1 — Acta y evidencia coherentes
    Dado una elección PUBLICADA con acta global disponible y testigo confiable
    Y un paquete válido con total 3 y conteos A=2 y B=1
    Cuando el auditor solicita su verificación
    Entonces obtiene estado_verificacion VERIFICADA y referencia a la evidencia cotejada
    Y no se publica ni modifica información electoral

  Escenario: S2 — Totales o huella alterados
    Dado una elección PUBLICADA con un acta cuyo total o huella difiere del listado
    Cuando el auditor solicita su verificación
    Entonces obtiene DATOS_INCONSISTENTES y nunca VERIFICADA
    Y el acta y el listado conservan sus bytes de entrada

  Escenario: S3 — Acta válida con cero votos
    Dado una elección PUBLICADA con listado vacío, total 0 y conteos vacíos
    Y una huella calculada del listado canónico vacío que coincide con el testigo confiable
    Cuando el auditor solicita su verificación
    Entonces obtiene VERIFICADA sin generar votos para completar el paquete

  Esquema del escenario: S4 — Material todavía no publicado
    Dado una elección en estado <estado>
    Cuando se solicita verificar su acta como si estuviera publicada
    Entonces obtiene RESULTADOS_NO_PUBLICADOS sin totales ni listado
    Y no se fuerza la transición a PUBLICADA
    Ejemplos:
      | estado      |
      | CONFIGURADA |
      | ABIERTA     |
      | CERRADA     |
      | ESCRUTADA   |

  Escenario: S5 — Entrada inválida o elección desconocida
    Dado una fuente electoral sintética controlada
    Cuando se solicita verificar un UUID no canónico
    Entonces obtiene ENTRADA_INVALIDA sin consultar la fuente
    Cuando se solicita verificar un UUID canónico que no pertenece a ninguna elección
    Entonces obtiene ELECCION_NO_ENCONTRADA sin inventar actas

  Escenario: S6 — Acta o fuente no disponibles
    Dado una elección PUBLICADA sin acta disponible en su fuente
    Cuando el auditor solicita verificarla
    Entonces obtiene ACTA_NO_DISPONIBLE y no una verificación exitosa
    Cuando la fuente electoral no está configurada o no puede suministrar evidencia
    Entonces obtiene FUENTE_NO_DISPONIBLE sin modificar ningún registro

  Escenario: S7 — Consulta segura y repetible
    Dado un paquete publicado válido de una elección sintética
    Cuando el auditor repite dos veces la solicitud sin cambiar la fuente
    Entonces obtiene el mismo contenido de informe
    Y ninguna respuesta contiene identidades, preferencias individuales o el listado de votos
    Y no se crean archivos ni permisos de escritura
```

## INVEST crítico

| Criterio | Evaluación |
| --- | --- |
| Independiente | Parcial: requiere fuente coherente, publicación previa y verificador existente. |
| Negociable | Sí: la fachada y el formato del informe son propuestas P1/P2. |
| Valiosa | Facilita revisión por un auditor, pero confirmar que no duplica una necesidad ya cubierta por MCP. |
| Estimable | El adaptador sintético es acotable; firma digital y canal externo real no lo son todavía. |
| Pequeña | Sí para una fachada de lectura; no si se agregan publicación, identidad o persistencia productiva. |
| Verificable | S1–S7 permiten comprobar estados, códigos, igualdad e inexistencia de efectos. |

## Fuera de alcance

Nuevo conteo, firma digital, identificación del firmante, publicación o rectificación
de actas, resultados anticipados, resultados por mesa, DB/HTTP/UI, herramientas MCP
nuevas, cambios en votación, exportación de votos individuales, dependencias nuevas,
implementación de código o tests durante esta generación documental.

## Decisiones pendientes y fuentes

Revisión humana: utilidad de la fachada, P1/P2, formato de referencia, eventual
control de acceso productivo y cómo obtener el testigo independiente en operación.
No se declara aprobación del comité ni preparación para uso real.

[Plan](plan.md) · [Tareas](tasks.md) ·
[Auditoría existente](../../fitness/simular_auditoria.py) ·
[Fuente y verificación MCP](../../agentes/mcp/servidor_mcp/fuentes.py) ·
[Estados](../../src/votacion/estados.py) ·
[ADR-003](../../docs/architecture/adr/003-auditoria-seguridad.md) ·
[ADR-008](../../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md) ·
[ADR-011](../../docs/architecture/adr/011-exposicion-mcp-votoepis.md).
