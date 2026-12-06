# Plan — HU-L12-DEMO-02

Borrador generado con nueva-historia. Requiere aprobar [spec.md](spec.md), P1/P2.
No se han creado los módulos o pruebas propuestos.

## Reutilización real

| Fuente existente | Reutilización | Límite |
| --- | --- | --- |
| [fitness/simular_auditoria.py](../../fitness/simular_auditoria.py) | canonico, resumen y verificar | No prueba firma digital. preparar_paquete fija elección 1 y generar_votos rechaza cero: no inferir equivalencias UUID ni usar ese generador para el borde vacío. |
| [fuentes.py](../../agentes/mcp/servidor_mcp/fuentes.py) | consultar, resultados_publicados y vista coherente | Ya valida publicación, elección, formato, candidatos y paquete. No duplicar ese algoritmo en la fachada. |
| [contratos.py](../../agentes/mcp/servidor_mcp/contratos.py) | UUID canónica y errores mediante adaptador | No cambiar modelos ni herramientas MCP para esta historia. |
| [estados.py](../../src/votacion/estados.py) | Reglas de publicación previas | No abrir, cerrar, escrutar o publicar como efecto de verificar. |
| [demostracion_e2.py](../../agentes/mcp/cliente/demostracion_e2.py) | Fuente sintética válida, sin acta y con acta alterada | No son datos reales; para cero crear fixture explícita cuyo hash se calcule. |
| [test_fitness.py](../../tests/test_fitness.py) | Regresiones de alteración de votos y acta | No confundir tests existentes con futuros tests de la nueva operación. |

## Incremento técnico mínimo propuesto

Una fachada de aplicación de solo lectura, provisionalmente
`src/votacion/verificacion_acta.py`, recibe una función/puerto de verificación
inyectada y transforma éxito/errores en el informe P1/P2. El dominio no depende
nuevamente de MCP: la composición de prueba enlaza esa función con consultar y
resultados_publicados existentes. No copiar sus validaciones ni modificar el
servicio de votación. El nombre y esquema final requieren revisión humana.

La fuente se configura por el operador. El cliente aporta solo UUID, no paquetes,
firmas, booleanos o hashes. El testigo independiente procede de la fuente confiable;
una huella calculada a partir del material del propio atacante no basta.
La fachada debe conservar los rechazos existentes y no traducir un error a éxito.

No se crea repositorio de actas: ya se consume el adaptador configurado. Para
pruebas, la misma vista coherente liga elección y paquete. Si no se puede garantizar
consistencia, se rechaza la operación; no añadir caches que permitan devolver un
resultado anterior a una alteración o a un cambio de fuente.

## Orden, pruebas futuras y riesgos

T1: contratos rojos de S1–S7; T2: composición y reporte de éxito sin duplicar lógica;
T3: traducción de errores y borde vacío; T4: seguridad, no efectos y regresión.
Los imports de funcionalidades futuras no deben impedir ejecutar tests de pasos
anteriores. No se crean los tests en esta demostración.

Pruebas propuestas en `tests/test_verificacion_acta.py`: fuente válida, corrupción
de voto, total o huella, cero, estados no publicados, ausencia de fuente/acta, UUID
incorrecto y elección desconocida. En fallos y repeticiones comparar instantáneas
de fuente/archivos para probar ausencia de efectos; revisar campos permitidos
para que no salga el listado. Mantener tests previos intactos.

Riesgos: confundir comparación de hash con firma o autenticidad del testigo;
duplicar verificación ya existente; acoplar el dominio al MCP; cambiar datos para
simular éxito; probar solo actas con votos. Mitigar con inyección mínima, referencias
explícitas, fixtures vacías calculadas y regresiones reales. La firma digital y el
canal de evidencia externo productivo quedan fuera del incremento.

Verificaciones posteriores: pytest específico, suite general y las ocho compuertas
existentes, con sus umbrales sin cambios. En esta entrega solo se validan documentos.
No se promete un resultado CI ni ejecución de funcionalidad aún inexistente.

[ADR-008](../../docs/architecture/adr/008-paquete-verificable-auditoria-externa.md)
respalda paquete/testigo; [ADR-011](../../docs/architecture/adr/011-exposicion-mcp-votoepis.md)
respalda publicación restringida; [ADR-012](../../docs/architecture/adr/012-uso-de-ia.md)
exige revisión humana y evidencia. No añadir DB, dependencias, interfaz o un
nuevo flujo de publicación para una operación de lectura.
