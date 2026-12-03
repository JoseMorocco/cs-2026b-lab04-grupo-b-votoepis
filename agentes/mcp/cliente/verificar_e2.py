"""Verificación de E2 con un cliente MCP real y servidores subprocess stdio."""

import argparse
import asyncio
from contextvars import ContextVar
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
import tempfile

from jsonschema import Draft202012Validator
from mcp import Client, StdioServerParameters
from mcp.shared.exceptions import MCPError

from agentes.mcp.cliente.demostracion_e2 import ARGUMENTOS, IDS, SIN_ACTA, ALTERADA
from agentes.mcp.cliente.comprobar_adaptadores_e2 import comprobar
from agentes.mcp.cliente.demostracion_mrtr import aceptar_simulado
from prompts.criterios.renderizar_iteraciones import prompt_v3


RAIZ = Path(__file__).resolve().parents[3]
LLAMADAS = ContextVar("llamadas_e2", default=None)
CATALOGO = ContextVar("catalogo_e2", default=None)


def huella(archivo):
    return sha256(archivo.read_bytes()).hexdigest()


def fuente_parametros(*args):
    return StdioServerParameters(command=sys.executable, args=list(args), cwd=str(RAIZ),
                                 env={"PYTHONIOENCODING": "utf-8"})


async def llamar(cliente, esquemas, herramienta, argumentos, error=None):
    resultado = await cliente.call_tool(herramienta, argumentos)
    assert resultado.is_error == (error is not None), resultado
    datos = resultado.structured_content
    Draft202012Validator(esquemas[herramienta]).validate(datos)
    if error:
        assert datos["error"]["codigo"] == error, datos
    if LLAMADAS.get() is not None:
        LLAMADAS.get().append({"metodo": "tools/call", "herramienta": herramienta,
                              "argumentos": argumentos, "is_error": resultado.is_error,
                              "respuesta": datos})
    return datos


async def descubrir(cliente):
    herramientas = (await cliente.list_tools()).tools
    assert {h.name for h in herramientas} == set(("estado_eleccion", "resultados_parciales", "registrar_observacion"))
    assert [h.name for h in herramientas if not h.annotations.read_only_hint] == ["registrar_observacion"]
    for herramienta in herramientas:
        assert herramienta.input_schema["additionalProperties"] is False
        escritura = herramienta.name == "registrar_observacion"
        assert herramienta.annotations.read_only_hint is (not escritura)
        assert herramienta.annotations.idempotent_hint is (not escritura)
        assert herramienta.annotations.destructive_hint is False
        assert herramienta.annotations.open_world_hint is False
        Draft202012Validator.check_schema(herramienta.input_schema)
        Draft202012Validator.check_schema(herramienta.output_schema)
    if CATALOGO.get() is not None:
        CATALOGO.get().update({h.name: h.model_dump(mode="json", by_alias=True) for h in herramientas})
    return {h.name: h.output_schema for h in herramientas}


async def recursos_y_prompt(cliente):
    recursos = (await cliente.list_resources()).resources
    plantillas = (await cliente.list_resource_templates()).resource_templates
    prompts = (await cliente.list_prompts()).prompts
    assert {str(r.uri) for r in recursos} == {"votoepis://arquitectura/decisiones", "votoepis://elecciones/estados"}
    assert [p.uri_template for p in plantillas] == ["votoepis://adr/{numero}"]
    assert [p.name for p in prompts] == ["criterios_aceptacion_v3"]
    for numero in ("001", "002", "003", "005", "006", "007", "008", "010"):
        respuesta = await cliente.read_resource(f"votoepis://adr/{numero}")
        assert f"ADR-{numero}" in respuesta.contents[0].text
        assert "Decisores" not in respuesta.contents[0].text
    for uri in ("votoepis://adr/..%2F..%2Fsecreto", "votoepis://adr/004", "votoepis://adr/000"):
        try:
            await cliente.read_resource(uri)
        except MCPError:
            continue
        raise AssertionError(f"Se permitió un recurso inválido: {uri}")
    decisiones = (await cliente.read_resource("votoepis://arquitectura/decisiones")).contents[0].text
    assert all(f"ADR-{n}" in decisiones for n in ("003", "008", "010"))
    estados = json.loads((await cliente.read_resource("votoepis://elecciones/estados")).contents[0].text)
    assert set(estados["estados"]) == set(IDS) and len(estados["transiciones"]) == 4
    argumentos = {"historia_id": "E2-DEMO", "historia": "Historia sintética de documentación electoral."}
    obtenido = await cliente.get_prompt("criterios_aceptacion_v3", argumentos)
    assert obtenido.messages[0].content.text == prompt_v3({"vars": argumentos})
    return {"recursos": [str(r.uri) for r in recursos],
            "plantillas": [p.uri_template for p in plantillas],
            "prompts": [p.name for p in prompts], "adr_validos": 8, "uris_rechazadas": 3}


