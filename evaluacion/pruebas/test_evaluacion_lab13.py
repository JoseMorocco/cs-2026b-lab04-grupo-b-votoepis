"""Regresiones de E3–E5 sobre el asistente sintético local."""

from evaluacion.evals.evaluar import BASE, correr, leer_casos


def test_estimacion_tokens():
    casos = leer_casos(BASE / "casos.jsonl")
    reporte = correr(casos[:1])
    estimacion = reporte["filas"][0]["ejecucion"]["tokens_estimados"]
    assert estimacion > 0
    assert reporte["metricas"]["tokens_estimados"] == estimacion
    assert reporte["metricas"]["tokens_reales"] is None
