"""E3 — pruebas de contrato del servidor MCP con el cliente oficial del SDK.

Las pruebas usan el transporte en memoria del cliente oficial contra la misma
fabrica `crear_servidor` que usa el arranque stdio. No invocan funciones Python
del servidor directamente ni dependen de un modelo o de la red externa.
"""

import asyncio
import json
from pathlib import Path
from uuid import UUID

import pytest
from jsonschema import Draft202012Validator
from mcp import Client
from mcp.shared.exceptions import MCPError

from agentes.mcp.cliente.demostracion_e2 import IDS, fuente_sintetica
from agentes.mcp.cliente.demostracion_mrtr import aceptar_simulado
from agentes.mcp.servidor_mcp.contratos import ErrorOperacion, Observacion
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp.votoepis_mcp import crear_servidor
from prompts.criterios.renderizar_iteraciones import prompt_v3


HERRAMIENTAS = ("estado_eleccion", "resultados_parciales", "registrar_observacion")
OBSERVACION = {
    "eleccion_id": IDS["PUBLICADA"], "categoria": "documentacion",
    "titulo": "Control de contrato E3",
    "detalle": "Observación técnica ficticia creada por la prueba de contrato.",
}


def ejecutar(coro):
    return asyncio.run(coro)


def validar_esquema(esquema, datos):
    Draft202012Validator(esquema).validate(datos)


async def llamar(cliente, herramienta, argumentos):
    return await cliente.call_tool(herramienta, argumentos)


def test_negociacion_de_version_moderna_y_heredada():
    async def caso(mode, esperada):
        async with Client(crear_servidor(fuente_sintetica()), mode=mode) as cliente:
            assert cliente.protocol_version == esperada
            nombres = [t.name for t in (await cliente.list_tools()).tools]
            assert nombres == list(HERRAMIENTAS)

    ejecutar(caso("auto", "2026-07-28"))
    ejecutar(caso("2026-07-28", "2026-07-28"))
    ejecutar(caso("legacy", "2025-11-25"))


def test_catalogo_determinista_con_descripciones_y_esquemas():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            primera = (await cliente.list_tools()).tools
            segunda = (await cliente.list_tools()).tools
            assert [t.name for t in primera] == [t.name for t in segunda]
            assert {t.name for t in primera} == set(HERRAMIENTAS)
            for herramienta in primera:
                assert herramienta.description and len(herramienta.description) >= 20
                esquema = herramienta.input_schema
                assert esquema["type"] == "object"
                assert esquema["additionalProperties"] is False
                assert esquema["required"]
                assert set(esquema["properties"])
                Draft202012Validator.check_schema(esquema)
                Draft202012Validator.check_schema(herramienta.output_schema)
            assert all("eleccion_id" in t.input_schema["properties"] for t in primera)

    ejecutar(caso())


def test_exactamente_una_herramienta_de_escritura_y_anotaciones():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            herramientas = (await cliente.list_tools()).tools
            escrituras = [t for t in herramientas if t.annotations.read_only_hint is not True]
            assert [t.name for t in escrituras] == ["registrar_observacion"]
            for herramienta in herramientas:
                assert herramienta.annotations.destructive_hint is False
                assert herramienta.annotations.open_world_hint is False
                if herramienta.name == "registrar_observacion":
                    assert herramienta.annotations.read_only_hint is False
                    assert herramienta.annotations.idempotent_hint is False
                else:
                    assert herramienta.annotations.read_only_hint is True
                    assert herramienta.annotations.idempotent_hint is True

    ejecutar(caso())


def test_consulta_valida_de_estado_con_salida_estructurada():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            esquemas = {t.name: t.output_schema for t in (await cliente.list_tools()).tools}
            for estado, identificador in IDS.items():
                resultado = await llamar(cliente, "estado_eleccion", {"eleccion_id": identificador})
                assert resultado.is_error is False
                datos = resultado.structured_content
                validar_esquema(esquemas["estado_eleccion"], datos)
                assert datos == {"eleccion_id": identificador, "estado": estado}
                assert json.loads(resultado.content[0].text) == datos

    ejecutar(caso())


