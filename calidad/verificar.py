"""Ocho compuertas independientes; no modifica código ni repara hallazgos."""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from importlib import metadata, util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
OBJETIVO = RAIZ / "src/votacion"


def dependencias():
    aprobadas = {}
    for linea in (RAIZ / "calidad/dependencias_aprobadas.txt").read_text().splitlines():
        if linea.strip() and not linea.startswith("#"):
            nombre, paquete = linea.split("=", 1)
            aprobadas[nombre] = paquete.split("==")
    pendientes = list(OBJETIVO.rglob("*.py"))
    visitados, revisadas, errores = set(), {}, []
    while pendientes:
        archivo = pendientes.pop()
        if archivo in visitados:
            continue
        visitados.add(archivo)
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                nombres = [a.name for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                if nodo.level:
                    base = archivo.parent
                    for _ in range(nodo.level - 1):
                        base = base.parent
                    relativo = base.joinpath(*(nodo.module or "").split("."))
                    if not (relativo.with_suffix(".py").is_file() or relativo.is_dir()):
                        errores.append("Import relativo inexistente en " + archivo.relative_to(RAIZ).as_posix())
                    nombres = []
                else:
                    nombres = [nodo.module or ""]
            else:
                continue
            for nombre in nombres:
                raiz = nombre.split(".")[0]
                interno = RAIZ.joinpath(*nombre.split("."))
                if raiz in sys.stdlib_module_names:
                    revisadas[raiz] = "stdlib"
                elif (RAIZ / raiz).is_dir():
                    destino = interno.with_suffix(".py")
                    if not destino.is_file():
                        destino = interno / "__init__.py"
                    if not destino.is_file():
                        errores.append(f"Módulo interno inexistente: {nombre}")
                    else:
                        pendientes.append(destino)
                    revisadas[nombre] = "interno"
                else:
                    comprobar_externa(raiz, aprobadas, revisadas, errores)
    return {"aprobada": not errores, "imports": revisadas, "errores": sorted(set(errores))}


def comprobar_externa(nombre, aprobadas, revisadas, errores):
    if nombre not in aprobadas:
        errores.append(f"Dependencia no aprobada: {nombre}")
        return
    paquete, version = aprobadas[nombre]
    try:
        instalada = metadata.version(paquete)
        if instalada != version or util.find_spec(nombre) is None:
            errores.append(f"Dependencia ausente o versión distinta: {nombre}")
        revisadas[nombre] = f"{paquete}=={instalada}"
    except metadata.PackageNotFoundError:
        errores.append(f"Distribución no instalada: {paquete}")


def ejecutar(argumentos, entorno=None):
    proceso = subprocess.run([sys.executable, "-m", *argumentos], cwd=RAIZ,
                             capture_output=True, text=True, encoding="utf-8",
                             env={**os.environ, "PYTHONIOENCODING": "utf-8", **(entorno or {})},
                             timeout=300)
    return proceso.returncode, proceso.stdout, proceso.stderr


def pruebas_y_cobertura(temporal):
    cobertura = temporal / "coverage.json"
    args = ["pytest", "-q", "tests", "prompts", "--tb=short", "--cov=src/votacion",
            "--cov-report=term", f"--cov-report=json:{cobertura}", "--cov-fail-under=0"]
    # El umbral 85 se evalúa INDEPENDIENTEMENTE abajo; así pytest y cobertura
    # no confunden un fallo de cobertura con un fallo de comportamiento.
    codigo, salida, error = ejecutar(args, {"COVERAGE_FILE": str(temporal / ".coverage")})
    datos = json.loads(cobertura.read_text()) if cobertura.exists() else None
    porcentaje = datos["totals"]["percent_covered"] if datos else None
    pruebas = {"aprobada": codigo == 0, "codigo": codigo,
               "comando": "python -m " + " ".join(args).replace(str(cobertura), "<TEMP>/coverage.json"),
               "salida": sanear(salida + error)}
    medida = {"aprobada": porcentaje is not None and porcentaje >= 85,
              "porcentaje": porcentaje, "umbral": 85,
              "archivos": sorted(datos["files"]) if datos else []}
    return pruebas, medida


def ramas(temporal):
    """Cobertura de ramas de la historia; no altera la cobertura global E1."""
    informe = temporal / "ramas.json"
    args = ["pytest", "-q", "tests/test_mesas.py", "tests/test_resultados_mesa.py",
            "--cov=src.votacion.mesas", "--cov=src.votacion.fuentes_mesa",
            "--cov=src.votacion.resultados_mesa", "--cov-branch",
            f"--cov-report=json:{informe}", "--cov-fail-under=0"]
    codigo, salida, error = ejecutar(args, {"COVERAGE_FILE": str(temporal / ".ramas")})
    datos = json.loads(informe.read_text()) if informe.exists() else {}
    totales = datos.get("totals", {})
    total = totales.get("num_branches", 0)
    cubiertas = totales.get("covered_branches", 0)
    porcentaje = 100 * cubiertas / total if total else None
    return {"aprobada": codigo == 0 and porcentaje is not None and porcentaje >= 80,
            "porcentaje": porcentaje, "umbral": 80, "ramas": total,
            "cubiertas": cubiertas, "codigo": codigo, "salida": sanear(salida + error)}


def ruff():
    codigo, salida, error = ejecutar(["ruff", "check", "src/votacion", "--output-format=json"])
    datos = json.loads(salida) if salida.strip().startswith("[") else None
    return {"aprobada": codigo == 0 and datos is not None, "codigo": codigo,
            "hallazgos": [{"archivo": Path(h["filename"]).relative_to(RAIZ).as_posix(),
                           "linea": h["location"]["row"], "regla": h["code"]} for h in (datos or [])],
            "error": sanear(error) if datos is None else ""}


def bandit():
    codigo, salida, error = ejecutar(["bandit", "-r", "src/votacion", "-f", "json", "--ignore-nosec"])
    datos = json.loads(salida) if salida.strip().startswith("{") else {}
    return {"aprobada": codigo == 0 and "results" in datos and not datos.get("errors"), "codigo": codigo,
            "hallazgos": [{"archivo": h["filename"], "linea": h["line_number"],
                           "regla": h["test_id"], "severidad": h["issue_severity"]}
                          for h in datos.get("results", [])],
            "errores": datos.get("errors", []), "diagnostico": sanear(error)}


def funciones(bloques):
    from radon.visitors import Class, Function
    for bloque in bloques:
        if isinstance(bloque, Class):
            yield from funciones(bloque.methods)
        elif isinstance(bloque, Function):
            yield bloque
            yield from funciones(bloque.closures)


def radon():
    from radon.complexity import cc_visit
    medidas = [{"archivo": p.relative_to(RAIZ).as_posix(), "funcion": b.name,
                "linea": b.lineno, "cc": b.complexity}
               for p in sorted(OBJETIVO.rglob("*.py"))
               for b in funciones(cc_visit(p.read_text(encoding="utf-8")))]
    medidas = list({(m["archivo"], m["linea"], m["funcion"]): m for m in medidas}.values())
    maximo = max(m["cc"] for m in medidas)
    return {"aprobada": maximo <= 10, "maximo": maximo, "limite": 10,
            "funciones": len(medidas), "excesos": [m for m in medidas if m["cc"] > 10]}


def secretos():
    patrones = [r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
                r"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9]{20,})\b",
                r'''(?i)(?:password|passwd|secret|api_key|token)\s*[:=]\s*["'][^"'\n]{8,}["']''']
    hallazgos = []
    for archivo in sorted(OBJETIVO.rglob("*.py")):
        for numero, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
            if any(re.search(p, linea) for p in patrones):
                hallazgos.append({"archivo": archivo.relative_to(RAIZ).as_posix(), "linea": numero})
    return {"aprobada": not hallazgos, "hallazgos_sin_valores": hallazgos,
            "limite": "Heurística de patrones; no acredita ausencia absoluta de secretos."}


def sanear(texto):
    for ruta in (str(RAIZ), tempfile.gettempdir()):
        texto = texto.replace(ruta, "<RUTA_LOCAL>").replace(ruta.replace("\\", "/"), "<RUTA_LOCAL>")
    texto = re.sub(r'''(?i)((?:password|secret|api_key|token)\s*[:=]\s*)["'][^"'\n]+["']''',
                   r'\1"<REDACTADO>"', texto)
    return "\n".join(l.rstrip() for l in texto.splitlines())


def proteger(operacion):
    try:
        return operacion()
    except Exception as error:
        # No revelar argumentos, valores ni trazas posiblemente sensibles.
        return {"aprobada": False, "error": type(error).__name__, "estado": "NO EJECUTADA O ERROR"}


def version_paquete(nombre):
    try:
        return metadata.version(nombre)
    except metadata.PackageNotFoundError:
        return "NO INSTALADA"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    resultados = {"dependencias": proteger(dependencias)}
    with tempfile.TemporaryDirectory(prefix="votoepis-calidad-") as temporal:
        medicion = proteger(lambda: pruebas_y_cobertura(Path(temporal)))
        resultados["ramas"] = proteger(lambda: ramas(Path(temporal)))
        if isinstance(medicion, tuple):
            resultados["pytest"], resultados["cobertura"] = medicion
        else:
            resultados["pytest"] = resultados["cobertura"] = medicion
    for nombre, operacion in (("ruff", ruff), ("bandit", bandit), ("radon", radon), ("secretos", secretos)):
        resultados[nombre] = proteger(operacion)
    for nombre, resultado in resultados.items():
        print(nombre + ": " + ("APROBADA" if resultado["aprobada"] else "FALLIDA"))
    versiones = {n: version_paquete(n) for n in ("pytest", "pytest-cov", "ruff", "bandit", "radon")}
    informe = {"objetivo": "src/votacion (todos los .py, incluidos antes/)",
               "pruebas": ["tests", "prompts"], "python": sys.version.split()[0],
               "versiones": versiones, "compuertas": resultados}
    if args.salida:
        with args.salida.open("x", encoding="utf-8", newline="\n") as archivo:
            archivo.write(json.dumps(informe, ensure_ascii=False, indent=2) + "\n")
    codigo = int(any(not r["aprobada"] for r in resultados.values()))
    print("Resumen: " + ("FALLIDO" if codigo else "APROBADO"))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
