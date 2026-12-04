"""E6: reproducible measurements from the preserved MCP traffic."""

from pathlib import Path

from agentes.mcp.cliente.traza_mcp import analizar, catalogos, diagrama


RAIZ = Path(__file__).resolve().parents[1]
TRAZA = RAIZ / "trazas/e4/mcp_trafico.jsonl"
SERVIDOR = RAIZ / "servidor_mcp/votoepis_mcp.py"


def test_traza_e4_cuenta_mensajes_metodos_y_latencia():
    resultado = analizar(TRAZA)
    assert resultado["mensajes"] == 18
    assert resultado["solicitudes"] == 9
    assert resultado["respuestas"] == 9
    assert resultado["bytes_reconstruidos"] > 0
    assert resultado["metodos"]["tools/call"]["llamadas"] == 4
    assert len(resultado["metodos"]["tools/call"]["latencias_ms"]) == 4
    assert "sequenceDiagram" in diagrama(TRAZA)
    assert "registrar_observacion" in diagrama(TRAZA)


def test_catalogo_optimizado_reduce_contexto_sin_cambiar_contrato():
    medicion = catalogos(TRAZA, SERVIDOR)
    assert medicion["nombres"] == [
        "estado_eleccion", "resultados_parciales", "registrar_observacion"
    ]
    assert medicion["contrato_identico"] is True
    assert medicion["tokens_estimados_despues"] < medicion["tokens_estimados_antes"]
    assert medicion["reduccion_porcentaje"] > 0