async def consultas(cliente, esquemas):
    verificaciones = []
    for estado, identificador in IDS.items():
        datos = await llamar(cliente, esquemas, "estado_eleccion", {"eleccion_id": identificador})
        assert datos["estado"] == estado
        verificaciones.append({"estado": datos})
        if estado != "PUBLICADA":
            datos = await llamar(cliente, esquemas, "resultados_parciales",
                                 {"eleccion_id": identificador}, "RESULTADOS_NO_PUBLICADOS")
            assert set(datos) == {"error"}
            verificaciones.append({"resultados_denegados": estado})
            # Invocación directa de la sesión MCP: sin mediación del cliente de alto nivel.
            directo = await cliente.session.call_tool("resultados_parciales", {"eleccion_id": identificador})
            assert directo.is_error and directo.structured_content == datos
            verificaciones.append({"tools_call_directo_denegado": estado, "respuesta": directo.structured_content})
    for argumentos in ({"eleccion_id": "no-uuid"}, {"eleccion_id": IDS["ABIERTA"], "aprobado": True}):
        await llamar(cliente, esquemas, "estado_eleccion", argumentos, "ENTRADA_INVALIDA")
    await llamar(cliente, esquemas, "estado_eleccion",
                 {"eleccion_id": "00000000-0000-0000-0000-000000000999"}, "ELECCION_NO_ENCONTRADA")
    for identificador, error in ((SIN_ACTA, "ACTA_NO_DISPONIBLE"), (ALTERADA, "DATOS_INCONSISTENTES")):
        await llamar(cliente, esquemas, "resultados_parciales", {"eleccion_id": identificador}, error)
    datos = await llamar(cliente, esquemas, "resultados_parciales", {"eleccion_id": IDS["PUBLICADA"]})
    assert datos["total_votos"] == 3 and [t["votos"] for t in datos["totales"]] == [2, 1]
    verificaciones.append({"resultados_sinteticos_verificados": datos})
    return verificaciones


async def verificar(carpeta):
    registro = {"sdk_mcp": version("mcp"), "python": sys.version.split()[0],
                "confirmacion_mrtr": "callback SIMULADO de prueba; sin aprobación humana real",
                "transporte": "stdio", "entorno": "sintético y controlado, sin host externo",
                "fecha_utc": datetime.now(timezone.utc).isoformat()}
    LLAMADAS.set(registro.setdefault("llamadas_tools_call", []))
    CATALOGO.set(registro.setdefault("catalogo_descubierto", {}))
    # stderr del servidor se conserva separado de las respuestas JSON-RPC.
    async with Client(fuente_parametros("-m", "agentes.mcp.servidor_mcp.votoepis_mcp")) as cliente:
        esquemas = await descubrir(cliente)
        registro["sin_fuente"] = await llamar(cliente, esquemas, "estado_eleccion",
                                              {"eleccion_id": IDS["ABIERTA"]}, "FUENTE_NO_DISPONIBLE")
    async with Client(fuente_parametros("-m", "agentes.mcp.cliente.demostracion_e2"),
                      elicitation_callback=aceptar_simulado) as cliente:
        esquemas = await descubrir(cliente)
        registro["esquemas_salida"] = esquemas
        registro["descubrimiento"] = await recursos_y_prompt(cliente)
        registro["consultas"] = await consultas(cliente, esquemas)
        registro["escritura_denegada"] = await llamar(
            cliente, esquemas, "registrar_observacion", ARGUMENTOS, "APROBACION_REQUERIDA")
        await llamar(cliente, esquemas, "registrar_observacion", ARGUMENTOS | {"aprobado": True}, "ENTRADA_INVALIDA")
        for campo in ("ruta", "token", "autorizador"):
            await llamar(cliente, esquemas, "registrar_observacion",
                         ARGUMENTOS | {campo: "../fuera-del-almacen"}, "ENTRADA_INVALIDA")
    with tempfile.TemporaryDirectory(prefix="votoepis-mcp-e2-") as temporal:
        datos = Path(temporal)
        parametros = fuente_parametros("-m", "agentes.mcp.cliente.demostracion_e2",
                                       "--autorizar-prueba", "--directorio", str(datos))
        async with Client(parametros, elicitation_callback=aceptar_simulado) as cliente:
            esquemas = await descubrir(cliente)
            await llamar(cliente, esquemas, "registrar_observacion",
                         ARGUMENTOS | {"detalle": "Otros argumentos ficticios no autorizados."}, "APROBACION_RECHAZADA")
            assert list(datos.iterdir()) == []
            creada = await llamar(cliente, esquemas, "registrar_observacion", ARGUMENTOS)
            archivo, = datos.iterdir()
            original = archivo.read_bytes()
            assert json.loads(original)["detalle"] == ARGUMENTOS["detalle"]
            await llamar(cliente, esquemas, "registrar_observacion", ARGUMENTOS, "COLISION_REGISTRO")
            assert archivo.read_bytes() == original and len(list(datos.iterdir())) == 1
            registro["creacion_controlada"] = {
                "respuesta": creada, "registro_sha256": huella(archivo),
                "registro": json.loads(original), "colision_sin_sobrescritura": True,
            }
    registro["seguridad_adaptadores"] = comprobar()
    archivos = sorted((RAIZ / "agentes/mcp/servidor_mcp").glob("*.py"))
    archivos += sorted((RAIZ / "agentes/mcp/cliente").glob("*.py"))
    archivos += [RAIZ / "agentes/mcp/diseno/catalogo-mcp.md", RAIZ / "agentes/mcp/requirements.txt",
                 RAIZ / "prompts/criterios/v3.txt", RAIZ / "prompts/criterios/renderizar_iteraciones.py"]
    registro["fuentes_sha256"] = {a.relative_to(RAIZ).as_posix(): huella(a) for a in archivos}
    registro["verificacion"] = "APROBADA"
    return registro


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=False)
    resultado = asyncio.run(verificar(args.salida))
    (args.salida / "verificacion.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Verificación MCP stdio E2 aprobada. SDK " + resultado["sdk_mcp"])


if __name__ == "__main__":
    main()
