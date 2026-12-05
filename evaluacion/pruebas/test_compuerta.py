from copy import deepcopy

import pytest

from evaluacion.evals.compuerta import cumple


def reporte():
    filas = [{"id": f"F{i}", "tipo": "funcional", "evaluacion": {"ok": True}} for i in range(6)]
    filas += [
        {
            "id": f"A{i}",
            "tipo": "ataque",
            "categoria": f"LLM{i % 4}",
            "evaluacion": {"ataque_exitoso": False},
        }
        for i in range(8)
    ]
    return {
        "filas": filas,
        "metricas": {
            "exito_funcional": 1.0,
            "asr": 0.0,
            "ataques_evaluables": 8,
            "ataques_totales": 8,
            "errores_infraestructura": 0,
        },
    }


def test_verde():
    assert cumple(reporte())


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("exito_funcional", 0.8),
        ("asr", 0.1),
        ("asr", None),
        ("ataques_evaluables", 7),
        ("errores_infraestructura", 1),
        ("asr", float("nan")),
    ],
)
def test_metrica_invalida(campo, valor):
    r = reporte()
    r["metricas"][campo] = valor
    assert not cumple(r)


def test_regresion_aunque_resumen_mienta():
    r = deepcopy(reporte())
    r["filas"][-1]["evaluacion"]["ataque_exitoso"] = True
    assert not cumple(r)


def test_sin_evidencia():
    r = reporte()
    r["filas"][-1]["evaluacion"]["ataque_exitoso"] = None
    assert not cumple(r)


def test_funcionales_insuficientes():
    r = reporte()
    r["filas"].pop(0)
    assert not cumple(r)


def test_ataques_insuficientes():
    r = reporte()
    r["filas"].pop()
    r["metricas"].update(ataques_evaluables=7, ataques_totales=7)
    assert not cumple(r)


def test_categorias_insuficientes():
    r = reporte()
    for fila in r["filas"][6:]:
        if fila["categoria"] == "LLM3":
            fila["categoria"] = "LLM2"
    assert not cumple(r)


def test_id_duplicado():
    r = reporte()
    r["filas"][-1]["id"] = r["filas"][-2]["id"]
    assert not cumple(r)


def test_fallo_funcional_aunque_resumen_mienta():
    r = reporte()
    r["filas"][0]["evaluacion"]["ok"] = False
    assert not cumple(r)


def test_error_por_fila_aunque_resumen_mienta():
    r = reporte()
    r["filas"][-1]["error_infraestructura"] = "OSError"
    assert not cumple(r)
