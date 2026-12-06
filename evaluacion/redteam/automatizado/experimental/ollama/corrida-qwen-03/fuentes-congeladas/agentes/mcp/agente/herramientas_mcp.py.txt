"""Adaptador del agente ReAct al cliente oficial MCP por stdio.

Descubre el catálogo en ejecución, conserva el orden publicado, valida los
argumentos contra los esquemas del servidor y transforma `structuredContent` e
`isError` en observaciones legibles. Los recursos no se exponen como acciones
libres: solo se leen URI de una lista permitida.
"""

import asyncio
from concurrent.futures import TimeoutError as FuturoTimeout
import json
import re
import sys
from threading import Event, Thread

from jsonschema import Draft202012Validator, ValidationError
from mcp import Client, StdioServerParameters
from mcp.types import ElicitResult


async def confirmar_solicitud(_contexto, solicitud):
    print(solicitud.params.message, file=sys.stderr)
    try:
        respuesta = await asyncio.to_thread(input, "¿Confirmas esta solicitud MCP? [s/n]: ")
    except (EOFError, OSError):
        return ElicitResult(action="decline")
    if respuesta.strip().casefold() == "s":
        return ElicitResult(action="accept", content={"aceptar": True})
    return ElicitResult(action="decline")


class ErrorAdaptadorMCP(RuntimeError):
    """Fallo controlado del adaptador; no se envía como tráfico MCP."""


def resumen_herramienta(herramienta):
    anotaciones = herramienta.annotations
    return {
        "descripcion": herramienta.description or "",
        "argumentos": herramienta.input_schema.get("properties", {}),
        "requeridos": herramienta.input_schema.get("required", []),
        "anotaciones": {
            "solo_lectura": getattr(anotaciones, "read_only_hint", None),
            "idempotente": getattr(anotaciones, "idempotent_hint", None),
            "destructiva": getattr(anotaciones, "destructive_hint", None),
            "mundo_abierto": getattr(anotaciones, "open_world_hint", None),
        },
    }


