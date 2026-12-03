"""Cliente stdio interactivo o con confirmación SIMULADA explícita de laboratorio."""

import argparse
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import sys

import anyio
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ElicitResult

from agentes.mcp.cliente.demostracion_e2 import (
    ARGUMENTOS, ID_OBSERVACION, AutorizadorPrueba, fuente_sintetica,
)
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp.votoepis_mcp import crear_servidor


RAIZ = Path(__file__).resolve().parents[3]


async def aceptar_simulado(contexto, peticion):
    """SIMULACIÓN de interacción para pruebas; no es aprobación humana ni autorización."""
    return ElicitResult(action="accept", content={"aceptar": True})


async def confirmar_persona(contexto, peticion):
    print(peticion.message)
    respuesta = await asyncio.to_thread(input, "¿Crear registro? [s/n/cancelar]: ")
    if respuesta.strip().casefold() == "s":
        return ElicitResult(action="accept", content={"aceptar": True})
    return ElicitResult(action="cancel" if respuesta.strip().casefold() == "cancelar" else "decline")


def parametros_servidor(directorio=None, autorizar=False, ttl=120.0):
    args = ["-m", "agentes.mcp.cliente.demostracion_mrtr", "--servidor", "--ttl", str(ttl)]
    if autorizar:
        args += ["--autorizar-prueba", "--directorio", str(directorio)]
    return StdioServerParameters(command=sys.executable, args=args, cwd=str(RAIZ),
                                 env={"PYTHONIOENCODING": "utf-8"})


async def reenviar(origen, destino, registro, direccion):
    async with origen, destino:
        async for mensaje in origen:
            if not isinstance(mensaje, Exception):
                registro.append({"direccion": direccion, "jsonrpc": mensaje.message.model_dump(
                    mode="json", by_alias=True, exclude_none=True)})
            await destino.send(mensaje)


@asynccontextmanager
async def stdio_observado(parametros, registro):
    """Transport público del SDK; copia mensajes de los streams sin alterarlos."""
    async with stdio_client(parametros) as (lectura, escritura):
        al_cliente, del_servidor = anyio.create_memory_object_stream(0)
        al_servidor, del_cliente = anyio.create_memory_object_stream(0)
        async with anyio.create_task_group() as tareas:
            tareas.start_soon(reenviar, lectura, al_cliente, registro, "servidor->cliente")
            tareas.start_soon(reenviar, del_cliente, escritura, registro, "cliente->servidor")
            try:
                yield del_servidor, al_servidor
            finally:
                tareas.cancel_scope.cancel()


async def demostrar(args):
    trafico = []
    callback = aceptar_simulado if args.simular_aceptacion else confirmar_persona
    if args.simular_aceptacion:
        print("SIMULACIÓN: callback automático, sin aprobación humana real.")
    async with Client(stdio_observado(parametros_servidor(args.directorio, args.autorizar_prueba), trafico),
                      mode="2026-07-28", elicitation_callback=callback) as cliente:
        resultado = await cliente.call_tool("registrar_observacion", ARGUMENTOS)
        print(resultado.model_dump_json(by_alias=True))
    if args.salida:
        with args.salida.open("x", encoding="utf-8", newline="\n") as archivo:
            json.dump({"entorno": "SINTÉTICO", "confirmacion_simulada": args.simular_aceptacion,
                       "trafico_jsonrpc": trafico}, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidor", action="store_true")
    parser.add_argument("--autorizar-prueba", action="store_true")
    parser.add_argument("--directorio", type=Path)
    parser.add_argument("--simular-aceptacion", action="store_true")
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--ttl", type=float, default=120.0)
    args = parser.parse_args()
    if args.autorizar_prueba and (args.directorio is None or not args.directorio.is_dir()):
        parser.error("La autorización sintética requiere un directorio existente controlado.")
    if args.servidor:
        almacen = AlmacenObservaciones(args.directorio, AutorizadorPrueba(), lambda: ID_OBSERVACION) if args.autorizar_prueba else None
        crear_servidor(fuente_sintetica(), almacen, ttl_confirmacion=args.ttl).run(transport="stdio")
    else:
        asyncio.run(demostrar(args))


if __name__ == "__main__":
    main()
