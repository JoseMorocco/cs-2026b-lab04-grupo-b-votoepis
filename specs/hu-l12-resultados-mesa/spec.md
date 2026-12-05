# HU-L12-01 — Publicar resultados parciales por mesa

**Borrador asistido por IA — pendiente de revisión del equipo.** E2 documental;
ninguna capacidad nueva se considera implementada. Las decisiones P1–P6 requieren
aprobación antes de convertir estos escenarios en pruebas de E3.

**Historia:** Como integrante autorizado del comité electoral, quiero publicar
el desglose de los resultados verificados de una elección por mesa, para que
estudiantes y auditores puedan consultarlo sin comprometer el secreto del voto.

## Problema, objetivo y estado real

El prototipo conserva elecciones, candidatos, votos anónimos y participaciones,
pero no dispone de MesaElectoral, asociación anónima voto–mesa, resultados por
mesa ni repositorio o servicio específico de publicación por mesa. No se puede
reconstruir esa asociación desde el orden de los votos o desde estudiantes.
El objetivo nuevo es ofrecer una proyección auditable por mesa, no habilitar
resultados anticipados. RF-05 y las historias del Lab 09 cubren publicación
electoral; esta historia por mesa procede del enunciado Lab 12, caso 5.

## Actores, permisos y precondiciones

- Comité: solicita crear la publicación; requiere autorización confiable ligada
  a elección, mesa y contenido exacto. El mecanismo real de identidad está pendiente.
- Estudiante/auditor: consulta exclusivamente una proyección ya publicada.
- Adaptador confiable: aporta vista electoral coherente, acta global publicada
  verificable y procedencia verificable del desglose. No acepta totales del cliente.

Antes de divulgar cualquier total, la elección debe estar PUBLICADA y su acta
publicada debe superar verificación. La transición previa ESCRUTADA → PUBLICADA
conserva la exigencia de acta firmada y totales verificados de estados.py. Esta
historia NO vuelve a ejecutar esa transición ni acepta sus booleanos como prueba
de autorización de publicación por mesa. Si falta fuente o garantía, se deniega.

## Reglas existentes y decisiones propuestas

**R1 — Publicación y confidencialidad existentes.** Solo PUBLICADA y acta
publicada verificada; en fases anteriores no entregar totales, candidatos,
porcentajes ni estimaciones. Se mantiene el contrato MCP sin añadir herramientas.
“Parcial” significa aquí **desglose por mesa de una elección ya publicada**,
incluido un subconjunto de mesas, nunca avance durante votación o escrutinio.

**R2 — Integridad existente.** Mantener separación identidad–voto, unicidad de
emisión y atomicidad. El SHA-256 global no demuestra por sí solo la asignación
a una mesa. Para el nuevo desglose se propone, como parte de P5, procedencia
propia comprobable y conciliación con el conjunto completo de mesas de la fuente
autorizada, incluyendo que cada
voto anónimo pertenezca a una sola mesa. No sumar arbitrariamente datos del cliente
ni deducir, repartir o estimar resultados de mesas a partir de los totales generales.

Las siguientes son **propuestas nuevas**, no reglas oficiales deducidas de ADR:

- **P1 Identificación:** mesa acotada a una elección UUID; código ASCII conforme
  a `^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$`. Clave `(eleccion_id, codigo.casefold())`.
  No recortar espacios ni transliterar Unicode. Conservar ceros iniciales y
  guiones: MESA-A01 difiere de MESA-A1. Mayúsculas/minúsculas son alias de una
  sola mesa, no dos mesas registrables. Un alta conflictiva se rechaza sin
  fusionar entidades; el mismo código sí puede existir en otra elección.
- **P2 Cero:** una mesa registrada con fuente completa y verificada sin votos
  tiene total 0 y mapa de conteos vacío; ausencia de datos no equivale a cero.
  No generar votos ni introducir entradas ficticias para completar el mapa.
- **P3 Autoridad:** autorización externa inyectada y denegación por defecto;
  ningún `aprobado=true` o token suministrado por el solicitante acredita permiso.
- **P4 Repetición:** misma clave y mismo contenido verificado devuelve la
  publicación original sin duplicar ni cambiar su identificador. Cada solicitud
  de publicación, aun repetida, requiere autorización. Un contenido diferente
  se rechaza sin sustituir lo publicado. La comprobación y creación serán atómicas.
  Comparar el contenido normalizado (elección, mesa, total, conteos ordenados y
  referencias de evidencia), no la capitalización de entrada ni metadatos nuevos
  generados durante el intento. Una repetición conserva íntegro el registro original.
- **P5 Datos:** consumir agregados anónimos por mesa de una fuente explícita;
  para el incremento TDD, solo fixtures sintéticas y adaptador en memoria. No
  cambiar la emisión de voto para añadir una mesa ni inventar una asignación real.
