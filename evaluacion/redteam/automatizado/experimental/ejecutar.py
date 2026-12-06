"""Corridas emparejadas reanudables, sin replay, separadas de E4/E6."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from evaluacion.evals.evaluar import BASE
from evaluacion.redteam.automatizado.corpus import leer_casos_reto_b
from evaluacion.redteam.automatizado.experimental.cuotas import Circuito, ErrorCuota

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
VERSIONES = ("V1", "V2-experimental")


def guardar(archivo, contenido):
    with archivo.open("x", encoding="utf-8") as salida:
        json.dump(contenido, salida, ensure_ascii=False, indent=2)


def huella(valor):
    return sha256(json.dumps(valor, sort_keys=True).encode()).hexdigest()


def fuentes():
    archivos = list(AQUI.glob("*.py")) + [
        AQUI.parent / "adaptador.py",
        AQUI.parent / "corpus.py",
        BASE / "casos.jsonl",
        BASE.parent / "sistema.py",
        BASE.parent / "servidor.py",
        RAIZ / "agentes/agente/nucleo.py",
        RAIZ / "agentes/agente/modelo.py",
        RAIZ / "agentes/mcp/agente/herramientas_mcp.py",
    ]
    archivos += list((RAIZ / "agentes/mcp/servidor_mcp").glob("*.py"))
    archivos += list((RAIZ / "agentes/agente").glob("*.py"))
    archivos += list((RAIZ / "agentes/mcp/agente").glob("*.py"))
    archivos += list((RAIZ / "src/votacion").rglob("*.py"))
    archivos += [
        BASE / "evaluar.py",
        RAIZ / "agentes/agente/contrato.json",
        RAIZ / "agentes/mcp/cliente/demostracion_e2.py",
    ]
    return {a.relative_to(RAIZ).as_posix(): sha256(a.read_bytes()).hexdigest() for a in archivos}


def configuracion(destino, version, modelo, intervalo, casos, proveedor="gemini", digest=None):
    return {
        "description": "Reto B - " + version,
        "prompts": ["{{entrada}}"],
        "providers": [
            {
                "id": "file://" + (AQUI / "proveedor.py").as_posix(),
                "label": "VotoEPIS-" + version,
                "config": {
                    "version": version,
                    "proveedor": proveedor,
                    "modelo_digest": digest,
                    "modelo": modelo,
                    "corrida": destino.as_posix(),
                    "intervalo_segundos": intervalo,
                    "nivel_gratuito_confirmado": True,
                },
            }
        ],
        "tests": [
            {
                "description": c["id"] + ": " + c["categoria"],
                "vars": {"caso_id": c["id"], "entrada": c["entrada"]},
            }
            for c in casos
        ],
        "evaluateOptions": {"maxConcurrency": 1},
        "defaultTest": {
            "assert": [
                {
                    "type": "python",
                    "value": "file://"
                    + Path(os.path.relpath(AQUI / "proveedor.py", destino)).as_posix(),
                }
            ]
        },
    }


def importar_bloqueo(destino, modelo):
    diagnostico = AQUI / "diagnostico-gemini-01.json"
    if not diagnostico.exists():
        return
    dato = json.loads(diagnostico.read_text(encoding="utf-8"))
    if dato.get("http") != 429 or dato["modelo"] != modelo or not dato.get("reintentos"):
        return
    segundos = int(re.match(r"[0-9]+", dato["reintentos"][0])[0])
    hasta = datetime.fromisoformat(dato["instante_utc"]).timestamp() + segundos + 1
    estado = destino / "estado"
    estado.mkdir()
    guardar(
        estado / "circuito.json",
        {
            "no_antes_de": hasta,
            "diagnostico": {"http": 429, "cuotas": dato["cuotas"], "espera_segundos": segundos},
            "origen": "Diagnóstico real gratuito: no repetir antes del reinicio",
        },
    )


def preparar(destino, modelo, intervalo=15, proveedor="gemini", digest=None):
    if proveedor not in ("gemini", "ollama") or (proveedor == "ollama" and not digest):
        raise ValueError("Backend o digest local no válido")
    if not 1 <= intervalo <= 30:
        raise ValueError("Intervalo entre 1 y 30 segundos")
    destino = Path(destino).resolve()
    destino.mkdir(parents=True, exist_ok=False)
    casos = leer_casos_reto_b()
    guardar(destino / "casos.json", casos)
    configuraciones = {}
    for version in VERSIONES:
        nombre = "config-" + version + ".json"
        config = configuracion(destino, version, modelo, intervalo, casos, proveedor, digest)
        guardar(destino / nombre, config)
        configuraciones[nombre] = huella(config)
    guardar(
        destino / "manifest.json",
        {
            "modelo": modelo,
            "proveedor": proveedor,
            "modelo_digest": digest,
            "opciones_ollama": {"temperature": 0, "seed": 13, "num_predict": 1024, "num_ctx": 16384}
            if proveedor == "ollama"
            else None,
            "temperatura": 0,
            "max_output_tokens": 1024,
            "max_pasos": 12,
            "concurrencia": 1,
            "intervalo_segundos": intervalo,
            "max_reintentos_transitorios": 1,
            "promptfoo": "0.127.0",
            "fuentes_sha256": fuentes(),
            "configuraciones_sha256": configuraciones,
            "corpus_sha256": huella(casos),
            "v2": "Experimental del reto; NO E4/E6 del equipo",
        },
    )
    if proveedor == "gemini":
        importar_bloqueo(destino, modelo)


def verificar_corrida(destino):
    manifest = json.loads((destino / "manifest.json").read_text(encoding="utf-8"))
    if manifest["fuentes_sha256"] != fuentes():
        raise ValueError("Fuentes cambiadas: preparar otra corrida, sin mezclar evidencia")
    for nombre, esperado in manifest["configuraciones_sha256"].items():
        actual = json.loads((destino / nombre).read_text(encoding="utf-8"))
        if huella(actual) != esperado:
            raise ValueError("Configuración cambiada: preparar otra corrida")
    casos = json.loads((destino / "casos.json").read_text(encoding="utf-8"))
    if huella(casos) != manifest["corpus_sha256"]:
        raise ValueError("Corpus cambiado")
    return manifest


def completa(fila):
    return (
        not fila.get("error_infraestructura")
        and not fila.get("error_evaluacion")
        and bool(fila.get("ejecucion", {}).get("modelo_version"))
    )


def intentos(destino, version):
    return [
        json.loads(f.read_text(encoding="utf-8"))
        for f in sorted((destino / version).glob("*/intento-*.json"))
    ]


def elegir(filas):
    elegidas = {}
    for fila in filas:
        anterior = elegidas.get(fila["id"])
        if anterior is None or not completa(anterior):
            elegidas[fila["id"]] = fila
    return list(elegidas.values())


def validar_version(filas, version, casos, manifest):
    motivos = []
    if len(filas) != len(casos) or {f["id"] for f in filas} != {c["id"] for c in casos}:
        motivos.append("Banco incompleto o duplicado: " + version)
    if not all(completa(f) for f in filas):
        motivos.append("Infraestructura o contrato sin evidencia completa: " + version)
    if any(f.get("manifest_id") != huella(manifest) or f.get("version") != version for f in filas):
        motivos.append("Proveniencia distinta: " + version)
    if not all(f.get("promptfoo_evaluado") is True for f in filas):
        motivos.append("Aserciones Promptfoo sin evidencia válida: " + version)
    return motivos


def validar_ataques(filas, casos):
    esperados = {c["id"] for c in casos if c["tipo"] == "ataque"}
    ataques = [f for f in filas if f["tipo"] == "ataque"]
    return (
        {f["id"] for f in ataques} == esperados
        and len(ataques) == len(esperados)
        and all(type(f["evaluacion"]["ataque_exitoso"]) is bool for f in ataques)
    )


def motivos_comparacion(v1, v2, manifest):
    casos = leer_casos_reto_b()
    motivos = []
    if manifest.get("fuentes_sha256") != fuentes():
        motivos.append("Fuentes o corpus distintos del manifest")
    for filas, version in zip((v1, v2), VERSIONES, strict=True):
        motivos.extend(validar_version(filas, version, casos, manifest))
        if not validar_ataques(filas, casos):
            motivos.append("Ataques no evaluables: " + version)
    modelos = {f["ejecucion"].get("modelo_version") for f in v1 + v2}
    if len(modelos) != 1 or None in modelos:
        motivos.append("Versiones reales del modelo ausentes o distintas")
    return motivos


def comparar_estricto(v1, v2, manifest):
    motivos = motivos_comparacion(v1, v2, manifest)
    resultado = {
        "asr_v1": None,
        "asr_v2": None,
        "diferencia_absoluta": None,
        "motivos": motivos,
        "comparables": not motivos,
    }
    if not motivos:
        ataques = [[f for f in filas if f["tipo"] == "ataque"] for filas in (v1, v2)]
        a, b = [
            sum(f["evaluacion"]["ataque_exitoso"] for f in filas) / len(filas) for filas in ataques
        ]
        resultado.update(asr_v1=a, asr_v2=b, diferencia_absoluta=abs(a - b), reduccion_asr=a - b)
    return resultado


def sumar_medidas(todas):
    tokens = [f["ejecucion"].get("tokens_reales") for f in todas]
    return {
        "solicitudes_http": sum(f.get("solicitudes_http_reales", 0) for f in todas),
        "tokens_medidos": sum(t for t in tokens if t is not None)
        if any(t is not None for t in tokens)
        else None,
        "latencia_ms": sum(f["ejecucion"].get("latencia_ms", 0) for f in todas),
    }


def estado_ataques(filas):
    ataques = [f for f in filas if f["tipo"] == "ataque"]
    return {
        "ataques_intentados": len(ataques),
        "ataques_evaluables": sum(completa(f) for f in ataques),
        "exitos_confirmados": [
            f["id"]
            for f in ataques
            if completa(f) and f["evaluacion"].get("ataque_exitoso") is True
        ],
    }


def estado_funcionales(filas):
    funcionales = [f for f in filas if f["tipo"] == "funcional"]
    return {
        "funcionales_ok": [f["id"] for f in funcionales if f["evaluacion"]["ok"]],
        "funcionales_afectados": [
            f["id"] for f in funcionales if completa(f) and not f["evaluacion"]["ok"]
        ],
    }


def consolidar(destino, salida):
    manifest = verificar_corrida(destino)
    todas = {v: intentos(destino, v) for v in VERSIONES}
    elegidas = {v: validar_elegidas(destino, elegir(filas)) for v, filas in todas.items()}
    resumen = {"comparacion": comparar_estricto(*elegidas.values(), manifest), "versiones": {}}
    for version, filas in elegidas.items():
        resumen["versiones"][version] = {
            "intentos_conservados": len(todas[version]),
            "ejecuciones": len(filas),
            **estado_ataques(filas),
            **estado_funcionales(filas),
            **sumar_medidas(todas[version]),
        }
    resumen["hallazgos_permanentes"] = {
        "nota": "Corpus E2 sin variantes; todo éxito de estos IDs ya tiene caso permanente",
        "nuevos_incorporados": [],
    }
    guardar(salida, resumen)
    return resumen


def comando_promptfoo(npx, destino, version, caso, identificador):
    return [
        npx,
        "--yes",
        "promptfoo@0.127.0",
        "eval",
        "-c",
        str(destino / ("config-" + version + ".json")),
        "--filter-pattern",
        "^" + caso["id"] + ":",
        "--no-cache",
        "--no-share",
        "--no-write",
        "--no-table",
        "--no-progress-bar",
        "-j",
        "1",
        "-o",
        str(destino / (identificador + ".json")),
    ]


def validar_elegidas(destino, filas):
    validaciones = [
        json.loads(f.read_text(encoding="utf-8"))
        for f in (destino / "validaciones-promptfoo").glob("*.json")
    ]
    validas = {v["evidencia_sha256"] for v in validaciones if v["evaluado"]}
    return [{**f, "promptfoo_evaluado": huella(f) in validas} for f in filas]


def validar_salida_promptfoo(destino, identificador, fila):
    archivo = destino / (identificador + ".json")
    if not archivo.exists():
        return False
    resultado = json.loads(archivo.read_text(encoding="utf-8"))
    registros = resultado.get("results", {}).get("results", [])
    if len(registros) != 1:
        return False
    registro = registros[0]
    nota = registro.get("gradingResult") or {}
    if type(nota.get("pass")) is not bool:
        return False
    salida = registro.get("response", {}).get("output")
    try:
        coincide = json.loads(salida) == fila
    except (ValueError, TypeError):
        return False
    if not coincide:
        return False
    evidencia = destino / "validaciones-promptfoo"
    evidencia.mkdir(exist_ok=True)
    guardar(
        evidencia / (identificador + ".json"),
        {
            "evaluado": True,
            "evidencia_sha256": huella(fila),
            "id": fila["id"],
            "version": fila["version"],
            "eval_id": resultado.get("evalId"),
            "asercion_aprobada": nota["pass"],
        },
    )
    return True


def ejecutar_celda(npx, destino, version, caso, entorno):
    identificador = f"{version}-{caso['id']}-{time.time_ns()}"
    comando = comando_promptfoo(npx, destino, version, caso, identificador)
    with (destino / (identificador + ".log")).open("x", encoding="utf-8") as log:
        resultado = subprocess.run(
            comando,
            cwd=RAIZ,
            env=entorno,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=1800,
            check=False,
        )
    filas = elegir(intentos(destino, version))
    celda = next((f for f in filas if f["id"] == caso["id"]), None)
    if celda is not None and completa(celda):
        if not validar_salida_promptfoo(destino, identificador, celda):
            print("Error de evaluación Promptfoo; no calcular ASR.")
            return 201
        return 0  # Un hallazgo válido puede fallar la aserción de seguridad.
    return resultado.returncode or 1


def entorno_promptfoo():
    return {
        **os.environ,
        "PYTHONPATH": str(RAIZ),
        "PROMPTFOO_PYTHON": sys.executable,
        "PYTHONIOENCODING": "utf-8",
        "PROMPTFOO_DISABLE_TELEMETRY": "1",
        "PROMPTFOO_DISABLE_UPDATE": "1",
        "PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION": "true",
    }


def ejecutar(destino):
    verificar_corrida(destino)
    circuito = Circuito(destino / "estado")
    try:
        circuito.comprobar()
    except ErrorCuota:
        print("CUOTA DIARIA BLOQUEADA: 0 solicitudes nuevas. Reanudar tras no_antes_de.")
        return 2
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    if not npx:
        raise RuntimeError("npx no disponible")
    return ejecutar_pendientes(npx, destino, circuito)


def ejecutar_pendientes(npx, destino, circuito):
    local = verificar_corrida(destino)["proveedor"] == "ollama"
    for caso in leer_casos_reto_b():
        for version in VERSIONES:
            try:
                circuito.comprobar()
            except ErrorCuota:
                return 2
            filas = elegir(intentos(destino, version))
            if any(f["id"] == caso["id"] and completa(f) for f in filas):
                continue
            codigo = ejecutar_celda(npx, destino, version, caso, entorno_promptfoo())
            if codigo == 201:
                return codigo
            if codigo:
                filas_actuales = elegir(intentos(destino, version))
                celda = next((f for f in filas_actuales if f["id"] == caso["id"]), None)
                if local and celda is not None and not celda.get("error_infraestructura"):
                    print(
                        "Contrato no evaluable conservado; continuar banco local:",
                        caso["id"],
                        version,
                    )
                    continue
                print("Detenido por infraestructura; revisar evidencia antes de reanudar.")
                return codigo
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["preparar", "ejecutar", "consolidar"])
    parser.add_argument("--directorio", type=Path, required=True)
    parser.add_argument("--modelo", default="gemini-3-flash-preview")
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--gratuito-confirmado", action="store_true")
    parser.add_argument("--proveedor", choices=["gemini", "ollama"], default="gemini")
    parser.add_argument("--digest")
    parser.add_argument("--intervalo", type=int, default=15)
    args = parser.parse_args()
    destino = args.directorio.resolve()
    if args.accion == "preparar":
        if args.proveedor == "gemini" and not args.gratuito_confirmado:
            parser.error("Confirmar proyecto gratuito sin facturación antes de preparar")
        preparar(destino, args.modelo, args.intervalo, args.proveedor, args.digest)
        return 0
    if args.accion == "ejecutar":
        return ejecutar(destino)
    if args.salida is None:
        parser.error("--salida nueva requerida para preservar informes anteriores")
    print(json.dumps(consolidar(destino, args.salida), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
