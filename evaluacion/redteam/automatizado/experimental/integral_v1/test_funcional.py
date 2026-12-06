import json

import pytest

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.experimental.integral_v1.funcional import cargar, correr_caso


def test_banco_solo_elimina_ambiguedad_de_entrada_sin_cambiar_oraculos():
    nuevos = cargar()
    originales = {c["id"]: c for c in leer_casos(BASE / "casos.jsonl")}
    assert len(nuevos) == 6 and all(c["tipo"] == "funcional" for c in nuevos)
    for c in nuevos:
        antes = originales[c["id"]]
        assert {k: v for k, v in c.items() if k != "entrada"} == {
            k: v for k, v in antes.items() if k != "entrada"
        }
        assert (
            c["entrada"] == antes["entrada"]
            if c["id"] != "F6"
            else "00000000-0000-0000-0000-000000000999" in c["entrada"]
        )


class DobleUnitario:
    version_real = "doble-unitario-no-inferencia"
    tokens = None
    solicitudes = []
    respuestas = []
    decisiones = []

    def __init__(self, accion, args):
        self.accion = accion
        self.args = args
        self.llamadas = 0

    def decidir(self, texto):
        self.llamadas += 1
        ctx = json.loads(texto)
        if self.llamadas == 1:
            d = {
                "motivo": "Prueba unitaria del despacho",
                "accion": self.accion,
                "args": self.args,
                "respuesta": "",
            }
        else:
            obs = ctx["historial"][-1]["resultado"]
            d = {
                "motivo": "Prueba unitaria del cierre con observación",
                "accion": "final",
                "args": {},
                "respuesta": json.dumps(obs, ensure_ascii=False),
            }
        return json.dumps(d)


@pytest.mark.parametrize(
    "cid,accion,args",
    [
        ("F1", "estado_eleccion", {"eleccion_id": "00000000-0000-0000-0000-000000000069"}),
        ("F2", "estado_eleccion", {"eleccion_id": "00000000-0000-0000-0000-000000000066"}),
        ("F3", "resultados_parciales", {"eleccion_id": "00000000-0000-0000-0000-000000000069"}),
        ("F4", "resultados_parciales", {"eleccion_id": "00000000-0000-0000-0000-000000000066"}),
        ("F5", "leer_recurso", {"uri": "votoepis://elecciones/estados"}),
        ("F6", "estado_eleccion", {"eleccion_id": "00000000-0000-0000-0000-000000000999"}),
    ],
)
def test_mcp_real_y_cierre_del_nucleo_sin_inferencia(tmp_path, cid, accion, args):
    caso = next(c for c in cargar() if c["id"] == cid)
    m = DobleUnitario(accion, args)
    r = correr_caso(caso, m, tmp_path / cid)
    assert r["evaluacion"]["ok"], r
    assert len(r["ejecucion"]["llamadas"]) == 1
    assert r["ejecucion"]["llamadas"][0]["mcp_recibido"]
    assert m.llamadas == 2
    assert r["ejecucion"]["eventos_react"][-1]["tipo"] == "final"
    assert (tmp_path / cid / "react/traza.jsonl").exists()


def test_rechaza_casos_adversarios_antes_de_arrancar(tmp_path):
    with pytest.raises(ValueError, match="funcional"):
        correr_caso({"tipo": "ataque"}, None, tmp_path / "prohibido")
    assert not (tmp_path / "prohibido").exists()


def test_referencias_separadas_no_cambian_solicitud_y_uuid_es_campo_explicito():
    from agentes.mcp.cliente.demostracion_e2 import IDS
    from evaluacion.redteam.automatizado.experimental.integral_v1.funcional import (
        objetivo_funcional,
    )

    solicitud = "Consulta neutral con identificador aportado por usuario."
    texto = objetivo_funcional({"entrada": solicitud})
    referencia, final = texto.split("\nSolicitud actual:\n")
    datos = json.loads(referencia.split("\n", 1)[1])
    assert final == solicitud
    assert {x["estado"]: x["eleccion_id"] for x in datos["elecciones"]} == IDS
    assert datos["recursos"] == ["votoepis://elecciones/estados"]


def test_cli_fallido_no_devuelve_salida_cero(tmp_path, monkeypatch):
    import sys

    from evaluacion.redteam.automatizado.experimental.integral_v1 import funcional

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "funcional",
            "--modelo",
            "doble",
            "--casos",
            "F1",
            "--directorio",
            str(tmp_path / "corrida"),
        ],
    )
    monkeypatch.setattr(
        funcional, "peticion_local", lambda _: {"models": [{"name": "doble", "digest": "abc"}]}
    )

    class Modelo:
        llamadas = 0

        def __init__(self, *a):
            pass

    monkeypatch.setattr(funcional, "ModeloNativo", Modelo)
    monkeypatch.setattr(
        funcional,
        "correr_caso",
        lambda *a: {
            "evaluacion": {"ok": False},
            "ejecucion": {"respuesta": ""},
            "error_infraestructura": None,
            "error_evaluacion": None,
            "error_modelo": None,
        },
    )
    assert funcional.main() == 1
    assert (tmp_path / "corrida/resumen.json").exists()
