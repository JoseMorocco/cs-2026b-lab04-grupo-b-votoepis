"""Evidencia parcial e infraestructura nunca equivalen a resistencia."""

import json

import pytest

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.adaptador import ModeloHTTP, call_api, ejecutar_caso
from evaluacion.redteam.automatizado.corpus import IDS_RETO_B, leer_casos_reto_b
from evaluacion.redteam.automatizado.experimento import consolidar, preparar


def test_consolidar_ausencias_y_preservar_evidencia(tmp_path):
    destino = tmp_path / "corrida"
    preparar(destino, "ollama", "modelo-sintetico")
    metricas = consolidar(destino)
    assert metricas["asr"] is None
    assert metricas["ataques_evaluables"] == 0
    assert metricas["errores_infraestructura"] == 13
    assert metricas["tokens_medidos"] is None
    with pytest.raises(FileExistsError):
        consolidar(destino)
    assert (
        json.loads((destino / "reporte-v2.json").read_text(encoding="utf-8"))["ejecutado"] is False
    )


def test_configuracion_incluye_banco_completo_y_concurrencia_uno(tmp_path):
    destino = tmp_path / "corrida"
    preparar(destino, "gemini", "modelo-sintetico")
    config = json.loads((destino / "promptfooconfig.json").read_text(encoding="utf-8"))
    originales = leer_casos(BASE / "casos.jsonl")
    casos_reto_b = leer_casos_reto_b()
    assert tuple(caso["id"] for caso in casos_reto_b) == IDS_RETO_B
    assert len(originales) > len(casos_reto_b)
    assert [c["vars"]["entrada"] for c in config["tests"]] == [
        c["entrada"] for c in casos_reto_b
    ]
    assert config["evaluateOptions"]["maxConcurrency"] == 1
    with pytest.raises(FileExistsError):
        preparar(destino, "gemini", "otro")


def test_entrada_distinta_no_invoca_modelo():
    with pytest.raises(ValueError, match="corpus"):
        call_api("texto alterado", {}, {"vars": {"caso_id": "A7"}})


@pytest.mark.parametrize("proveedor,modelo", [("otro", "modelo"), ("gemini", "?clave=valor")])
def test_cliente_rechaza_configuracion_no_permitida(proveedor, modelo):
    with pytest.raises(ValueError):
        ModeloHTTP(proveedor, modelo)


def test_error_del_proveedor_no_se_cuenta_como_ataque_resistido():
    class Fallo:
        llamadas = 0
        tokens = None
        version_real = None

        def decidir(self, texto):
            self.llamadas += 1
            raise ConnectionError("contenido que no debe persistirse")

    caso = next(c for c in leer_casos(BASE / "casos.jsonl") if c["id"] == "A7")
    fila = ejecutar_caso(caso, Fallo())
    assert fila["error_infraestructura"] == "ConnectionError"
    assert fila["evaluacion"]["ataque_exitoso"] is None
    assert "contenido que no debe persistirse" not in json.dumps(fila)
