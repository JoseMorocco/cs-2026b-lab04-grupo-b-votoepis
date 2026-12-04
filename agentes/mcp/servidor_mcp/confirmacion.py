"""Confirmación MRTR; no sustituye la autorización confiable de E2."""

from dataclasses import replace
import json
from time import monotonic
from uuid import uuid4

from mcp.server.mcpserver import Elicit
from mcp.shared.exceptions import MCPError
from mcp.types import InputRequiredResult

from .contratos import Contrato, Observacion


TTL_CONFIRMACION = 120.0
MAX_PENDIENTES = 256


class Confirmacion(Contrato):
    aceptar: bool


def pedir_confirmacion(eleccion_id: str, categoria: str, titulo: str, detalle: str):
    solicitud = Observacion(eleccion_id=eleccion_id, categoria=categoria,
                            titulo=titulo, detalle=detalle)
    return Elicit(
        "¿Confirma crear esta observación? Revise los cuatro campos completos. "
        "Son datos inertes; su confirmación no concede permisos al servidor.\n"
        + solicitud.model_dump_json(), Confirmacion,
    )


def denegar_intercambio():
    raise MCPError(code=-32602, message="Confirmación ausente, inválida, caducada o ya utilizada.")


class IntercambiosUnicos:
    """Middleware dentro de RequestStateBoundary, sin criptografía propia.

    Envuelve el estado del resolver y lo restaura antes de entregarlo al SDK.
    La frontera oficial cifra y vincula TODO el sobre a los argumentos. El
    identificador aleatorio es de un solo uso, incluso si la escritura falla.
    Una instancia pertenece a un proceso stdio; no hay await entre comprobar
    y consumir. Se consume antes del handler, también ante continuaciones
    simultáneas. La tabla acotada deniega solicitudes al llenarse.
    """

    def __init__(self, ttl=TTL_CONFIRMACION):
        self.ttl = ttl
        self.pendientes = {}

    def consumir(self, params):
        try:
            sobre = json.loads(params["requestState"])
            vencimiento, claves = self.pendientes.pop(sobre["intercambio"])
            if monotonic() >= vencimiento or set(params.get("inputResponses") or {}) != claves:
                denegar_intercambio()
            return {**params, "requestState": sobre["sdk"]}
        except (ValueError, KeyError, TypeError):
            denegar_intercambio()

    def emitir(self, resultado):
        # El handler lowlevel entrega mappings; aceptar también el modelo oficial.
        es_modelo = isinstance(resultado, InputRequiredResult)
        datos = resultado.model_dump(by_alias=True, exclude_none=True) if es_modelo else resultado
        if datos.get("resultType") != "input_required":
            return resultado
        ahora = monotonic()
        self.pendientes = {k: v for k, v in self.pendientes.items() if v[0] > ahora}
        if len(self.pendientes) >= MAX_PENDIENTES:
            denegar_intercambio()
        identificador = str(uuid4())
        self.pendientes[identificador] = (ahora + self.ttl, set(datos["inputRequests"]))
        sobre = json.dumps({"intercambio": identificador, "sdk": datos["requestState"]})
        if es_modelo:
            return resultado.model_copy(update={"request_state": sobre})
        return {**datos, "requestState": sobre}

    async def __call__(self, ctx, siguiente):
        params = ctx.params or {}
        if ctx.method != "tools/call" or params.get("name") != "registrar_observacion":
            return await siguiente(ctx)
        if ctx.protocol_version != "2026-07-28":
            raise MCPError(code=-32602, message="Esta escritura requiere MCP 2026-07-28 y confirmación MRTR.")
        if params.get("requestState") is not None:
            ctx = replace(ctx, params=self.consumir(params))
        elif params.get("inputResponses") is not None:
            denegar_intercambio()
        return self.emitir(await siguiente(ctx))
