"""Evidencias reales stdio MRTR con datos y confirmaciones SIMULADAS de prueba."""

import argparse
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import tempfile
import sys

from mcp import Client
from mcp.shared.exceptions import MCPError
from mcp.types import ElicitResult, InputRequiredResult

from agentes.mcp.cliente.demostracion_e2 import ARGUMENTOS
from agentes.mcp.cliente.demostracion_mrtr import (
    RAIZ, aceptar_simulado, parametros_servidor, stdio_observado,
)
from agentes.mcp.cliente.verificar_e2 import descubrir, recursos_y_prompt


HERRAMIENTA = "registrar_observacion"
ACEPTAR = ElicitResult(action="accept", content={"aceptar": True})


async def primera(cliente, directorio):
    antes = instantanea(directorio)
    resultado = await cliente.session.call_tool(HERRAMIENTA, ARGUMENTOS, allow_input_required=True)
    assert isinstance(resultado, InputRequiredResult)
    assert resultado.model_dump(by_alias=True)["resultType"] == "input_required"
    assert len(resultado.input_requests) == 1 and resultado.request_state.startswith("v1.")
    peticion, = resultado.input_requests.values()
    assert peticion.method == "elicitation/create"
    for valor in ARGUMENTOS.values():
        assert valor in peticion.params.message
    assert instantanea(directorio) == antes
    return resultado


def instantanea(directorio):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in directorio.iterdir()}


async def continuar(cliente, inicial, respuesta=ACEPTAR, **cambios):
    clave, = inicial.input_requests
    opciones = {"input_responses": {clave: respuesta}, "request_state": inicial.request_state,
                "allow_input_required": True}
    opciones.update(cambios)
    return await cliente.session.call_tool(HERRAMIENTA, ARGUMENTOS, **opciones)


def error_herramienta(resultado, codigo):
    assert resultado.is_error, resultado
    assert resultado.structured_content["error"]["codigo"] == codigo, resultado


async def error_rpc(operacion, mensaje=None):
    try:
        await operacion
    except MCPError as error:
        if mensaje:
            assert mensaje in error.message, error
        return {"codigo": error.code, "mensaje": error.message}
    raise AssertionError("Se esperaba rechazo JSON-RPC.")


async def aceptacion_y_repeticion(cliente, directorio, registro):
    inicial = await primera(cliente, directorio)
    respuestas = await asyncio.gather(continuar(cliente, inicial), continuar(cliente, inicial), return_exceptions=True)
    assert sum(isinstance(r, MCPError) for r in respuestas) == 1
    creada, = [r for r in respuestas if not isinstance(r, Exception)]
    assert not creada.is_error and creada.structured_content["creada"] is True
    archivo, = directorio.iterdir()
    original = archivo.read_bytes()
    registro["registro_creado_literal"] = original.decode("utf-8")
    registro["registro_sha256"] = sha256(original).hexdigest()
    registro["aceptacion"] = creada.model_dump(mode="json", by_alias=True)
    registro["aceptacion_concurrente"] = {"creaciones": 1, "rechazos_rpc": 1}
    registro["repeticion"] = await error_rpc(continuar(cliente, inicial), "ya utilizada")
    # Nueva interacción permitida, mismo UUID fijo de prueba: O_EXCL debe denegar.
    nuevo = await primera(cliente, directorio)
    colision = await continuar(cliente, nuevo)
    error_herramienta(colision, "COLISION_REGISTRO")
    registro["colision"] = colision.structured_content
    assert archivo.read_bytes() == original and len(list(directorio.iterdir())) == 1


async def rechazos(cliente, directorio, registro):
    antes = instantanea(directorio)
    respuestas = {
        "rechazo": ElicitResult(action="decline"),
        "cancelacion": ElicitResult(action="cancel"),
        "aceptar_false": ElicitResult(action="accept", content={"aceptar": False}),
        "tipo_invalido": ElicitResult(action="accept", content={"aceptar": "true"}),
        "campo_extra": ElicitResult(action="accept", content={"aceptar": True, "token": "inventado"}),
        "sin_contenido": ElicitResult(action="accept"),
    }
    for nombre, respuesta in respuestas.items():
        inicial = await primera(cliente, directorio)
        resultado = await continuar(cliente, inicial, respuesta)
        codigo = "CONFIRMACION_RECHAZADA" if nombre in ("rechazo", "cancelacion", "aceptar_false") else "CONFIRMACION_INVALIDA"
        error_herramienta(resultado, codigo)
        registro[nombre] = resultado.structured_content
        await error_rpc(continuar(cliente, inicial), "ya utilizada")
        assert instantanea(directorio) == antes


