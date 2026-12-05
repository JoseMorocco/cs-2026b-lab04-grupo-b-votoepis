# Plan técnico HU-L12-01

**Propuesta pendiente de revisión humana.** Contrato: [spec.md](spec.md), P1–P6.
Este documento no implementa las estructuras mencionadas como nuevas.

## Base real y límites

| Reutilización | Fuente existente | Límite comprobado |
| --- | --- | --- |
| Eleccion, EstadoEleccion y UUID | [dominio.py](../../src/votacion/dominio.py) | No hay MesaElectoral. ServicioVotacion en ese archivo es un esqueleto; la implementación vigente está en servicio.py. |
| Estados y precondiciones | [estados.py](../../src/votacion/estados.py) | Escrutinio autorizado desde CERRADA; publicación global desde ESCRUTADA con acta y totales verificados. No crear transiciones por mesa. |
| Emisión, estrategias y adaptadores | [servicio.py](../../src/votacion/servicio.py), [elegibilidad.py](../../src/votacion/elegibilidad.py) | No reescribirlos ni reutilizar antes/ como código vigente. |
| Participación y votos separados | [externos.py](../../src/votacion/externos.py) | Votos solo tienen elección y candidato; no inferir mesa desde identidad o posición. |
| Observer de eventos | [eventos.py](../../src/votacion/eventos.py) | No existe evento de publicación de mesa. No publicar payloads con preferencias personales. No se necesita un evento nuevo para el incremento mínimo. |
| Verificación de acta global | [fuentes MCP](../../agentes/mcp/servidor_mcp/fuentes.py) y [auditoría](../../fitness/simular_auditoria.py) | FuenteElectoral/VistaElectoral, resultados_publicados y verificar ya comprueban el paquete; no validan pertenencia por mesa. |
| Contratos estrictos | [contratos MCP](../../agentes/mcp/servidor_mcp/contratos.py) | Reutilizar validación UUID/semántica mediante frontera adaptadora; no ampliar sus modelos para aceptar mesa ni modificar herramientas MCP. |

`resumen()` agrupa un listado que ya le fue entregado; no descubre mesas.
`generar_votos()` rechaza cantidad cero y `preparar_paquete()` fija elección 1:
no usarlos para fabricar datos reales ni equivalencias enteros–UUID. Para cero,
una fixture explícita puede usar listado vacío y `canonico()`/`verificar()` con
identificadores sintéticos coherentes; la huella se calcula, no se inventa.
La fuente pública normal sigue sin configurar; no se presenta como BD operativa.

## Incremento mínimo y módulos previstos, todos NUEVOS

1. `src/votacion/mesas.py`: representación inmutable mínima de mesa asociada a
   elección UUID y código canónico; validar ASCII antes de casefold. Registro
   por clave compuesta y rechazo de colisiones, sin fusión ni normalización Unicode.
2. `src/votacion/resultados_mesa.py`: servicio de aplicación para publicar y
   consultar proyecciones, contratos mínimos de agregados inmutables y errores
   de spec. Dominio valida códigos, enteros y sumas; servicio coordina garantías
   de publicación, autorización y repositorio, sin tocar ServicioVotacion.
3. `src/votacion/fuentes_mesa.py`: puertos simples y adaptadores en memoria de
   mesas, agregados y publicaciones; puente de lectura a FuenteElectoral y a
   resultados_publicados existentes. La dependencia hacia MCP debe quedar en
   ese adaptador, no en la entidad de mesa; revisar fitness de capas antes de
   adoptarla. Si resulta incompatible, inyectar la función de verificación desde
   la composición de pruebas, sin copiar su algoritmo ni alterar fitness.
4. `tests/test_resultados_mesa.py` y `tests/test_mesas.py`: futuros tests unitarios
   y de aceptación. Se escribirán en E3, no forman parte de esta entrega.

Los nombres son rutas propuestas, no APIs comprometidas como ya existentes.
No se necesita un repositorio SQL ni una dependencia nueva. Puertos previstos:
fuente coherente por elección, catálogo de mesas, evidencia del desglose,
autorizador confiable y almacenamiento de publicaciones. Una misma implementación
en memoria puede satisfacer varios puertos para evitar sobreingeniería.

## Datos y secuencia prevista

Composición inyectada: vista electoral global + catálogo y partición sintética
completa por mesa + autorizador de prueba vinculado al contenido + repositorio
en memoria. Nunca usar un `autorizado` del cliente como prueba. Mantener rechazo
por defecto y rechazar campos adicionales o datos personales en los agregados.

Publicar: validar identificadores → obtener vista coherente de elección y acta
global → exigir PUBLICADA y verificar acta → comprobar autorización confiable →
resolver mesa y evidencia del desglose → comprobar sumas, candidatos y procedencia
→ comparar/crear publicación de forma atómica. La autorización podrá evaluar la
evidencia interna exacta sin divulgarla al solicitante. Cualquier fallo carece de
efectos; no avanzar el estado global ni sobrescribir un registro.