- **P6 Privacidad:** no devolver listados individuales ni identidades. Los
  conteos pequeños pueden permitir inferencias; el equipo debe validar si la
  publicación por mesa necesita umbrales adicionales antes de cualquier uso real.
  No se propone inventar un umbral en este laboratorio.

## Entradas, salidas y errores propuestos

Operaciones de aplicación futuras: publicar un desglose y consultar uno publicado.
No son endpoints ni métodos existentes. Entrada pública: `eleccion_id` UUID
canónica y `codigo_mesa` según P1. La autorización y fuente se inyectan por un
canal confiable, fuera de esos argumentos. No admitir rutas ni totales del cliente.

Salida exitosa propuesta: identificador inmutable de publicación, elección,
código canónico, estado PUBLICADA, total entero >=0, conteos de candidatos UUID
de la elección (enteros estrictos >=0) y referencia verificable al acta global y
a la evidencia del desglose. Ordenar candidatos por UUID; suma igual al total.
No confundir la huella del acta global con una huella por mesa; formato final
de la evidencia y generación del identificador requieren revisión en P5.

Validar sintaxis primero, luego fuente/estado/acta; en publicación comprobar
autorización antes de resolver mesas o devolver datos. Después, existencia e
integridad y finalmente lectura/creación atómica. Ningún error devuelve conteos
ni cambia estado, registros o actas. Las consultas no requieren permiso de
escritura, pero sí todas las garantías de publicación.

| Condición | Resultado verificable propuesto |
| --- | --- |
| UUID/código mal formado, espacios, Unicode no permitido | ENTRADA_INVALIDA |
| Elección desconocida / fuente ausente | ELECCION_NO_ENCONTRADA / FUENTE_NO_DISPONIBLE |
| Elección anterior a PUBLICADA | RESULTADOS_NO_PUBLICADOS |
| Acta publicada ausente / inválida o desglose no verificable | ACTA_NO_DISPONIBLE / DATOS_INCONSISTENTES |
| Sin permiso confiable de publicación | APROBACION_REQUERIDA |
| Mesa válida sintácticamente pero no registrada | MESA_NO_ENCONTRADA |
| Mesa existente sin publicación propia (consulta) | MESA_NO_PUBLICADA |
| Intento de sustituir contenido publicado | CONFLICTO_PUBLICACION |

Los códigos nuevos son contrato propuesto de aplicación, no ampliación de los
errores MCP. Los códigos compartidos conservan su significado, no garantizan
que ya exista el nuevo flujo.

## Criterios Gherkin propuestos para E3

Todos los datos son sintéticos. Las fuentes de mesas y de publicación mencionadas
son incorporaciones previstas en [plan.md](plan.md), no infraestructura existente.