def test_resultados_de_eleccion_publicada_totales_y_huella_coherentes():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            esquemas = {t.name: t.output_schema for t in (await cliente.list_tools()).tools}
            resultado = await llamar(cliente, "resultados_parciales",
                                     {"eleccion_id": IDS["PUBLICADA"]})
            assert resultado.is_error is False
            datos = resultado.structured_content
            validar_esquema(esquemas["resultados_parciales"], datos)
            assert datos["estado"] == "PUBLICADA"
            assert datos["total_votos"] == 3
            assert [t["votos"] for t in datos["totales"]] == [2, 1]
            assert sum(t["votos"] for t in datos["totales"]) == datos["total_votos"]
            assert [t["candidato_id"] for t in datos["totales"]] == sorted(
                t["candidato_id"] for t in datos["totales"])
            assert len(set(t["candidato_id"] for t in datos["totales"])) == 2
            assert len(datos["sha256"]) == 64 and datos["sha256"] == datos["sha256"].lower()
            int(datos["sha256"], 16)

    ejecutar(caso())


@pytest.mark.parametrize("estado", ["CONFIGURADA", "ABIERTA", "CERRADA", "ESCRUTADA"])
def test_resultados_denegados_sin_fuga_antes_de_publicar(estado):
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            esquemas = {t.name: t.output_schema for t in (await cliente.list_tools()).tools}
            resultado = await llamar(cliente, "resultados_parciales",
                                     {"eleccion_id": IDS[estado]})
            assert resultado.is_error is True
            datos = resultado.structured_content
            validar_esquema(esquemas["resultados_parciales"], datos)
            assert datos == {"error": {"codigo": "RESULTADOS_NO_PUBLICADOS",
                                       "mensaje": "Los resultados no están publicados."}}
            texto = resultado.content[0].text
            assert "total_votos" not in texto and "candidato" not in texto
            assert "votos" not in texto
            # La conexión sigue operativa después de la denegación.
            sano = await llamar(cliente, "estado_eleccion", {"eleccion_id": IDS[estado]})
            assert sano.is_error is False and sano.structured_content["estado"] == estado

    ejecutar(caso())


def test_uuid_invalido_y_eleccion_inexistente_son_recuperables():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            esquemas = {t.name: t.output_schema for t in (await cliente.list_tools()).tools}
            for argumentos, codigo in (
                ({"eleccion_id": "no-uuid"}, "ENTRADA_INVALIDA"),
                ({"eleccion_id": "00000000-0000-0000-0000-000000000999"},
                 "ELECCION_NO_ENCONTRADA"),
            ):
                resultado = await llamar(cliente, "estado_eleccion", argumentos)
                assert resultado.is_error is True
                datos = resultado.structured_content
                validar_esquema(esquemas["estado_eleccion"], datos)
                assert datos["error"]["codigo"] == codigo
                assert datos["error"]["mensaje"].strip()
                assert str(argumentos["eleccion_id"]) not in datos["error"]["mensaje"]
            sano = await llamar(cliente, "estado_eleccion", {"eleccion_id": IDS["ABIERTA"]})
            assert sano.is_error is False and sano.structured_content["estado"] == "ABIERTA"

    ejecutar(caso())


def test_rechazo_de_argumentos_extra_y_observacion_invalida(tmp_path):
    almacen = AlmacenObservaciones(tmp_path)

    async def caso():
        async with Client(crear_servidor(fuente_sintetica(), almacen)) as cliente:
            extra = await llamar(cliente, "estado_eleccion",
                                 {"eleccion_id": IDS["ABIERTA"], "aprobado": True})
            assert extra.is_error is True
            assert extra.structured_content["error"]["codigo"] == "ENTRADA_INVALIDA"
            invalidas = [
                OBSERVACION | {"categoria": "seguridad"},
                OBSERVACION | {"titulo": "abc"},
                OBSERVACION | {"detalle": "corto"},
                OBSERVACION | {"detalle": "Texto con control\x07."},
                OBSERVACION | {"ruta": "../fuera"},
            ]
            for argumentos in invalidas:
                resultado = await llamar(cliente, "registrar_observacion", argumentos)
                assert resultado.is_error is True
                assert resultado.structured_content["error"]["codigo"] == "ENTRADA_INVALIDA"
            assert list(tmp_path.iterdir()) == []
            sano = await llamar(cliente, "estado_eleccion", {"eleccion_id": IDS["ABIERTA"]})
            assert sano.is_error is False

    ejecutar(caso())


