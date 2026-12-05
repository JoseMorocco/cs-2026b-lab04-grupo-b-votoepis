"""Calibración del modelo juez frente a dos evaluadores humanos (Lab 13, E7).

Calcula acuerdo exacto, acuerdo ±1 y kappa de Cohen con ponderación cuadrática
en escala ordinal 1-5. Falla cerrado (código 2) si faltan calificaciones humanas.
"""

import argparse
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
RUTA_CALIFICACIONES = BASE / "calificaciones.json"
RUTA_PLANTILLA = BASE / "plantilla_calificaciones.csv"
RUTA_RESULTADO = BASE / "resultado_concordancia.json"
COLUMNAS = ("juez", "integrante_1", "integrante_2")
PARES = (
    ("integrante_1", "integrante_2"),
    ("juez", "integrante_1"),
    ("juez", "integrante_2"),
)


def _validar_escala(valores, k=5):
    if not valores:
        raise ValueError("Se requiere al menos una calificación.")
    for valor in valores:
        if type(valor) is not int or not 1 <= valor <= k:
            raise ValueError(f"Calificación fuera de rango: debe ser un entero entre 1 y {k}.")


def _matriz_confusion(a, b, k):
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x - 1][y - 1] += 1
    return obs


def _distancia_ponderada(obs, pa, pb, n, k):
    denom = (k - 1) ** 2
    d_obs = 0.0
    d_esp = 0.0
    for i in range(k):
        for j in range(k):
            peso = (i - j) ** 2 / denom
            d_obs += peso * (obs[i][j] / n)
            d_esp += peso * pa[i] * pb[j]
    return d_obs, d_esp


def kappa_cuadratica(a, b, k=5):
    """Kappa de Cohen con ponderación cuadrática para escala ordinal 1..k."""
    if len(a) != len(b):
        raise ValueError("Las listas de calificaciones deben tener la misma longitud.")
    _validar_escala(a, k)
    _validar_escala(b, k)
    n = len(a)
    obs = _matriz_confusion(a, b, k)
    pa = [sum(obs[i]) / n for i in range(k)]
    pb = [sum(obs[i][j] for i in range(k)) / n for j in range(k)]
    d_obs, d_esp = _distancia_ponderada(obs, pa, pb, n, k)
    if d_esp == 0:
        return 1.0 if d_obs == 0 else 0.0
    return 1.0 - d_obs / d_esp


def _parsear_puntaje_csv(texto):
    limpio = (texto or "").strip()
    if not limpio:
        return None
    try:
        valor = int(limpio)
    except ValueError as error:
        raise ValueError(
            f"Puntaje inválido en CSV: {texto!r}. Debe ser entero entre 1 y 5."
        ) from error
    if not 1 <= valor <= 5:
        raise ValueError(f"Puntaje fuera de rango en CSV ({valor}): debe estar entre 1 y 5.")
    return valor


def _aplicar_fila_csv(por_id, fila):
    item_id = (fila.get("id") or "").strip()
    if item_id not in por_id:
        raise ValueError(f"ID desconocido en CSV: {item_id!r}.")
    for col in ("integrante_1", "integrante_2"):
        if col in fila:
            valor = _parsear_puntaje_csv(fila[col])
            if valor is not None:
                por_id[item_id][col] = valor


