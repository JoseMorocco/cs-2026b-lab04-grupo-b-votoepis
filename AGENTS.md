# Instrucciones para asistentes de VotoEPIS

VotoEPIS es el prototipo universitario de elección digital de delegados EPIS.
El README describe la arquitectura objetivo por capas; no implica que PostgreSQL,
correo o una interfaz web estén desplegados. El código actual usa adaptadores y
almacenes simulados. Trabajar con Python 3.12.

## Mapa y reutilización

- `src/votacion/`: entidades UUID, estados electorales, ServicioVotacion,
  estrategias de elegibilidad, adaptadores, eventos y decoradores. `antes/`
  conserva la versión histórica; no convertirla en implementación vigente.
- `tests/`: pruebas del dominio, patrones, integridad y fitness.
- `fitness/`: verificación de arquitectura, auditoría e integridad.
- `prompts/`: plantillas, renderizadores, contratos y grabaciones del Lab 09.
- `agentes/agente/`: herramientas con sandbox y aprobación; `agentes/mcp/`:
  servidor stdio, adaptadores, contratos y clientes del Lab 11.
- `docs/architecture/adr/`: decisiones existentes, incluida ADR-011 de MCP.
  `docs/lab12/` contiene la documentación del laboratorio; `specs/` sus futuras
  especificaciones. `calidad/` contiene las siete compuertas de E1 y, desde E5,
  la octava de cobertura de ramas.

Reutilizar reglas, puertos, renderizadores y verificadores existentes. No copiar
reglas de AgroConecta ni inventar una base de datos, actas o aprobaciones reales.

## Trabajo por especificación y TDD

Para cada cambio funcional acordado, preparar `specs/<cambio>/spec.md` con
comportamiento y fuentes; `plan.md` con módulos, riesgos y verificaciones;
`tasks.md` con pasos revisables. E1 solo establece el flujo: no crea la historia
de resultados por mesa ni implementa E2. Respetar el ejercicio autorizado.

Para cambios funcionales: escribir una prueba relevante, ejecutar y conservar
el fallo rojo, implementar lo mínimo y verificar verde antes de refactorizar.
No restaurar defectos en el dominio para demostrar rojo: usar sandbox aislado.
Nunca eliminar, debilitar, omitir o marcar xfail una prueba existente solamente
para aprobar. Distinguir fallos nuevos, heredados y de infraestructura.

## Compuertas y evidencia

Desde la raíz: `python calidad/verificar.py`. Alcance predeterminado completo:
`src/votacion/`; pytest sobre `tests/` y `prompts/`. Cobertura de sentencias
solo de ese paquete, mínimo 85%; Ruff E/F/I; Bandit sin supresiones; Radon
máximo B (CC <= 10); dependencias aprobadas y detección de posibles secretos.
Instalar herramientas fijadas con `python -m pip install -r calidad/requirements.txt`.
Las ocho compuertas son obligatorias: cualquier fallo devuelve salida no cero.
La octava (E5) exige cobertura de ramas >=80% en los tres módulos nuevos
(`mesas`, `fuentes_mesa`, `resultados_mesa`), adicional a la cobertura de
sentencias global >=85%; no reducir umbrales ni silenciar fallos.
No bajar umbrales ni excluir archivos problemáticos para obtener verde.

Cambios de agentes/MCP requieren además sus verificadores y pruebas pertinentes.
La suite general es `python -m pytest -q`; el alcance de E1 no la sustituye.
Las grabaciones no acreditan generaciones vivas; resultados locales no acreditan
ejecuciones en GitHub Actions. Informar comandos, alcance, métricas reales,
fallos, limitaciones y archivos modificados. No fabricar evidencias.

## Integridad, privacidad y revisión humana

No cambiar reglas electorales sin especificación y revisión humana: conservar
unicidad del voto, separación de identidad y voto, transiciones válidas,
atomicidad, auditoría y publicación verificada. No divulgar resultados antes
de PUBLICADA ni habilitar escrituras MCP mediante argumentos del modelo.

Prohibidos secretos, datos personales reales y dependencias sin comprobar su
legitimidad y necesidad y sin autorización del encargo. Usar datos sintéticos;
no modificar grabaciones, huellas ni trazas históricas. No leer ni modificar el
elemento local `q`, ni incluirlo en cambios.

Revisar rama y estado antes de editar, conservar cambios ajenos y no trabajar
directamente sobre main. Commits, push, merge y PR requieren autorización
explícita del usuario; una tarea de implementación no la implica. Usar rutas
explícitas al seleccionar archivos, nunca `git add .`. Antes de un commit o PR,
presentar diff, pruebas y evidencia para revisión humana. Conservar los workflows
anteriores y explicar cualquier contradicción de instrucciones antes de actuar.