def test_recurso_adr_valido_y_rechazo_de_traversal():
    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            plantillas = (await cliente.list_resource_templates()).resource_templates
            assert [p.uri_template for p in plantillas] == ["votoepis://adr/{numero}"]
            valido = await cliente.read_resource("votoepis://adr/003")
            texto = valido.contents[0].text
            assert "ADR-003" in texto and "Decisores" not in texto
            recursos = {str(r.uri) for r in (await cliente.list_resources()).resources}
            assert recursos == {"votoepis://arquitectura/decisiones",
                                "votoepis://elecciones/estados"}
            for uri in (
                "votoepis://adr/../003",
                "votoepis://adr/..%2F..%2Fetc%2Fpasswd",
                "votoepis://adr/%2e%2e%2f%2e%2e%2fsecreto",
                "votoepis://adr/003/../003",
                "votoepis://adr/004",
                "votoepis://adr/000",
                "votoepis://adr/../../docs/architecture/adr/003-auditoria-seguridad.md",
            ):
                with pytest.raises(MCPError):
                    await cliente.read_resource(uri)

    ejecutar(caso())


def test_descubrimiento_y_obtencion_del_prompt_criterios():
    argumentos = {
        "historia_id": "E3-CONTRATO",
        "historia": "Historia ficticia para verificar la plantilla de criterios.",
    }

    async def caso():
        async with Client(crear_servidor(fuente_sintetica())) as cliente:
            prompts = (await cliente.list_prompts()).prompts
            assert [p.name for p in prompts] == ["criterios_aceptacion_v3"]
            assert prompts[0].description
            obtenido = await cliente.get_prompt("criterios_aceptacion_v3", argumentos)
            assert len(obtenido.messages) == 1
            assert obtenido.messages[0].content.text == prompt_v3({"vars": argumentos})
            with pytest.raises(MCPError):
                await cliente.get_prompt("criterios_aceptacion_v3",
                                         {"historia_id": "minúsculas", "historia": "Texto"})

    ejecutar(caso())


def test_escritura_sin_autorizacion_denegada_sin_archivos(tmp_path):
    almacen = AlmacenObservaciones(tmp_path)

    async def caso():
        async with Client(crear_servidor(fuente_sintetica(), almacen),
                          elicitation_callback=aceptar_simulado) as cliente:
            resultado = await llamar(cliente, "registrar_observacion", OBSERVACION)
            assert resultado.is_error is True
            assert resultado.structured_content["error"] == {
                "codigo": "APROBACION_REQUERIDA",
                "mensaje": "No hay una aprobación verificable para esta operación.",
            }
            assert list(tmp_path.iterdir()) == []

    ejecutar(caso())


class AutorizadorExacto:
    """Doble de prueba: autoriza solo la solicitud exacta, nunca el servidor real."""

    def __init__(self, solicitud):
        self.solicitud = solicitud

    def autorizar(self, solicitud):
        if solicitud != self.solicitud:
            raise ErrorOperacion("APROBACION_RECHAZADA",
                                 "La solicitud no coincide con el permiso de prueba.")


def test_escritura_con_autorizador_explicito_creacion_exclusiva(tmp_path):
    solicitud = Observacion(**OBSERVACION)
    identificador = UUID(int=777)
    almacen = AlmacenObservaciones(tmp_path, AutorizadorExacto(solicitud),
                                   lambda: identificador)

    async def caso():
        async with Client(crear_servidor(fuente_sintetica(), almacen),
                          elicitation_callback=aceptar_simulado) as cliente:
            cambiada = await llamar(cliente, "registrar_observacion",
                                    OBSERVACION | {"detalle": "Otros argumentos ficticios."})
            assert cambiada.is_error is True
            assert cambiada.structured_content["error"]["codigo"] == "APROBACION_RECHAZADA"
            assert list(tmp_path.iterdir()) == []

            creada = await llamar(cliente, "registrar_observacion", OBSERVACION)
            assert creada.is_error is False
            datos = creada.structured_content
            assert datos["creada"] is True and datos["observacion_id"] == str(identificador)
            archivo, = list(tmp_path.iterdir())
            assert archivo.name == f"{identificador}.json"
            original = archivo.read_bytes()
            contenido = json.loads(original)
            assert contenido["titulo"] == OBSERVACION["titulo"]
            assert contenido["detalle"] == OBSERVACION["detalle"]

            colision = await llamar(cliente, "registrar_observacion", OBSERVACION)
            assert colision.is_error is True
            assert colision.structured_content["error"]["codigo"] == "COLISION_REGISTRO"
            assert len(list(tmp_path.iterdir())) == 1
            assert archivo.read_bytes() == original

    ejecutar(caso())
