"""Composición de prueba: MCP existente, fuente sintética y autorización denegada."""

import sys
from pathlib import Path

from agentes.mcp.cliente.demostracion_e2 import fuente_sintetica
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp.votoepis_mcp import crear_servidor

if __name__ == "__main__":
    crear_servidor(fuente_sintetica(), AlmacenObservaciones(Path(sys.argv[1]))).run(
        transport="stdio"
    )
