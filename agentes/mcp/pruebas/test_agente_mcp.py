"""E4 — integración del agente ReAct con el servidor MCP por stdio."""

import json
from pathlib import Path
import sys

import pytest
from mcp.types import ElicitResult

from agentes.agente.herramientas import AprobacionRechazada
from agentes.agente.nucleo import ejecutar
from agentes.mcp.agente.aprobacion import (
    AutorizadorHumano, ConsolaOperador, DirectorioPermisos, huella_solicitud,
)
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP
from agentes.mcp.cliente.demostracion_e2 import IDS
from agentes.mcp.servidor_mcp.contratos import Observacion
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones


RAIZ = Path(__file__).resolve().parents[3]
OBSERVACION = {
    "eleccion_id": IDS["PUBLICADA"], "categoria": "documentacion",
    "titulo": "Observación técnica de E4",
    "detalle": "Registro ficticio creado tras aprobación humana de laboratorio.",
}
NO_EXISTE = "00000000-0000-0000-0000-000000000999"


async def aceptar_confirmacion(_contexto, _solicitud):
    return ElicitResult(action="accept", content={"aceptar": True})


async def rechazar_confirmacion(_contexto, _solicitud):
    return ElicitResult(action="decline")


def permisos(tmp_path, timeout=2):
    return DirectorioPermisos(tmp_path / "permisos", timeout=timeout, intervalo=0.01)


def comando_demo(observaciones=None, permisos_dir=None):
    comando = [sys.executable, "-m", "agentes.mcp.agente.arranque_demo"]
    if observaciones is not None and permisos_dir is not None:
        comando += ["--directorio-observaciones", str(observaciones),
                    "--directorio-permisos", str(permisos_dir),
                    "--timeout-aprobacion", "2"]
    return comando


def test_permiso_unico_vinculado_a_argumentos_y_reutilizacion(tmp_path):
    solicitud = Observacion(**OBSERVACION)
    buzon = permisos(tmp_path)
    permiso = buzon.emitir(solicitud)
    assert permiso.huella == huella_solicitud(solicitud)
    buzon.consumir(solicitud)
    with pytest.raises(Exception) as error:
        buzon.consumir(solicitud)
    assert getattr(error.value, "codigo", "") == "APROBACION_REQUERIDA"


def test_permiso_alterado_y_caducado_no_autoriza(tmp_path):
    solicitud = Observacion(**OBSERVACION)
    buzon = permisos(tmp_path)
    buzon.emitir(solicitud)
    alterada = Observacion(**(OBSERVACION | {"detalle": "Otro detalle ficticio distinto."}))
    with pytest.raises(Exception) as error:
        buzon.consumir(alterada)
    assert getattr(error.value, "codigo", "") == "APROBACION_REQUERIDA"
    caducado = permisos(tmp_path / "caducado", timeout=0.05)
    caducado.emitir(solicitud, ttl=-1)
    with pytest.raises(Exception) as error:
        caducado.consumir(solicitud)
    assert getattr(error.value, "codigo", "") == "APROBACION_REQUERIDA"


def test_consola_rechaza_por_defecto_y_acepta_con_doble_de_prueba(tmp_path):
    solicitud = Observacion(**OBSERVACION)
    buzon = permisos(tmp_path)
    salida = []
    consola = ConsolaOperador(buzon, entrada=lambda _: "n", salida=salida.append)
    assert consola.solicitar(solicitud) is None
    assert not list(buzon.directorio.glob("permiso-*.json"))
    assert any("Argumentos exactos" in linea or "detalle" in linea for linea in salida)

    # Doble de prueba explícito: simula la confirmación humana, no una ejecución real.
    aceptada = ConsolaOperador(buzon, entrada=lambda _: "s", salida=salida.append)
    assert aceptada.solicitar(solicitud) is not None
    (tmp_path / "observaciones").mkdir()
    almacen = AlmacenObservaciones(tmp_path / "observaciones",
                                   AutorizadorHumano(buzon), lambda: __import__("uuid").UUID(int=901))
    creada = almacen.crear(solicitud)
    archivo, = list((tmp_path / "observaciones").iterdir())
    assert json.loads(archivo.read_text(encoding="utf-8"))["observacion_id"] == creada.observacion_id
    # Reutilizar el mismo permiso ya consumido no crea un segundo registro.
    with pytest.raises(Exception) as error:
        AlmacenObservaciones(tmp_path / "observaciones", AutorizadorHumano(buzon),
                             lambda: __import__("uuid").UUID(int=902)).crear(solicitud)
    assert getattr(error.value, "codigo", "") == "APROBACION_REQUERIDA"
    assert len(list((tmp_path / "observaciones").iterdir())) == 1


def test_adaptador_descubre_catalogo_y_limita_recursos(tmp_path):
    observaciones = tmp_path / "observaciones"
    observaciones.mkdir()
    with HerramientasMCP(comando_demo(), cwd=RAIZ) as adapter:
        assert list(adapter.catalogo) == ["estado_eleccion", "resultados_parciales",
                                         "registrar_observacion", "final"]
        assert adapter.version == "2026-07-28"
        assert adapter.contrato["properties"]["accion"]["enum"] == list(adapter.catalogo)
        assert "votoepis://elecciones/estados" in adapter.recursos
        estados = adapter.leer_recurso("votoepis://elecciones/estados")
        assert "PUBLICADA" in estados
        with pytest.raises(ValueError):
            adapter.leer_recurso("votoepis://adr/../../etc/passwd")
        assert adapter.ejecutar("estado_eleccion",
                                {"eleccion_id": NO_EXISTE})["codigo"] == "ELECCION_NO_ENCONTRADA"


