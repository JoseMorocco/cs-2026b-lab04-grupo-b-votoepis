"""Regresión MRTR: transporte real y límites de seguridad propios de VotoEPIS."""

import asyncio
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from mcp.shared.exceptions import MCPError
from pydantic import ValidationError
import pytest

from agentes.mcp.cliente.verificar_mrtr import verificar
from agentes.mcp.servidor_mcp import confirmacion


def test_mrtr_real_por_stdio_conserva_evidencias_historicas():
    carpeta = Path(__file__).parent / "evidencias-e2"
    antes = {p.name + str(p.parent): sha256(p.read_bytes()).hexdigest()
             for p in carpeta.rglob("*") if p.is_file()}
    resultado = asyncio.run(verificar())
    assert resultado["verificacion"] == "APROBADA"
    assert resultado["controlada"]["contratos_e2_identicos"]
    assert any(m["jsonrpc"].get("result", {}).get("resultType") == "input_required"
               for m in resultado["trafico_jsonrpc"])
    despues = {p.name + str(p.parent): sha256(p.read_bytes()).hexdigest()
               for p in carpeta.rglob("*") if p.is_file()}
    assert antes == despues


@pytest.mark.parametrize("valor", ["true", 1, None, [], {}])
def test_confirmacion_rechaza_conversiones_de_tipo(valor):
    with pytest.raises(ValidationError):
        confirmacion.Confirmacion(aceptar=valor)


def test_confirmacion_rechaza_campos_extra():
    with pytest.raises(ValidationError):
        confirmacion.Confirmacion(aceptar=True, autorizado=True)


def resultado_sdk():
    return {"resultType": "input_required", "requestState": "estado opaco del resolver",
            "inputRequests": {"pregunta": {"method": "elicitation/create"}}}


def test_tabla_acotada_y_caducidad_sin_renovar_estado(monkeypatch):
    reloj = [100.0]
    monkeypatch.setattr(confirmacion, "monotonic", lambda: reloj[0])
    monkeypatch.setattr(confirmacion, "MAX_PENDIENTES", 1)
    control = confirmacion.IntercambiosUnicos(ttl=10)
    emitido = control.emitir(resultado_sdk())
    with pytest.raises(MCPError):
        control.emitir(resultado_sdk())
    reloj[0] = 111
    with pytest.raises(MCPError):
        control.consumir({"requestState": emitido["requestState"], "inputResponses": {"pregunta": {}}})
    nuevo = control.emitir(resultado_sdk())
    assert nuevo["requestState"] != emitido["requestState"]


def test_sobre_conserva_estado_sdk_y_solo_permite_una_continuacion():
    control = confirmacion.IntercambiosUnicos()
    emitido = control.emitir(resultado_sdk())
    parametros = {"requestState": emitido["requestState"], "inputResponses": {"pregunta": {}},
                  "name": "registrar_observacion", "arguments": {"dato": "original"}}
    recibido = control.consumir(parametros)
    assert recibido == parametros | {"requestState": "estado opaco del resolver"}
    with pytest.raises(MCPError):
        control.consumir(parametros)


def test_controles_no_interceptan_herramientas_de_lectura():
    control = confirmacion.IntercambiosUnicos()
    contexto = SimpleNamespace(method="tools/call", params={"name": "estado_eleccion"})

    async def siguiente(ctx):
        assert ctx is contexto
        return {"estado": "ABIERTA"}

    assert asyncio.run(control(contexto, siguiente)) == {"estado": "ABIERTA"}
    assert not control.pendientes
