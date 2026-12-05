# E2 — Revisión del borrador HU-L12-01

**Borrador generado con asistencia de IA; pendiente de revisión del equipo.**
No existe aprobación humana registrada en esta entrega. No se crea un commit:
el commit independiente de E2 requerido por la rúbrica queda pendiente de revisión
y autorización explícita. Base comprobada: `2891f27`, rama `lab12-e1-e2`.

## Solicitud y fuentes

Solicitud aplicada: desarrollar exclusivamente spec/plan/tasks para el caso 5,
«Publicar resultados parciales por mesa», con cero votos, códigos sin distinción
de mayúsculas/minúsculas, Gherkin de éxito/borde/seguridad, INVEST crítico y TDD
posterior; conservar dominio, pruebas, E1, históricos y q. El enunciado entregado
en el chat es la fuente del caso; no se atribuye a una historia histórica Lab 09.

Se leyeron AGENTS, dominio.py, servicio.py, estados.py, eventos.py, externos.py,
elegibilidad.py; pruebas de patrones, estados e integridad y se revisó el inventario
tests; backlog y casos de publicación/acta del Lab 09; ADR-003/006/007/008/011;
fitness/simular_auditoria.py; fuentes, contratos y catálogo MCP; README Lab 12,
evidencia E1 y verificador de calidad. Fuentes enlazadas en
[spec](../../specs/hu-l12-resultados-mesa/spec.md) y
[plan](../../specs/hu-l12-resultados-mesa/plan.md).

La búsqueda de MesaElectoral, mesa_id, mesa_codigo y por_mesa en src, tests y
agentes/mcp no encontró una implementación. AlmacenElectoralSimulado registra
votos con elección/candidato, sin mesa. El ServicioVotacion operativo se encuentra
en servicio.py; el homónimo de dominio.py es un esqueleto. No se confunde el
README arquitectónico con una implementación productiva.

## Ambigüedades detectadas y tratamiento del borrador

| Riesgo de interpretación | Decisión/corrección documental y fundamento |
| --- | --- |
| “Parciales” entendido como resultados anticipados | Se propone desglose de elección ya PUBLICADA; no se cambian estados.py ni restricciones ADR-011/MCP. |
| Inventar mesas desde votos existentes | Se documenta ausencia de modelo, asignación y fuente; nuevo adaptador sintético explícito, no inferencia desde estudiantes u orden. |
| Acta global usada como prueba de mesa | Se exige evidencia separada y conciliación del desglose; SHA-256 global no autentica por sí solo la partición. Formato real pendiente. |
| Normalizar Unicode y fusionar mesas | P1 propone ASCII+casefold por elección; rechazar entradas inválidas y colisiones, sin strip/transliteración. |
| Interpretar datos ausentes como cero | Cero exige mesa registrada y fuente completa verificada; errores distintos para inexistencia y publicación ausente. |
| Repetición cambia datos publicados | P4 propone idempotencia autorizada e inmutabilidad; contenido diferente se rechaza, sin imponer esa regla como ADR ya existente. |
| Booleanos de pruebas presentados como permisos reales | Autorizador externo con denegación por defecto; fixture explícitamente sintética y ninguna autorización por campo del cliente. |
| ADR-007 supuesto como decisión independiente de rollback | El archivo repite el contenido/título ADR-006; se informa sin editarlo. Se respalda atomicidad además con código y tests reales. |

Estas son correcciones de interpretación durante la elaboración, no cambios de
código ni evidencia de una revisión anterior por integrantes del equipo.

## INVEST, tareas y rúbrica

INVEST: valor y verificabilidad del incremento sintético defendibles; independencia
y estimación parciales; historia completa demasiado grande; negociación abierta
en P1–P6. Se propone separar el incremento en memoria de la asignación real de
votos a mesas, evidencia pública, permisos productivos e interfaz. La evaluación
detallada está en spec, sin declarar automáticamente seis criterios satisfechos.

