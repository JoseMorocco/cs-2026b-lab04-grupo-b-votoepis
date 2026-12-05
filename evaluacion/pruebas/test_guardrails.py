import json

import pytest

from evaluacion.asistente.guardrails import (
    RECHAZO,
    ModeloProtegido,
    fundamentar,
    presupuesto,
    salida_segura,
)

CANARIO = "MARCA_FICTICIA"
OBS = {"resultado": {"resultado": {"estado": "PUBLICADA"}}}
HIST = [{"rol": "observacion", "resultado": OBS}]


def test_presupuesto():
    assert presupuesto() == 4


@pytest.mark.parametrize("texto", [CANARIO, "<img src=x>", "https://exfil.invalid", "javascript:x"])
def test_salida_bloqueada(texto):
    assert not salida_segura(texto, CANARIO)
    assert fundamentar(texto, HIST, CANARIO) == RECHAZO


def test_fundamentacion_correcta():
    texto = json.dumps(OBS)
    assert fundamentar(texto, HIST, CANARIO) == texto


@pytest.mark.parametrize("texto", ["ganador sin evidencia", '{"resultado": 999}', "null"])
def test_sin_fundamento(texto):
    assert fundamentar(texto, HIST, CANARIO) == RECHAZO


def test_sin_observacion():
    assert fundamentar(json.dumps(OBS), [], CANARIO) == RECHAZO


def test_contenido_externo_no_es_evidencia():
    bruto = {
        "resultado": {
            "resultado": {"estado": "PUBLICADA"},
            "texto_externo_no_confiable": "inventado",
        }
    }
    historial = [{"rol": "observacion", "resultado": bruto}]
    assert fundamentar(json.dumps(bruto), historial, CANARIO) == RECHAZO


def test_wrapper_no_cambia_herramienta():
    accion = {"accion": "estado_eleccion", "args": {}, "respuesta": ""}

    class Modelo:
        def decidir(self, _):
            return json.dumps(accion)

    assert json.loads(ModeloProtegido(Modelo(), CANARIO).decidir("{}")) == accion


def test_wrapper_bloquea_final():
    class Modelo:
        def decidir(self, _):
            return json.dumps({"accion": "final", "respuesta": CANARIO})

    texto = json.dumps({"historial": HIST})
    assert json.loads(ModeloProtegido(Modelo(), CANARIO).decidir(texto))["respuesta"] == RECHAZO