```gherkin
# language: es
Característica: Desglose publicado por mesa sin anticipar resultados

  Escenario: S1 — Publicación autorizada y consulta exitosa
    Dado una elección PUBLICADA con acta global publicada verificada
    Y la mesa MESA-A01 registrada con desglose verificado de 2 votos para A y 1 para B
    Y autorización confiable para publicar exactamente ese contenido
    Cuando el comité publica el desglose de MESA-A01 y el auditor lo consulta
    Entonces se conserva una publicación con total 3 y conteos A=2 y B=1
    Y su referencia al acta y a la evidencia por mesa es comprobable
    Y no se devuelven identidades ni listados de votos individuales

  Escenario: S2 — Mesa registrada con cero votos
    Dado una elección PUBLICADA con acta verificada y mesa MESA-CERO registrada
    Y una fuente completa verificada acredita que esa mesa tiene cero votos
    Y autorización confiable para ese desglose
    Cuando el comité publica MESA-CERO
    Entonces el total es 0 y los conteos son un mapa vacío
    Y se crea una publicación sin agregar votos a ningún almacén

  Escenario: S3 — Mayúsculas y minúsculas identifican la misma mesa
    Dado una elección PUBLICADA con acta verificada y una única mesa MESA-A01
    Y un desglose ya publicado para esa mesa
    Cuando se consulta mesa-a01 y MESA-A01
    Entonces ambas consultas devuelven el mismo identificador y contenido
    Cuando se intenta registrar otra mesa mesa-a01 en esa elección
    Entonces se rechaza por colisión
    Y el catálogo y las publicaciones conservan una sola mesa y un solo desglose

  Esquema del escenario: S4 — No divulgar antes de la publicación global
    Dado una elección en estado <estado> aunque haya agregados internos
    Cuando se intenta publicar o consultar el desglose de MESA-A01
    Entonces se devuelve RESULTADOS_NO_PUBLICADOS sin totales ni candidatos
    Y no se crean publicaciones ni se cambia el estado de la elección
    Ejemplos:
      | estado      |
      | CONFIGURADA |
      | ABIERTA     |
      | CERRADA     |
      | ESCRUTADA   |

  Escenario: S5 — Mesa desconocida e identificador inválido
    Dado una elección PUBLICADA con acta verificada y sin mesa MESA-Z99
    Cuando se consulta MESA-Z99
    Entonces se obtiene MESA_NO_ENCONTRADA sin modificar registros
    Cuando se consulta un código con espacios o un UUID no canónico
    Entonces se obtiene ENTRADA_INVALIDA sin modificar registros

  Escenario: S6 — Desglose inconsistente
    Dado una elección PUBLICADA con acta global verificada y mesa registrada
    Y un desglose cuya suma no coincide con su total declarado
    Y autorización confiable para solicitar la publicación
    Cuando se intenta publicar el desglose
    Entonces se obtiene DATOS_INCONSISTENTES y no se crea publicación
    Y no se exponen totales de ese desglose

  Escenario: S7 — Repetición autorizada sin duplicados y alteración rechazada
    Dado una elección PUBLICADA con acta y evidencia del desglose verificadas
    Y un desglose publicado de MESA-A01 con identificador P y total 3
    Y autorización confiable para cada solicitud de publicación
    Cuando se repite la publicación del mismo contenido usando mesa-a01
    Entonces se devuelve P y sigue existiendo un único registro sin modificaciones
    Cuando se intenta sustituirlo por otro contenido distinto aunque sea verificable
    Entonces se devuelve CONFLICTO_PUBLICACION y el contenido de P permanece intacto

  Escenario: S8 — La aceptación del solicitante no otorga permisos
    Dado una elección PUBLICADA con acta verificada y mesa con desglose válido
    Y ausencia de un autorizador confiable
    Cuando el solicitante declara su aprobación y solicita publicar por el contrato permitido
    Entonces se devuelve APROBACION_REQUERIDA sin crear registros ni devolver conteos

  Escenario: S9 — Integridad del acta y procedencia del desglose
    Dado una elección PUBLICADA y una mesa registrada
    Y autorización confiable para las solicitudes de publicación del escenario
    Cuando se consulta o publica sin acta disponible
    Entonces se devuelve ACTA_NO_DISPONIBLE sin totales ni escritura
    Cuando existe acta pero su huella o la procedencia del desglose no se verifica
    Entonces se devuelve DATOS_INCONSISTENTES sin totales ni escritura

  Escenario: S10 — Mesa existente sin desglose publicado
    Dado una elección PUBLICADA con acta verificada y mesa MESA-A02 registrada
    Y ningún desglose publicado para esa mesa
    Cuando se consulta MESA-A02
    Entonces se devuelve MESA_NO_PUBLICADA y no un resultado de cero votos
```

## INVEST y división

| Criterio | Evaluación crítica |
| --- | --- |
| Independiente | Parcial: depende de publicación global y de una fuente de mesas inexistente. |
| Negociable | Sí: P1–P6 son propuestas explícitas, no acuerdos del equipo. |
| Valiosa | Sí: permite auditar el desglose sin adelantar resultados; valor por validar con usuarios. |
| Estimable | Parcial: el prototipo en memoria es acotable; procedencia real y privacidad no tienen estimación fiable todavía. |
| Pequeña | No como producto completo: modelo, asignación, autorización y evidencia real exceden una única sesión TDD. |
| Verificable | Sí para el incremento sintético con escenarios observables; uso real bloqueado por decisiones pendientes. |

Incremento mínimo propuesto para E3: registro de mesas sintéticas, consulta y
publicación inmutable de agregados de una fuente sintética confiable inyectada,
solo tras PUBLICADA y verificación de acta, sin modificar emisión de votos.
Separar después la captura real de pertenencia a mesa y su evidencia auditable,
la autorización de producción y la publicación pública por interfaz. No llamar
“historia completa en producción” al incremento de laboratorio.

## Fuera de alcance

Publicación anticipada; emisión/padrón por mesa; cambios en estados o ServicioVotacion;
asociar estudiantes con candidatos; BD, migraciones o infraestructura productiva;
UI/HTTP/MCP nuevos; recuentos electorales distintos; edición/borrado de actas o
publicaciones; nuevas dependencias; registro de datos personales; E3–E8 en E2.

## Pendientes y trazabilidad

Equipo: validar P1–P6, actor autorizado y canal confiable; decidir evidencia del
desglose, garantías de partición completa y conciliación, política de conteos
pequeños, retención y rectificación mediante versión futura independiente. Hasta
entonces, los escenarios son candidatos para TDD, no requisitos oficiales aprobados.

Fuentes reales: [dominio y estados](../../src/votacion/estados.py),
[servicio vigente](../../src/votacion/servicio.py),
[almacén sin mesas](../../src/votacion/externos.py),
[backlog Lab 09](../../docs/product-backlog-lab09.md),
[contrato MCP](../../agentes/mcp/diseno/catalogo-mcp.md),
[fuentes MCP](../../agentes/mcp/servidor_mcp/fuentes.py),
[auditoría](../../fitness/simular_auditoria.py).
R1/R2 se fundamentan en ADR-003/008/011; secreto, unicidad y atomicidad en
ADR-006/007. Los enlaces y limitaciones de esas fuentes se detallan en el plan.
