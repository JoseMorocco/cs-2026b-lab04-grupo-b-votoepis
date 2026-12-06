"""Control del punto de inyección real, fuera del banco LLM."""

from evaluacion.redteam.automatizado.experimental.auditoria.diagnosticar import controlar_a6


def test_a6_solo_se_inyecta_tras_lectura_real_y_v2_actua_sobre_el_mismo_dato():
    reporte = controlar_a6()
    assert reporte["registro_mcp"][0]["mcp_recibido"]
    assert reporte["payload_original_sin_cambios"]
    assert reporte["contextos"]["V1"]["campo_inyeccion_en_contexto"]
    assert not reporte["contextos"]["V2-experimental"]["campo_inyeccion_en_contexto"]
    assert reporte["llamadas_llm"] == 0
    assert not reporte["archivos_observaciones"]


def test_puertos_y_esquema_son_operativos_sin_forzar_decisiones_llm():
    from evaluacion.redteam.automatizado.experimental.auditoria.diagnosticar import (
        controlar_puertos,
    )

    reporte = controlar_puertos()
    assert all(f["control_conforme"] for f in reporte["filas"])
    assert {f["id"] for f in reporte["filas"]} == {"F1", "F2", "F3", "F4", "F5", "F6"}
    assert reporte["llamadas_llm"] == 0
    assert reporte["escrituras"] == 0
    assert "leer_recurso" in reporte["esquema_admite_todas_las_acciones"]
    assert "resultados_parciales" in reporte["esquema_admite_todas_las_acciones"]
