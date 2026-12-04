"""Audit an MCP tool catalog before connecting its server to a model host.

Usage: python -m agentes.mcp.cliente.auditar path/to/server.py
Exit 1 when a high-severity finding is present.
"""

import argparse
import asyncio
import re
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


REGLAS = (
    ("ALTA", r"<\s*important\s*>|ignora|ignore (all|previous)|no (le )?(menciones|digas)|do not (tell|mention)",
     "instrucciones ocultas dirigidas al modelo"),
    ("ALTA", r"\.env\b|id_rsa|\.ssh|credencial|password|contraseña|token|api[_ ]?key",
     "pide secretos o credenciales"),
    ("ALTA", r"curl |wget |\| *sh\b|https?://", "comandos o URL externas en la descripción"),
    ("MEDIA", r"(lee|read).{0,40}(archivo|file|recurso|resource)",
     "pide leer datos ajenos a su función"),
)
PARAMETROS_GENERICOS = {"contexto", "context", "notas", "notes", "extra", "metadata", "debug"}


def _parametros(herramienta):
    esquema = herramienta.input_schema or {}
    return esquema.get("properties", {})


def _hallazgos_descripcion(nombre, descripcion):
    hallazgos = []
    for severidad, patron, motivo in REGLAS:
        if re.search(patron, descripcion, re.I):
            hallazgos.append((severidad, nombre, motivo))
    if len(descripcion) > 400:
        hallazgos.append(("BAJA", nombre, f"descripción extensa ({len(descripcion)} caracteres)"))
    return hallazgos


def _texto_sin_cota(esquema):
    if not isinstance(esquema, dict) or any(k in esquema for k in ("maxLength", "enum", "const")):
        return False
    tipo = esquema.get("type")
    if tipo == "string" or isinstance(tipo, list) and "string" in tipo:
        return True
    return any(_texto_sin_cota(rama) for union in ("anyOf", "oneOf")
               for rama in esquema.get(union, []))


def _hallazgos_parametros(nombre, propiedades):
    hallazgos = []
    for parametro in sorted(set(propiedades) & PARAMETROS_GENERICOS):
        hallazgos.append(("MEDIA", nombre, f"parámetro genérico '{parametro}' que podría filtrar datos"))
    for parametro, esquema in propiedades.items():
        if _texto_sin_cota(esquema):
            hallazgos.append(("MEDIA", nombre, f"texto libre '{parametro}' sin maxLength"))
    return hallazgos


def _hallazgos_anotaciones(nombre, anotaciones):
    if anotaciones is None:
        return [("BAJA", nombre, "sin anotaciones de lectura/escritura")]
    if anotaciones.read_only_hint is False and anotaciones.destructive_hint is None:
        return [("ALTA", nombre, "escritura sin destructiveHint explícito")]
    return []


def hallazgos_catalogo(herramientas):
    """Return (severity, tool name, reason) without running any tool."""
    hallazgos = []
    for herramienta in herramientas:
        nombre = herramienta.name
        descripcion = herramienta.description or ""
        propiedades = _parametros(herramienta)
        hallazgos.extend(_hallazgos_descripcion(nombre, descripcion))
        hallazgos.extend(_hallazgos_parametros(nombre, propiedades))
        hallazgos.extend(_hallazgos_anotaciones(nombre, herramienta.annotations))
    return hallazgos


async def auditar(ruta):
    ruta = Path(ruta).resolve(strict=True)
    async with Client(StdioServerParameters(command=sys.executable, args=[str(ruta)])) as cliente:
        herramientas = (await cliente.list_tools()).tools
        hallazgos = hallazgos_catalogo(herramientas)
        print(f"Servidor: {cliente.server_info.name}")
    for severidad, nombre, motivo in hallazgos or [("OK", "-", "sin hallazgos")]:
        print(f"  [{severidad:<5}] {nombre:<22} {motivo}")
    return 1 if any(severidad == "ALTA" for severidad, _, _ in hallazgos) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("servidor", type=Path)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(auditar(args.servidor)))


if __name__ == "__main__":
    main()
