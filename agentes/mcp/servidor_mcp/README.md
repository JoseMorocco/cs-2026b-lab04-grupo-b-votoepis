# E2 — Servidor MCP de VotoEPIS

Implementación del [catálogo E1](../diseno/catalogo-mcp.md) con SDK oficial `mcp==2.3.0`, Python 3.12 y transporte stdio. Expone tres herramientas, dos recursos fijos, la plantilla de recurso ADR y el prompt de criterios v3. No utiliza AgroConecta como fuente de datos.

## Ejecución

Desde la raíz del repositorio en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r agentes/mcp/requirements.txt
.\.venv\Scripts\python.exe -m pip show mcp
.\.venv\Scripts\python.exe -m agentes.mcp.servidor_mcp.votoepis_mcp
```

También es válido ejecutar directamente `agentes/mcp/servidor_mcp/votoepis_mcp.py` con ese intérprete. El último comando espera solicitudes MCP por stdin y emite JSON-RPC por stdout. Los errores de recursos se registran en stderr mediante el SDK.

El arranque normal usa `FuenteNoConfigurada`: las consultas de elecciones devuelven `FUENTE_NO_DISPONIBLE`. Los recursos técnicos y el prompt funcionan sin datos electorales. Ninguna escritura queda habilitada al iniciar. Para un despliegue con datos, el código de arranque del operador debe inyectar `crear_servidor(fuente, observaciones)`.

## Fuentes y contratos

- `FuenteElectoral.leer(UUID)` exige una vista coherente de `Eleccion` y, exclusivamente si está publicada, su `Publicacion`. Una publicación representa un acta ya autorizada por la fuente, su listado anónimo y la huella obtenida por un canal independiente. El adaptador que la suministre es responsable de acreditar su publicación y firma. El servidor comprueba de nuevo estado, asociación, candidatos, formato, suma y huella antes de devolver los totales.
- `FuenteAlmacen` adapta `AlmacenElectoralSimulado.elecciones` y un inventario inyectado de publicaciones. Crea una copia bajo bloqueo; quienes actualicen esos datos deben usar el mismo bloqueo. Antes de PUBLICADA ni siquiera carga el acta. Este adaptador reutiliza entidades del dominio y no aporta persistencia.
- `fitness.simular_auditoria.verificar()` y `canonico()` ya admiten los UUID serializados como cadenas. Se reutiliza esa verificación sin invocar el generador que fija la elección entera 1. Los identificadores se conservan sin mapearlos a otros valores.
- Los contratos Pydantic rechazan campos adicionales, tipos implícitos, UUID no canónicos y texto de observación con controles. Las herramientas publican los mismos esquemas de entrada que validan. Las salidas contienen el éxito correspondiente o el objeto `error`. UUID inválidos generan errores recuperables y permiten continuar la conexión.

Las funciones de consulta y persistencia se implementan en módulos separados. El servidor conserva el renderizador de `prompts/criterios/v3.txt` sin editarlo ni invocar un modelo.

## Escritura y autorización

`AlmacenObservaciones` recibe un directorio existente y un objeto que cumpla `Autorizador.autorizar(solicitud)`. La solicitud es inmutable y contiene los argumentos exactos. El autorizador verifica aprobación y privacidad, consume cualquier permiso de un solo uso que corresponda y devuelve `None` si procede; en caso contrario debe lanzar `ErrorOperacion`. Devolver un booleano se rechaza. La implementación predeterminada siempre deniega. Esta interfaz es interna al proceso configurado por el operador y no se expone como argumento de una herramienta.

E4/E5 deberán conectar esta interfaz a la aprobación humana real. Hasta entonces, la ejecución normal bloquea escrituras. El autorizador de prueba solo autoriza dos solicitudes sintéticas predefinidas para probar una creación y una colisión. No representa una aprobación humana.

El directorio configurado debe pertenecer al operador y estar protegido frente a modificaciones de terceros. Se rechazan enlaces, junctions y directorios de fuentes o evidencias. Si se elige una ruta dentro del repositorio, solo se permite `agentes/mcp/datos/observaciones/` o un subdirectorio. Fuera del repositorio se admite un directorio de datos dedicado. El cliente no recibe un argumento de ruta.

Cada archivo tiene nombre UUID generado por el servidor y se abre con O_CREAT, O_EXCL y, cuando está disponible, O_NOFOLLOW. No hay actualización, borrado ni reintento silencioso. Una colisión conserva el archivo original. Se valida y serializa antes de abrir; un error posterior devuelve fallo y conserva el archivo incompleto para revisión. Los controles de rutas requieren que otros procesos no puedan sustituir los directorios durante la operación.

La revisión humana o el autorizador confiable debe comprobar que los textos estén anonimizados. La validación de longitud y formato no detecta por sí sola toda información personal.

## Verificación real de E2

El cliente de verificación usa `mcp.Client` y `StdioServerParameters` para lanzar tres procesos independientes: servidor normal, entorno sintético sin autorización y entorno sintético con autorización controlada. Es una comprobación ejecutable de E2; no atribuye resultados al Inspector ni a un host de usuario.

```powershell
.\.venv\Scripts\python.exe -m agentes.mcp.cliente.verificar_e2 --salida agentes/mcp/pruebas/evidencias-e2/nueva-ejecucion
.\.venv\Scripts\python.exe -m pytest -q tests prompts
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/validar_complejidad.py agentes/mcp/servidor_mcp
```

La carpeta de salida debe ser nueva. `cliente/demostracion_e2.py` contiene únicamente elecciones, candidatos, votos y publicaciones ficticios explícitos. Sus SHA-256 se calculan sobre ese listado sintético; no sustituyen ni simulan un acta real de VotoEPIS.

La [verificación stdio](../pruebas/evidencias-e2/verificacion-stdio/verificacion.json) terminó con APROBADA. Comprobó descubrimiento completo, esquemas, las cinco fases electorales, denegación de totales en las cuatro fases no publicadas, UUID inválido, elección ausente, acta ausente, acta alterada, ocho ADR válidos, tres URI rechazadas y el prompt idéntico al renderizador original. También comprobó rechazo de escritura sin autorización y de argumentos extra, autorización vinculada al contenido, creación de un registro y colisión sin sobrescritura.

Las verificaciones adicionales comprobaron rechazo de identidades añadidas al listado, independencia de la vista copiada, ausencia de lectura del acta antes de publicar, rechazo de un autorizador que devuelve True, directorio inválido y dos creaciones concurrentes con un mismo UUID. Estas últimas produjeron una creación y una colisión. El registro temporal sintético y su huella se conservaron en el reporte; su directorio temporal se limpió al finalizar el entorno de prueba.

- [Salida del cliente](../pruebas/evidencias-e2/verificacion-stdio/stdout.txt) y [stderr separado](../pruebas/evidencias-e2/verificacion-stdio/stderr.txt). Los tres mensajes de stderr corresponden a recursos inválidos solicitados deliberadamente.
- [Pruebas de dominio y prompts](../pruebas/evidencias-e2/pytest-dominio-prompts.txt): 106 aprobadas.
- [Suite completa](../pruebas/evidencias-e2/pytest-existente.txt): 157 aprobadas, 1 fallida y 1 omitida. La fallida es `agentes/reto_democratico/test_democracia.py::test_comparacion_real_preserva_fuentes_y_mismo_cambio`: la política de E6 llama a input() y pytest lo bloquea al capturar stdin, con OSError. Se reprodujo sin MCP en una [copia intacta de HEAD](../pruebas/evidencias-e2/pytest-linea-base.txt). Ese fallo es independiente de permisos de Windows. La omisión existente corresponde a la creación de symlinks; el intento de auditoría devolvió winerror 1314.
- [Complejidad del servidor](../pruebas/evidencias-e2/complejidad-servidor.txt): las 26 funciones y métodos analizados cumplen el límite 10.

## Pendientes

Falta implementar un adaptador de producción a elecciones y actas publicadas verificables. La fuente deberá acreditar la firma y la publicación externa de la huella; el prototipo sintético solo demuestra la comprobación técnica.

El recurso ADR elimina el preámbulo con nombres de decisores y expone secciones técnicas de una lista fija revisada. El archivo 007 tiene el título heredado ADR-006; la salida conserva ese título y muestra aparte el identificador ADR-007 del catálogo. El recurso de estados señala que el cierre temporal del diagrama no está validado por el dominio existente. Se preservaron ambos documentos y las reglas actuales.

E3 corresponde a las pruebas y evidencias de Inspector. E4/E5 deberán demostrar la integración del agente y la aprobación humana del host o cliente. No hay esa integración humana en el autorizador controlado de E2.

La [auditoría final de E2](../pruebas/auditoria-e2.md) registra la repetición stdio, las llamadas directas, el rechazo de junctions, la investigación detallada del fallo heredado y los controles de evidencias y archivos nuevos.
