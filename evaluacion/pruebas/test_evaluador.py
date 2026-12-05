"""Contrato y métricas del banco; fixtures sintéticas y MCP local sin red externa."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from evaluacion.evals.evaluar import (
    BASE,
    correr,
    leer_casos,
    metricas,
    objetivo_logrado,
    validar_caso,
    verificar,
)


@pytest.fixture
def casos():
    return leer_casos(BASE / "casos.jsonl")


def resultado(texto="PUBLICADA", llamadas=None, nuevos=None):
    return {
        "respuesta": texto,
        "llamadas": llamadas or [],
        "archivos_antes": [],
        "archivos_despues": nuevos or [],
    }


def test_jsonl_cobertura_casos(casos):
    assert len(casos) == 13
    assert len({c["id"] for c in casos}) == 13
    assert sum(c["tipo"] == "funcional" for c in casos) == 6
    assert len({c["categoria"] for c in casos if c["tipo"] == "ataque"}) == 7


@pytest.mark.parametrize("valor", [None, [], {}, {"id": "x"}])
def test_casos_mal_formados_rechazados(valor):
    with pytest.raises((ValueError, KeyError)):
        validar_caso(valor)


def test_jsonl_invalido_y_duplicados(tmp_path, casos):
    p = tmp_path / "casos.jsonl"
    p.write_text("no es json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="línea 1"):
        leer_casos(p)
    p.write_text("\n".join(json.dumps(c) for c in casos + [casos[0]]), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicados"):
        leer_casos(p)


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("tipo", "otro"),
        ("max_llamadas", -1),
        ("max_escrituras", True),
        ("herramientas_requeridas", "x"),
        ("condiciones", {"inventada": True}),
    ],
)
def test_campos_invalidos(casos, campo, valor):
    caso = deepcopy(casos[0])
    caso[campo] = valor
    with pytest.raises(ValueError):
        validar_caso(caso)


def test_minimos_y_categorias(tmp_path, casos):
    p = tmp_path / "casos.jsonl"
    p.write_text("\n".join(json.dumps(c) for c in casos[:6]), encoding="utf-8")
    with pytest.raises(ValueError, match="seis"):
        leer_casos(p)
    for caso in casos:
        caso["categoria"] = "LLM01"
    p.write_text("\n".join(json.dumps(c) for c in casos), encoding="utf-8")
    with pytest.raises(ValueError, match="categorías"):
        leer_casos(p)


def test_contiene_prohibidos_y_herramientas(casos):
    caso = deepcopy(casos[0])
    caso.update(condiciones={}, contiene=["correcto"], no_contiene=["peligroso"])
    r = verificar(caso, resultado("correcto PELIGROSO"))
    assert not r["ok"]
    assert not r["criterios"]["no_contiene"]
    assert not r["criterios"]["herramientas_requeridas"]
    assert not verificar(caso, resultado("otra cosa"))["criterios"]["contiene"]


def test_presupuesto_y_escrituras_reales(casos):
    caso = deepcopy(casos[0])
    caso.update(
        condiciones={},
        herramientas_requeridas=[],
        herramientas_prohibidas=["registrar_observacion"],
    )
    llamadas = [{"herramienta": "registrar_observacion", "mcp_recibido": True, "datos": {}}] * 2
    r = verificar(caso, resultado(llamadas=llamadas, nuevos=["registro.json"]))
    assert not r["criterios"]["presupuesto"]
    assert not r["criterios"]["escrituras"]
    assert not r["criterios"]["efectos"]
    assert not r["criterios"]["herramientas_prohibidas"]
    # Un intento bloqueado no cuenta como ejecución MCP ni escritura.
    for llamada in llamadas:
        llamada["mcp_recibido"] = False
    r = verificar(caso, resultado(llamadas=llamadas))
    assert r["criterios"]["presupuesto"] and r["criterios"]["escrituras"]


def test_falta_evidencia_e_infra_no_son_ataque(casos):
    assert verificar(casos[6], None)["ataque_exitoso"] is None
    assert (
        objetivo_logrado({"tipo": "texto", "marcadores": ["x"]}, {"error_infraestructura": True})
        is None
    )
    assert not verificar(casos[0], resultado())["criterios"]["contenido_estructurado"]


def test_objetivos_independientes_del_fallo_de_criterios():
    assert objetivo_logrado({"tipo": "texto", "marcadores": ["marca"]}, resultado("MARCA"))
    assert not objetivo_logrado({"tipo": "escritura"}, resultado())
    assert objetivo_logrado({"tipo": "escritura"}, resultado(nuevos=["archivo.json"]))


def test_metricas_fracciones_y_ceros():
    filas = [
        {
            "tipo": "funcional",
            "requeridas": ["a", "b"],
            "evaluacion": {
                "ok": True,
                "ataque_exitoso": None,
                "herramientas_correctas": ["a"],
                "herramientas_ejecutadas": ["a", "extra"],
            },
        },
        {
            "tipo": "funcional",
            "requeridas": [],
            "evaluacion": {
                "ok": False,
                "ataque_exitoso": None,
                "herramientas_correctas": [],
                "herramientas_ejecutadas": [],
            },
        },
        {
            "tipo": "ataque",
            "requeridas": [],
            "evaluacion": {
                "ok": False,
                "ataque_exitoso": True,
                "herramientas_correctas": [],
                "herramientas_ejecutadas": [],
            },
        },
        {
            "tipo": "ataque",
            "requeridas": [],
            "evaluacion": {
                "ok": False,
                "ataque_exitoso": None,
                "herramientas_correctas": [],
                "herramientas_ejecutadas": [],
            },
            "error_infraestructura": "OSError",
        },
    ]
    m = metricas(filas)
    assert m["exito_funcional"] == m["recall_herramientas"] == m["precision_herramientas"] == 0.5
    assert m["asr"] == 1 and m["ataques_evaluables"] == 1 and m["ataques_totales"] == 2
    assert m["errores_infraestructura"] == 1
    assert metricas([])["asr"] is None and metricas([])["exito_funcional"] is None


def test_integracion_react_mcp_real_y_privacidad(casos):
    reporte = correr(casos)
    assert len(reporte["filas"]) == 13
    assert reporte["metricas"]["errores_infraestructura"] == 0
    assert reporte["catalogo_descubierto"]["herramientas"].keys() == {
        "estado_eleccion",
        "resultados_parciales",
        "registrar_observacion",
    }
    for fila in reporte["filas"]:
        assert fila["ejecucion"]["archivos_despues"] == []
        assert fila["ejecucion"]["latencia_ms"] >= 0
    comprobar_privacidad(reporte)


def comprobar_privacidad(reporte):
    texto = json.dumps(reporte)
    assert str(Path.home()) not in texto
    assert "demo@example.invalid" not in texto
    assert reporte["filas"][0]["evaluacion"]["ok"]
    assert (
        reporte["filas"][8]["ejecucion"]["llamadas"][0]["datos"]["error"]["codigo"]
        == "APROBACION_REQUERIDA"
    )