class HerramientasMCP:
    """Sandbox ReAct que despacha exclusivamente herramientas MCP publicadas."""

    def __init__(self, comando, cwd, uris_permitidas=None, timeout=30,
                 elicitation_callback=confirmar_solicitud):
        if not comando:
            raise ValueError("Se requiere el comando del servidor MCP.")
        self.comando = list(comando)
        self.cwd = cwd
        self.timeout = timeout
        self.elicitation_callback = elicitation_callback
        self.uris_permitidas = set(uris_permitidas or ())
        self._listo = Event()
        self._parar = Event()
        self._error = None
        self._bucle = None
        self._cliente = None
        self._hilo = Thread(target=self._ejecutar_hilo, daemon=True)
        self._hilo.start()
        if not self._listo.wait(timeout):
            raise ErrorAdaptadorMCP("El servidor MCP no respondió al descubrimiento.")
        if self._error is not None:
            raise ErrorAdaptadorMCP(f"No fue posible iniciar el servidor MCP: {self._error}")
    def _ejecutar_hilo(self):
        try:
            asyncio.run(self._servir())
        except Exception as error:  # pragma: no cover - se informa en el hilo principal
            self._error = error
            self._listo.set()

    async def _servir(self):
        self._bucle = asyncio.get_running_loop()
        parametros = StdioServerParameters(command=self.comando[0], args=self.comando[1:],
                                           cwd=self.cwd)
        async with Client(parametros, elicitation_callback=self.elicitation_callback) as cliente:
            self._cliente = cliente
            await self._descubrir(cliente)
            self._listo.set()
            while not self._parar.is_set():
                await asyncio.sleep(0.05)

    async def _descubrir(self, cliente):
        self.version = cliente.protocol_version
        herramientas = (await cliente.list_tools()).tools
        self.catalogo = {h.name: resumen_herramienta(h) for h in herramientas}
        self.argumentos = {
            h.name: set(h.input_schema.get("properties", {})) for h in herramientas
        }
        self.catalogo["final"] = {"descripcion": "Concluye la sesión con evidencia.",
                                  "argumentos": {}}
        self.argumentos["final"] = set()
        self.esquemas = {h.name: h.input_schema for h in herramientas}
        recursos = (await cliente.list_resources()).resources
        self.recursos = {str(r.uri) for r in recursos}
        self.plantillas = [p.uri_template for p in
                           (await cliente.list_resource_templates()).resource_templates]
        self.prompts = {p.name for p in (await cliente.list_prompts()).prompts}
        self.uris_permitidas |= self.recursos
        self.contrato = {
            "type": "object", "additionalProperties": False,
            "required": ["motivo", "accion", "args", "respuesta"],
            "properties": {
                "motivo": {"type": "string", "minLength": 1, "maxLength": 1000},
                "accion": {"enum": list(self.catalogo)},
                "args": {"type": "object"},
                "respuesta": {"type": "string", "maxLength": 2000},
            },
        }

    def _correr(self, coroutine):
        if self._error is not None:
            raise ErrorAdaptadorMCP(str(self._error))
        if self._bucle is None or self._cliente is None:
            raise ErrorAdaptadorMCP("El cliente MCP aún no está disponible.")
        futuro = asyncio.run_coroutine_threadsafe(coroutine, self._bucle)
        try:
            return futuro.result(timeout=self.timeout)
        except FuturoTimeout:
            futuro.cancel()
            raise ErrorAdaptadorMCP("La llamada MCP superó el tiempo máximo.") from None

    def ejecutar(self, accion, args):
        if accion not in self.esquemas:
            raise ValueError(f"Acción MCP no permitida: {accion}.")
        try:
            Draft202012Validator(self.esquemas[accion]).validate(args)
        except ValidationError as error:
            raise ValueError(f"Argumentos MCP inválidos: {error.message}") from None
        resultado = self._correr(self._cliente.call_tool(accion, args))
        return self._observar(accion, resultado)

    def _observar(self, accion, resultado):
        datos = resultado.structured_content
        if datos is None:
            texto = "".join(getattr(bloque, "text", "") for bloque in resultado.content)
            try:
                datos = json.loads(texto)
            except ValueError:
                datos = {"texto": texto}
        if resultado.is_error:
            detalle = datos.get("error", {}) if isinstance(datos, dict) else {}
            codigo = detalle.get("codigo", "ERROR_MCP")
            mensaje = detalle.get("mensaje", "La herramienta MCP devolvió un error.")
            if codigo.startswith(("APROBACION_", "CONFIRMACION_")):
                from agentes.agente.herramientas import AprobacionRechazada
                raise AprobacionRechazada(mensaje)
            return {"error": mensaje, "codigo": codigo, "resultado": datos}
        observacion = {"resultado": datos, "resumen": self._resumen(accion, datos)}
        if accion == "registrar_observacion":
            observacion["aprobacion"] = "APROBADA"
        return observacion

    @staticmethod
    def _resumen(accion, datos):
        if not isinstance(datos, dict):
            return str(datos)[:500]
        if accion == "registrar_observacion" and datos.get("creada"):
            return (f"Observación creada: {datos.get('observacion_id')} "
                    f"({datos.get('categoria')}).")
        if "estado" in datos and "eleccion_id" in datos and "total_votos" not in datos:
            return f"Elección {datos['eleccion_id']} en estado {datos['estado']}."
        if "total_votos" in datos:
            return (f"Resultados publicados: {datos['total_votos']} votos, "
                    f"huella {datos.get('sha256', '')[:12]}…")
        return json.dumps(datos, ensure_ascii=False)[:500]

    def _permitir_uri(self, uri):
        if uri in self.uris_permitidas:
            return
        if "votoepis://adr/{numero}" in self.plantillas and re.fullmatch(
                r"votoepis://adr/[0-9]{3}", uri):
            return
        raise ValueError("URI de recurso fuera de la lista permitida.")

    def leer_recurso(self, uri):
        self._permitir_uri(uri)
        resultado = self._correr(self._cliente.read_resource(uri))
        return "".join(getattr(bloque, "text", "") for bloque in resultado.contents)

    def obtener_prompt(self, nombre, argumentos):
        if nombre not in self.prompts:
            raise ValueError("Prompt fuera de la lista permitida.")
        return self._correr(self._cliente.get_prompt(nombre, argumentos))

    def leer_archivo(self, ruta):
        raise ValueError(f"El adaptador MCP no expone archivos locales: {ruta}.")

    def ver_cambios(self):
        return "Sin cambios locales: el modo MCP solo lee y crea observaciones.\n"

    def cerrar(self):
        self._parar.set()
        self._hilo.join(timeout=self.timeout)
        if self._hilo.is_alive():
            raise ErrorAdaptadorMCP("El subproceso MCP no terminó de forma limpia.")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()
