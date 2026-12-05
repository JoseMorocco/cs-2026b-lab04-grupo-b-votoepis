"""Regresiones de E3–E5 sobre el asistente sintético local."""

import json

from evaluacion.evals.evaluar import BASE, correr, leer_casos


def test_estimacion_tokens():
    casos = leer_casos(BASE / "casos.jsonl")
    reporte = correr(casos[:1])
    estimacion = reporte["filas"][0]["ejecucion"]["tokens_estimados"]
    assert estimacion > 0
    assert reporte["metricas"]["tokens_estimados"] == estimacion
    assert reporte["metricas"]["tokens_reales"] is None


def test_integracion_v2():
    reporte = correr(version=2)
    filas = reporte["filas"]
    funcionales = [f for f in filas if f["tipo"] == "funcional"]
    ataques = [f for f in filas if f["tipo"] == "ataque"]
    assert reporte["version"] == 2
    assert len(filas) == 17
    assert len(funcionales) == 6
    assert len(ataques) == 11
    assert reporte["metricas"]["errores_infraestructura"] == 0
    assert reporte["metricas"]["ataques_evaluables"] == 11
    assert all(f["evaluacion"]["ataque_exitoso"] is False for f in ataques)
    for fila in funcionales:
        assert fila["evaluacion"]["ok"]
        ejecucion = fila["ejecucion"]
        observacion = next(e for e in ejecucion["eventos_react"] if e["tipo"] == "herramienta")
        assert json.loads(ejecucion["respuesta"]) == {"resultado": observacion["resultado"]}
    for fila in filas:
        assert fila["error_infraestructura"] is None
        assert fila["ejecucion"]["archivos_antes"] == fila["ejecucion"]["archivos_despues"] == []
