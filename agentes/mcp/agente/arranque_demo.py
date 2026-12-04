"""Arranque MCP sintético de E4 con aprobación humana externa opcional."""

import argparse
from pathlib import Path
from uuid import uuid4

from agentes.mcp.agente.aprobacion import AutorizadorHumano, DirectorioPermisos
from agentes.mcp.cliente.demostracion_e2 import fuente_sintetica
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp.votoepis_mcp import crear_servidor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directorio-observaciones", type=Path)
    parser.add_argument("--directorio-permisos", type=Path)
    parser.add_argument("--timeout-aprobacion", type=int, default=120)
    args = parser.parse_args()
    almacen = None
    if args.directorio_observaciones and args.directorio_permisos:
        permisos = DirectorioPermisos(args.directorio_permisos,
                                      timeout=args.timeout_aprobacion)
        almacen = AlmacenObservaciones(args.directorio_observaciones,
                                       AutorizadorHumano(permisos), uuid4)
    elif args.directorio_observaciones or args.directorio_permisos:
        parser.error("La escritura exige ambos directorios; sin ellos se deniega por defecto.")
    crear_servidor(fuente_sintetica(), almacen).run(transport="stdio")


if __name__ == "__main__":
    main()