Entregados: historia con actores/valor/precondiciones/contrato y límites;
**10 escenarios** (S4 parametriza cuatro estados); Fuera de alcance; plan con
reutilización y componentes nuevos distinguidos; **6 tareas** con dependencias,
archivos, finalización, pruebas, compuertas y commits solo sugeridos. La matriz
completa S1–S10/T1–T6 está en
[tasks.md](../../specs/hu-l12-resultados-mesa/tasks.md).

Las exigencias documentales de E2 quedan cubiertas. La revisión por el equipo y
el commit independiente todavía no se cumplen y no se presentan como realizados.
No se escribieron pruebas ni funcionalidades de E3. No se ejecutan pruebas de
comportamiento nuevo porque esta entrega solo contiene Markdown; tampoco se
atribuye a E2 un resultado de compuertas heredado de E1.

## Pendientes de validación humana

1. Aprobar interpretación de “parciales” posterior a publicación global y actor.
2. Confirmar alfabeto/normalización, alcance por elección y rechazo de colisiones.
3. Aprobar mapa vacío para cero y diferenciación de datos incompletos.
4. Definir contrato de evidencia por mesa, conciliación completa y garantías de
   procedencia; no hay fuente real que ya lo suministre.
5. Validar idempotencia/inmutabilidad, permiso para repeticiones y límites del
   adaptador en memoria; rectificación futura fuera de esta historia.
6. Evaluar inferencias de mesas pequeñas y canal de autorización de producción.
7. Revisar separación de capas del puente a verificación MCP y aprobar el corte
   sintético antes de convertirlo en tests de E3.

**E2 APROBABLE CON LIMITACIONES DOCUMENTADAS** como borrador trazable para revisión.
No significa aprobación del equipo, aptitud productiva ni permiso para empezar E3.

## Verificaciones ejecutadas

### Revisión final documental antes del commit

Esta revisión técnica del asistente conserva la distinción entre propuestas IA,
reglas existentes y decisiones humanas pendientes. No acredita revisión por un
compañero ni aprobación del comité. Se conservaron PUBLICADA+acta verificada,
cero distinto de inexistencia, ASCII+casefold por elección, denegación por defecto,
publicación inmutable y privacidad de mesas pequeñas sin umbrales inventados.

Ajustes documentales efectuados:

- Explicitar que los totales generales solo permiten conciliación, nunca inferir
  resultados de una mesa; evita atribuir una procedencia inexistente.
- Precisar la igualdad de contenido de P4 para que alias de código y metadatos
  del intento no alteren la publicación original. Sigue siendo una propuesta.
- Completar precondiciones de S7 y S9 para aislar duplicidad e integridad de
  errores de estado o autorización. Añadir la declaración de idioma Gherkin.
- Precisar T1 posterior al commit de E2, ejecución independiente de incrementos
  sin ocultar rojos, un commit autorizado por tarea T2–T5 y refactorización
  justificada en T6 con verde antes y después.

Se mantienen los límites sintéticos/en memoria y los pendientes de evidencia y
autorización productivas. No se añadieron bases de datos, interfaces, integraciones
ni reescritura de ServicioVotacion. Los cambios son exclusivamente documentales;
no se escribieron las pruebas previstas ni código de E3.

Se comprobaron los cuatro Markdown nuevos mediante un script local: UTF-8,
salto final y ausencia de espacios finales; todos los enlaces locales resuelven;
10 identificadores Gherkin únicos con Dado/Cuando/Entonces; seis tareas T1–T6 y
una fila de matriz para cada escenario S1–S10. La revisión semántica distingue
precondiciones globales existentes de contratos por mesa pendientes.

`git diff --check` terminó sin errores. Además se inspeccionaron explícitamente
los archivos sin seguimiento, ya que ese comando no los cubre. `git diff --name-only`
y el índice no muestran cambios de archivos existentes. `git status -sb` muestra
la rama lab12-e1-e2, el documento de revisión y la carpeta nueva de especificación,
además del q preexistente que no fue leído ni modificado. No se ejecutaron E3,
pruebas nuevas ni commits; esta validación es documental, no evidencia de ejecución
de la futura funcionalidad.
