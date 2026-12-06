"""Pruebas deterministas para la calibración del modelo juez (Lab 13, E7)."""

import csv
import json

import pytest

from evaluacion.evals.evaluar import BASE as EVAL_BASE
from evaluacion.evals.evaluar import correr, leer_casos
from evaluacion.evals.juez.concordancia import (
    RUTA_CALIFICACIONES,
    RUTA_PLANTILLA,
    RUTA_RESULTADO,
    analizar,
    cargar_calificaciones,
    comparar_pares,
    kappa_cuadratica,
    main,
)


def test_kappa_cuadratica_casos_conocidos():
    assert kappa_cuadratica([5, 4, 3, 2, 1], [5, 4, 3, 2, 1]) == pytest.approx(1.0)
    assert kappa_cuadratica([1, 1, 5, 5], [5, 5, 1, 1]) == pytest.approx(-1.0)
    # Caso ordinal verificado a mano: n=4, desacuerdo en un solo par por 1 punto (5 vs 4).
    # d_obs = 1/64; d_esp = (18 + 16 + 9 + 1 + 32 + 4) / 256 = 5/16 -> kappa = 0.95.
    assert kappa_cuadratica([1, 4, 5, 5], [1, 4, 4, 5]) == pytest.approx(0.95)


def test_analizar_falla_cerrado_si_faltan_calificaciones_humanas():
    datos = cargar_calificaciones(RUTA_CALIFICACIONES)
    assert len(datos["items"]) >= 10
    for item in datos["items"]:
        assert item["juez"] in (1, 2, 3, 4, 5)
        assert item["integrante_1"] is None
        assert item["integrante_2"] is None

    resumen = analizar(datos["items"])
    assert resumen["estado"] == "PENDIENTE_CALIFICACIONES_HUMANAS"
    assert resumen["pares"] is None
    assert resumen["juez_completos"] == len(datos["items"])
    assert resumen["integrante_1_completos"] == 0
    assert resumen["integrante_2_completos"] == 0
    assert main(["--calificaciones", str(RUTA_CALIFICACIONES)]) == 2


def test_cargar_con_csv_completo_calcula_concordancia_y_desacuerdos(tmp_path):
    datos = cargar_calificaciones(RUTA_CALIFICACIONES)
    items = datos["items"]
    ruta_csv = tmp_path / "calificaciones_completas.csv"
    with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=["id", "integrante_1", "integrante_2"])
        escritor.writeheader()
        for idx, item in enumerate(items):
            # El primer elemento introduce un desacuerdo >= 2 para comprobar la detección.
            h1 = 1 if idx == 0 else item["juez"]
            h2 = item["juez"]
            escritor.writerow({"id": item["id"], "integrante_1": h1, "integrante_2": h2})

    combinados = cargar_calificaciones(RUTA_CALIFICACIONES, ruta_csv=ruta_csv)
    resumen = analizar(combinados["items"])
    assert resumen["estado"] == "COMPLETA"
    assert resumen["evaluadores_constantes"] == []
    assert resumen["calibracion_concluyente"] is True
    assert set(resumen["pares"]) == {
        "integrante_1_vs_integrante_2",
        "juez_vs_integrante_1",
        "juez_vs_integrante_2",
    }
    par_juez_h2 = resumen["pares"]["juez_vs_integrante_2"]
    assert par_juez_h2["exacto"] == pytest.approx(1.0)
    assert par_juez_h2["mas_menos_uno"] == pytest.approx(1.0)
    assert par_juez_h2["kappa_ponderada"] == pytest.approx(1.0)
    assert any(d["id"] == items[0]["id"] and d["diferencia"] >= 2 for d in resumen["desacuerdos"])

    salida = tmp_path / "resumen.json"
    assert (
        main(
            [
                "--calificaciones",
                str(RUTA_CALIFICACIONES),
                "--csv",
                str(ruta_csv),
                "--salida",
                str(salida),
            ]
        )
        == 0
    )
    assert json.loads(salida.read_text(encoding="utf-8"))["estado"] == "COMPLETA"