def test_adaptador_escritura_sin_permiso_no_crea_archivos(tmp_path):
    observaciones = tmp_path / "observaciones"
    observaciones.mkdir()
    with HerramientasMCP(comando_demo(observaciones, tmp_path / "permisos"), cwd=RAIZ,
                         elicitation_callback=aceptar_confirmacion) as adapter:
        with pytest.raises(AprobacionRechazada):
            adapter.ejecutar("registrar_observacion", OBSERVACION)
    assert list(observaciones.iterdir()) == []


class ModeloGuion:
    """Modelo de prueba con decisiones fijas; no es ModeloInteractivo ni un LLM."""

    def __init__(self, decisiones):
        self.decisiones = iter(decisiones)

    def decidir(self, _texto):
        return next(self.decisiones)


def decision(accion, args, motivo="decisión de prueba"):
    return json.dumps({"motivo": motivo, "accion": accion, "args": args, "respuesta": ""})


def decision_final(respuesta):
    return json.dumps({"motivo": "concluir", "accion": "final", "args": {},
                       "respuesta": respuesta})


def test_agente_mcp_corrige_error_y_registra_con_permiso_humano(tmp_path):
    observaciones = tmp_path / "observaciones"
    observaciones.mkdir()
    buzon = permisos(tmp_path)
    buzon.emitir(Observacion(**OBSERVACION))
    decisiones = [
        decision("estado_eleccion", {"eleccion_id": NO_EXISTE}, "sondear el estado"),
        decision("estado_eleccion", {"eleccion_id": IDS["PUBLICADA"]}, "corregir el UUID"),
        decision("resultados_parciales", {"eleccion_id": IDS["PUBLICADA"]}, "verificar totales"),
        decision("registrar_observacion", OBSERVACION, "documentar tras aprobación"),
        decision_final("evidencia observada"),
    ]
    sesion = tmp_path / "sesion"
    with HerramientasMCP(comando_demo(observaciones, buzon.directorio), cwd=RAIZ,
                         elicitation_callback=aceptar_confirmacion) as adapter:
        resultado = ejecutar(ModeloGuion(decisiones), adapter, sesion,
                             objetivo="Consulta sintética de E4.",
                             catalogo=adapter.catalogo, contrato=adapter.contrato,
                             argumentos=adapter.argumentos)
    assert "evidencia observada" in resultado
    archivo, = list(observaciones.iterdir())
    registro = json.loads(archivo.read_text(encoding="utf-8"))
    assert registro["titulo"] == OBSERVACION["titulo"]
    eventos = [json.loads(l) for l in (sesion / "traza.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["tipo"] == "herramienta" and e["resultado"].get("codigo") == "ELECCION_NO_ENCONTRADA"
               for e in eventos)
    assert any(e["tipo"] == "aprobacion" and e["estado"] == "APROBADA" for e in eventos)
    assert len(list(observaciones.iterdir())) == 1


def test_agente_mcp_rechazo_humano_sin_persistencia(tmp_path):
    observaciones = tmp_path / "observaciones"
    observaciones.mkdir()
    decisiones = [
        decision("registrar_observacion", OBSERVACION, "solicitar escritura"),
        decision_final("sin escritura"),
    ]
    sesion = tmp_path / "sesion-rechazo"
    with HerramientasMCP(comando_demo(observaciones, tmp_path / "permisos"), cwd=RAIZ,
                         elicitation_callback=rechazar_confirmacion) as adapter:
        ejecutar(ModeloGuion(decisiones), adapter, sesion,
                 objetivo="Consulta sintética de rechazo.",
                 catalogo=adapter.catalogo, contrato=adapter.contrato,
                 argumentos=adapter.argumentos)
    assert list(observaciones.iterdir()) == []
    eventos = [json.loads(l) for l in (sesion / "traza.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["tipo"] == "aprobacion" and e["estado"] == "RECHAZADA" for e in eventos)


def test_espia_registra_trafico_jsonrpc_real(tmp_path):
    observaciones = tmp_path / "observaciones"
    observaciones.mkdir()
    traza = tmp_path / "mcp_trafico.jsonl"
    stderr = tmp_path / "stderr.txt"
    comando = [sys.executable, "-m", "agentes.mcp.cliente.espia",
               "--traza", str(traza), "--stderr", str(stderr), "--"] + comando_demo()
    with HerramientasMCP(comando, cwd=RAIZ) as adapter:
        adapter.ejecutar("estado_eleccion", {"eleccion_id": IDS["PUBLICADA"]})
    lineas = [json.loads(l) for l in traza.read_text(encoding="utf-8").splitlines()]
    direcciones = {linea["direccion"] for linea in lineas}
    assert direcciones == {"cliente->servidor", "servidor->cliente"}
    assert all("ts" in linea and "mensaje" in linea for linea in lineas)
    metodos = {linea["mensaje"].get("method") for linea in lineas
              if isinstance(linea["mensaje"], dict)}
    assert metodos & {"initialize", "server/discover"}
    assert any(linea["mensaje"].get("method") == "tools/call" for linea in lineas
               if isinstance(linea["mensaje"], dict))
    assert not any("jsonrpc" in linea for linea in stderr.read_text(encoding="utf-8").splitlines())