Consultar: validar identificadores → vista/estado/acta → mesa registrada →
publicación propia existente → revalidar procedencia e integridad → proyección
pública. No devolver un cero por “no encontrado” o por ausencia de publicación.

La fuente de E3 debe distinguir explícitamente catálogo completo y cero votos de
datos ausentes. Los candidatos con conteo positivo pertenecen a la elección;
se rechazan negativos, booleanos usados como enteros, candidatos ajenos, sumas
inconsistentes y evidencia incompleta. Para total cero se devuelve mapa vacío.

La evidencia por mesa requiere revisión antes de fijar su formato. Para TDD se
usará un adaptador sintético que conoce la partición completa y permite comprobar
sumas por candidato frente al acta global y asignación única de votos sintéticos.
La prueba de que una partición real es auténtica no se sustituye por un hash
recalculado desde datos arbitrarios ni por un campo `verificado=true` del cliente.
No modificar el listado canónico de ADR-008 añadiendo mesa_id: su formato y las
grabaciones existentes permanecen intactos. El dato de partición necesita una
evidencia separada, cuyo canal independiente de producción sigue pendiente.

Una sección crítica del adaptador en memoria protege comprobación y creación:
misma clave y contenido devuelve el registro anterior; contenido distinto da
CONFLICTO_PUBLICACION. Dos solicitudes simultáneas idénticas producen una sola
publicación y comparten identificador. Esto no promete durabilidad ni unicidad
entre procesos o tras reinicios; la futura persistencia necesita su propio control.
La igualdad sigue P4: se compara contenido normalizado y sus referencias de
evidencia, conservando el identificador y todos los datos originales en repeticiones.
Los totales globales sirven para conciliar la fuente por mesa; nunca para inferirla.

## Pruebas, riesgos y orden

Orden: revisión P1–P6 → T1 rojo real → T2 códigos/catálogo → T3 agregados/cero →
T4 autorización/publicación → T5 repetición/atomicidad → T6 integración/regresión.
Ver detalle y matriz en [tasks.md](tasks.md). Cada implementación mínima seguirá
a su prueba roja, sin adelantar código para evitar el fallo inicial.
T2–T5 prevén un commit por tarea, únicamente con autorización explícita posterior.
T6 permite refactorizar después de obtener verde, si existe una mejora concreta
justificada y las pruebas demuestran conservación del comportamiento.

Unitarias: códigos y colisiones por elección; no colapsar MESA-A01/MESA-A1;
rechazar Unicode/espacios; cero frente a inexistencia; enteros, sumas y candidatos.
Aceptación: S1–S10 con fixtures sintéticas; estado y acta ausentes/alterados,
sin permisos, duplicado, modificación y lectura sin datos reservados. Añadir
concurrencia determinista del adaptador y comprobar instantáneas antes/después
de rechazos. Reutilizar regresiones de estados, integridad y generador de criterios.

Riesgos: fuente real de mesas ausente (no inventarla); acoplamiento a adaptadores
MCP (composición inyectada y fitness); vista obsoleta/TOCTOU (misma versión/bloqueo
compartido entre lectores y escritores); inferencias por conteos pequeños (P6);
fragmentación demasiado grande (limitar al incremento sintético); garantías de
memoria confundidas con SQL (documentar explícitamente la diferencia).

Compuertas futuras: `python calidad/verificar.py`, pytest específico y general.
No editar las compuertas E1. La línea base ya falla Ruff y Radon histórico; conservar
sus diagnósticos y distinguir nuevas regresiones. No prometer siete verdes ni
bajar el 85%/grado B para integrar el cambio.

## Decisiones arquitectónicas

- [ADR-003](../../docs/architecture/adr/003-auditoria-seguridad.md): acta y trazabilidad auditables.
- [ADR-006](../../docs/architecture/adr/006-unicidad-transaccional-integridad.md): unicidad de emisión; no afirma que exista unicidad de publicación por mesa.
- [Archivo ADR-007](../../docs/architecture/adr/007-atomicidad-rollback-conservacion.md): el contenido repite el título ADR-006; se registra la inconsistencia histórica sin corregirla ni atribuirle una decisión nueva.
- [ADR-008](../../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md): formato anónimo y testigo de huella externa; canal real pendiente.
- [ADR-011](../../docs/architecture/adr/011-exposicion-mcp-votoepis.md): consultas acotadas sin resultados previos a publicación; no modificar su catálogo.

No crear un ADR nuevo ni decisiones productivas en E2. No usar fuentes históricas
como autorización para ampliar reglas electorales o exponer resultados anticipados.