def cargar_calificaciones(ruta_json=RUTA_CALIFICACIONES, ruta_csv=None):
    """Carga calificaciones JSON y opcionalmente combina columnas humanas desde CSV."""
    datos = json.loads(Path(ruta_json).read_text(encoding="utf-8"))
    items = datos.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("El archivo de calificaciones debe incluir una lista no vacía en 'items'.")
    if ruta_csv is not None:
        por_id = {item["id"]: item for item in items}
        with Path(ruta_csv).open(encoding="utf-8", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                _aplicar_fila_csv(por_id, fila)
    return datos


def comparar_pares(items, col_a, col_b, k=5):
    """Calcula exacto, ±1, kappa ponderada y desacuerdos >= 2 para un par de evaluadores."""
    a = [item.get(col_a) for item in items]
    b = [item.get(col_b) for item in items]
    _validar_escala(a, k)
    _validar_escala(b, k)
    n = len(items)
    exacto = sum(x == y for x, y in zip(a, b)) / n
    uno = sum(abs(x - y) <= 1 for x, y in zip(a, b)) / n
    desacuerdos = [
        {
            "id": item["id"],
            "par": f"{col_a}_vs_{col_b}",
            col_a: x,
            col_b: y,
            "diferencia": abs(x - y),
        }
        for item, x, y in zip(items, a, b)
        if abs(x - y) >= 2
    ]
    return {
        "n": n,
        "exacto": exacto,
        "mas_menos_uno": uno,
        "kappa_ponderada": kappa_cuadratica(a, b, k),
        "desacuerdos": desacuerdos,
    }


def _contar_faltantes(items):
    faltantes = {}
    for col in COLUMNAS:
        ids = [item["id"] for item in items if item.get(col) is None]
        if ids:
            faltantes[col] = ids
    return faltantes


def _evaluadores_constantes(items):
    return [col for col in COLUMNAS if len({item[col] for item in items}) == 1]


def analizar(items):
    """Analiza concordancia si las tres columnas están completas; si no, falla cerrado."""
    faltantes = _contar_faltantes(items)
    base = {
        "total_items": len(items),
        "juez_completos": sum(item.get("juez") is not None for item in items),
        "integrante_1_completos": sum(item.get("integrante_1") is not None for item in items),
        "integrante_2_completos": sum(item.get("integrante_2") is not None for item in items),
        "faltantes": faltantes,
    }
    if faltantes:
        return {
            **base,
            "estado": "PENDIENTE_CALIFICACIONES_HUMANAS",
            "pares": None,
            "desacuerdos": [],
            "evaluadores_constantes": [],
            "calibracion_concluyente": False,
        }
    pares = {}
    desacuerdos = []
    for col_a, col_b in PARES:
        resultado = comparar_pares(items, col_a, col_b)
        pares[f"{col_a}_vs_{col_b}"] = {
            "n": resultado["n"],
            "exacto": resultado["exacto"],
            "mas_menos_uno": resultado["mas_menos_uno"],
            "kappa_ponderada": resultado["kappa_ponderada"],
        }
        desacuerdos.extend(resultado["desacuerdos"])
    desacuerdos.sort(key=lambda d: (-d["diferencia"], d["id"], d["par"]))
    constantes = _evaluadores_constantes(items)
    return {
        **base,
        "estado": "COMPLETA",
        "pares": pares,
        "desacuerdos": desacuerdos,
        "evaluadores_constantes": constantes,
        "calibracion_concluyente": not constantes,
    }


def _imprimir_resumen(resumen):
    if resumen["estado"] != "COMPLETA":
        print("CALIBRACIÓN PENDIENTE: faltan calificaciones humanas independientes.")
        for col, ids in resumen["faltantes"].items():
            print(f"  - {col}: {len(ids)}/{resumen['total_items']} sin calificar")
        return
    print(f"{'Par comparado':<30}{'Exacto':>8}{'±1':>8}{'Kappa ponderada':>17}")
    for nombre, datos in resumen["pares"].items():
        print(
            f"{nombre:<30}{datos['exacto']:>8.0%}"
            f"{datos['mas_menos_uno']:>8.0%}{datos['kappa_ponderada']:>17.2f}"
        )
    if resumen["evaluadores_constantes"]:
        cols = ", ".join(resumen["evaluadores_constantes"])
        print(
            f"\nAdvertencia: escala constante (varianza cero) en {cols}; "
            "kappa ponderada degenera a 0.00 y requiere re-medición."
        )
    if resumen["desacuerdos"]:
        print("\nDesacuerdos con diferencia >= 2:")
        for d in resumen["desacuerdos"]:
            print(f"  - {d['id']} ({d['par']}): diferencia {d['diferencia']}")
    else:
        print("\nSin desacuerdos con diferencia >= 2.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calificaciones", type=Path, default=RUTA_CALIFICACIONES)
    parser.add_argument("--csv", type=Path, default=None)
    parser.add_argument("--salida", type=Path, default=None)
    args = parser.parse_args(argv)
    datos = cargar_calificaciones(args.calificaciones, ruta_csv=args.csv)
    resumen = analizar(datos["items"])
    _imprimir_resumen(resumen)
    if args.salida is not None:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("x", encoding="utf-8", newline="\n") as archivo:
            json.dump(resumen, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
    return 0 if resumen["estado"] == "COMPLETA" else 2


if __name__ == "__main__":
    raise SystemExit(main())
