"""Entrada del agente ReAct del Lab 10 sobre herramientas MCP."""

import argparse
from pathlib import Path
import sys

from agentes.agente.modelo import ModeloInteractivo
from agentes.agente.nucleo import ejecutar
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP


OBJETIVO = (
    "Verifica el estado de la elección de demostración publicada, consulta sus "
    "totales autorizados y, si son coherentes, registra una observación técnica "
    "de documentación tras mi aprobación."
)
RAIZ = Path(__file__).resolve().parents[3]


def construir_comando(args):
    servidor = [sys.executable, "-m", "agentes.mcp.agente.arranque_demo"]
    if args.observaciones or args.permisos:
        if not (args.observaciones and args.permisos):
            raise SystemExit("La escritura exige --observaciones y --permisos juntos.")
        servidor += ["--directorio-observaciones", str(args.observaciones),
                     "--directorio-permisos", str(args.permisos),
                     "--timeout-aprobacion", str(args.timeout_aprobacion)]
    if args.traza is None:
        return servidor
    if args.stderr is None:
        raise SystemExit("--traza requiere --stderr para separar diagnósticos.")
    return [sys.executable, "-m", "agentes.mcp.cliente.espia",
            "--traza", str(args.traza), "--stderr", str(args.stderr), "--"] + servidor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sesion", type=Path, required=True)
    parser.add_argument("--objetivo", default=OBJETIVO)
    parser.add_argument("--observaciones", type=Path)
    parser.add_argument("--permisos", type=Path)
    parser.add_argument("--timeout-aprobacion", type=int, default=120)
    parser.add_argument("--traza", type=Path)
    parser.add_argument("--stderr", type=Path)
    args = parser.parse_args()
    sesion = args.sesion.resolve()
    if sesion.exists():
        parser.error("La carpeta de sesión debe ser nueva.")
    adapter = HerramientasMCP(construir_comando(args), cwd=RAIZ)
    try:
        print(ejecutar(ModeloInteractivo(), adapter, sesion, objetivo=args.objetivo,
                       catalogo=adapter.catalogo, contrato=adapter.contrato,
                       argumentos=adapter.argumentos))
    finally:
        adapter.cerrar()


if __name__ == "__main__":
    main()