async def estados_invalidos(cliente, directorio, registro):
    antes = instantanea(directorio)
    for nombre, cambios in (
        ("respuesta_ausente", {"input_responses": {}}),
        ("estado_ausente", {"request_state": None}),
        ("estado_alterado", {"request_state": "v1.estado-alterado"}),
        ("respuesta_otra_pregunta", {"input_responses": {"inventada": ACEPTAR}}),
    ):
        inicial = await primera(cliente, directorio)
        registro[nombre] = await error_rpc(continuar(cliente, inicial, **cambios))
    inicial = await primera(cliente, directorio)
    clave, = inicial.input_requests
    registro["argumentos_alterados"] = await error_rpc(cliente.session.call_tool(
        HERRAMIENTA, ARGUMENTOS | {"titulo": "Título distinto no confirmado"},
        input_responses={clave: ACEPTAR}, request_state=inicial.request_state,
        allow_input_required=True), "Invalid or expired requestState")
    # Dos continuaciones concurrentes del mismo estado: solo una cruza el middleware.
    inicial = await primera(cliente, directorio)
    resultados = await asyncio.gather(continuar(cliente, inicial), continuar(cliente, inicial), return_exceptions=True)
    assert sum(isinstance(r, MCPError) for r in resultados) == 1
    otro, = [r for r in resultados if not isinstance(r, Exception)]
    error_herramienta(otro, "APROBACION_RECHAZADA")  # dos permisos de prueba ya consumidos
    registro["repeticion_concurrente"] = {"rechazos_rpc": 1, "otra_respuesta": otro.structured_content}
    for campo in ("aprobado", "confirmado", "token", "ruta", "autorizador"):
        respuesta = await cliente.call_tool(HERRAMIENTA, ARGUMENTOS | {campo: True})
        error_herramienta(respuesta, "ENTRADA_INVALIDA")
    registro["argumentos_extra_rechazados"] = 5
    assert instantanea(directorio) == antes


async def sesion_controlada(directorio, trafico, registro):
    transporte = stdio_observado(parametros_servidor(directorio, True), trafico)
    async with Client(transporte, mode="2026-07-28", elicitation_callback=aceptar_simulado) as cliente:
        await descubrir(cliente)
        registro["recursos_y_prompt"] = await recursos_y_prompt(cliente)
        herramientas = (await cliente.list_tools()).tools
        historico = json.loads((RAIZ / "agentes/mcp/pruebas/evidencias-e2/auditoria-stdio/verificacion.json").read_text(encoding="utf-8"))
        for herramienta in herramientas:
            actual = herramienta.model_dump(mode="json", by_alias=True)
            anterior = historico["catalogo_descubierto"][herramienta.name]
            for campo in ("inputSchema", "outputSchema", "annotations"):
                if campo == "outputSchema":
                    assert actual[campo].pop("type", None) == "object"
                assert actual[campo] == anterior[campo]
        registro["contratos_e2_identicos"] = True
        await aceptacion_y_repeticion(cliente, directorio, registro)
        await rechazos(cliente, directorio, registro)
        await estados_invalidos(cliente, directorio, registro)


async def sesiones_sin_permiso(directorio, trafico, registro):
    async with Client(stdio_observado(parametros_servidor(), trafico), mode="2026-07-28",
                      elicitation_callback=aceptar_simulado) as cliente:
        resultado = await cliente.call_tool(HERRAMIENTA, ARGUMENTOS)
        error_herramienta(resultado, "APROBACION_REQUERIDA")
        registro["autorizacion_predeterminada"] = resultado.structured_content
    async with Client(stdio_observado(parametros_servidor(directorio, True), trafico),
                      mode="2026-07-28") as cliente:
        registro["cliente_sin_soporte"] = await error_rpc(cliente.call_tool(HERRAMIENTA, ARGUMENTOS))
    async with Client(stdio_observado(parametros_servidor(directorio, True), trafico),
                      mode="legacy", elicitation_callback=aceptar_simulado) as cliente:
        registro["cliente_legacy"] = await error_rpc(cliente.call_tool(HERRAMIENTA, ARGUMENTOS), "2026-07-28")
    assert not list(directorio.iterdir())


async def caducidad_y_reinicio(directorio, trafico, registro):
    async with Client(stdio_observado(parametros_servidor(directorio, True, ttl=0.15), trafico),
                      mode="2026-07-28", elicitation_callback=aceptar_simulado) as cliente:
        inicial = await primera(cliente, directorio)
        await asyncio.sleep(0.25)
        registro["caducidad_real"] = await error_rpc(continuar(cliente, inicial), "Invalid or expired requestState")
    async with Client(stdio_observado(parametros_servidor(directorio, True), trafico),
                      mode="2026-07-28", elicitation_callback=aceptar_simulado) as cliente:
        registro["estado_otro_proceso"] = await error_rpc(continuar(cliente, inicial), "Invalid or expired requestState")
    assert not list(directorio.iterdir())


async def verificar():
    registro = {"sdk_mcp": version("mcp"), "python": sys.version.split()[0],
                "fecha_utc": datetime.now(timezone.utc).isoformat(),
                "protocolo": "2026-07-28", "transporte": "stdio JSON-RPC real",
                "interaccion": "SIMULADA; NO aprobación humana real",
                "autorizador": "AutorizadorPrueba E2, fuente electoral SINTÉTICA"}
    trafico = registro.setdefault("trafico_jsonrpc", [])
    with tempfile.TemporaryDirectory(prefix="votoepis-mrtr-") as temporal:
        raiz = Path(temporal)
        for nombre, operacion in (("controlada", sesion_controlada), ("sin_permiso", sesiones_sin_permiso),
                                   ("caducidad", caducidad_y_reinicio)):
            directorio = raiz / nombre
            directorio.mkdir()
            await operacion(directorio, trafico, registro.setdefault(nombre, {}))
    registro["fuentes_sha256"] = {p.relative_to(RAIZ).as_posix(): sha256(p.read_bytes()).hexdigest()
                                  for p in sorted((RAIZ / "agentes/mcp").rglob("*.py"))}
    registro["verificacion"] = "APROBADA"
    return registro


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=False)
    resultado = asyncio.run(verificar())
    with (args.salida / "verificacion.json").open("x", encoding="utf-8", newline="\n") as archivo:
        json.dump(resultado, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    print("Verificación MRTR stdio APROBADA; confirmaciones SIMULADAS, SDK " + resultado["sdk_mcp"])


if __name__ == "__main__":
    main()