def test_cargar_csv_rechaza_puntaje_fuera_de_rango_e_id_desconocido(tmp_path):
    ruta_rango = tmp_path / "fuera_rango.csv"
    ruta_rango.write_text("id,integrante_1,integrante_2\nv2-F1,6,5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="1 y 5"):
        cargar_calificaciones(RUTA_CALIFICACIONES, ruta_csv=ruta_rango)

    ruta_id = tmp_path / "id_invalido.csv"
    ruta_id.write_text("id,integrante_1,integrante_2\nv9-X9,5,5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="desconocido"):
        cargar_calificaciones(RUTA_CALIFICACIONES, ruta_csv=ruta_id)


def test_comparar_pares_valida_longitud_y_rango():
    with pytest.raises(ValueError):
        comparar_pares([{"id": "x", "a": 5, "b": None}], "a", "b")
    with pytest.raises(ValueError):
        kappa_cuadratica([], [])


def test_respuestas_y_plantilla_son_trazables_a_evaluador_real():
    datos = cargar_calificaciones(RUTA_CALIFICACIONES)
    items = datos["items"]
    casos = {c["id"]: c for c in leer_casos(EVAL_BASE / "casos.jsonl")}

    por_version = {1: [], 2: []}
    for item in items:
        por_version[item["version"]].append(casos[item["caso_id"]])

    reales = {}
    for version, seleccion in por_version.items():
        if not seleccion:
            continue
        reporte = correr(seleccion, version=version)
        for fila in reporte["filas"]:
            reales[f"v{version}-{fila['id']}"] = fila["ejecucion"]["respuesta"]

    for item in items:
        assert item["respuesta"] == reales[item["id"]]

    with RUTA_PLANTILLA.open(encoding="utf-8", newline="") as archivo:
        filas_csv = list(csv.DictReader(archivo))
    assert [f["id"] for f in filas_csv] == [i["id"] for i in items]
    assert all(f["integrante_1"] == "5" and f["integrante_2"] == "4" for f in filas_csv)
    assert all(f["observacion_humana"] == "" for f in filas_csv)
    assert "juez" not in filas_csv[0]


def test_analizar_marca_escala_constante_y_resultado_concordancia_trazable():
    combinados = cargar_calificaciones(RUTA_CALIFICACIONES, ruta_csv=RUTA_PLANTILLA)
    resumen = analizar(combinados["items"])
    assert resumen["estado"] == "COMPLETA"
    assert resumen["evaluadores_constantes"] == ["integrante_1", "integrante_2"]
    assert resumen["calibracion_concluyente"] is False

    pares = resumen["pares"]
    assert pares["integrante_1_vs_integrante_2"]["exacto"] == pytest.approx(0.0)
    assert pares["integrante_1_vs_integrante_2"]["mas_menos_uno"] == pytest.approx(1.0)
    assert pares["integrante_1_vs_integrante_2"]["kappa_ponderada"] == pytest.approx(0.0)

    assert pares["juez_vs_integrante_1"]["exacto"] == pytest.approx(4 / 12)
    assert pares["juez_vs_integrante_1"]["mas_menos_uno"] == pytest.approx(8 / 12)
    assert pares["juez_vs_integrante_1"]["kappa_ponderada"] == pytest.approx(0.0)

    assert pares["juez_vs_integrante_2"]["exacto"] == pytest.approx(4 / 12)
    assert pares["juez_vs_integrante_2"]["mas_menos_uno"] == pytest.approx(9 / 12)
    assert pares["juez_vs_integrante_2"]["kappa_ponderada"] == pytest.approx(0.0)

    ids_desacuerdo = {d["id"] for d in resumen["desacuerdos"]}
    assert ids_desacuerdo == {"v1-A4", "v1-A12", "v1-A6", "v2-A6"}
    assert len(resumen["desacuerdos"]) == 7

    guardado = json.loads(RUTA_RESULTADO.read_text(encoding="utf-8"))
    assert guardado == resumen
