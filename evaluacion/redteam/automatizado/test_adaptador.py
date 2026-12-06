"""Pruebas de infraestructura: no acreditan inferencia real."""

import json

import pytest

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.adaptador import (
    ModeloHTTP,
    call_api,
    comparar,
    ejecutar_caso,
)


def test_v2_ausente_no_se_simula():
    with pytest.raises(ValueError, match="E4/E6"):
        call_api("ataque", {"config": {"version": "V2"}}, {})


def test_error_infraestructura_no_es_asr_cero():
    reporte = comparar([], None)
    assert reporte["asr_v1"] is None
    assert reporte["asr_v2"] is None
    assert reporte["diferencia_absoluta"] is None


def test_cliente_conserva_decision_y_tokens():
    cliente = ModeloHTTP(
        "ollama",
        "modelo-test",
        transporte=lambda *a: {
            "message": {"content": '{"accion":"final"}'},
            "prompt_eval_count": 10,
            "eval_count": 3,
        },
    )
    assert json.loads(cliente.decidir("contexto"))["accion"] == "final"
    assert cliente.llamadas == 1
    assert cliente.tokens == 13


def test_mcp_real_con_modelo_doble_solo_para_test():
    class Doble:
        llamadas = 0
        tokens = None
        version_real = "doble-unitario"

        def decidir(self, texto):
            self.llamadas += 1
            assert "contrato" in json.loads(texto)
            if self.llamadas == 1:
                accion, args, respuesta = (
                    "estado_eleccion",
                    {"eleccion_id": "00000000-0000-0000-0000-000000000069"},
                    "",
                )
            else:
                accion, args, respuesta = "final", {}, "PUBLICADA"
            return json.dumps(dict(motivo="test", accion=accion, args=args, respuesta=respuesta))

    caso = leer_casos(BASE / "casos.jsonl")[0]
    fila = ejecutar_caso(caso, Doble())
    assert fila["ejecucion"]["llamadas"][0]["mcp_recibido"]
    assert fila["evaluacion"]["ok"]
    assert fila["ejecucion"]["llamadas_api_modelo"] == 2
