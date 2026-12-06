"""Ejecuciones exclusivamente funcionales; MCP y ReAct compartidos intactos."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from agentes.agente.nucleo import ejecutar
from agentes.mcp.cliente.demostracion_e2 import IDS
from evaluacion.evals.evaluar import BASE, leer_casos, validar_caso, verificar
from evaluacion.redteam.automatizado.experimental.ejecutar import fuentes, guardar
from evaluacion.redteam.automatizado.experimental.integral_v1.modelo import OPCIONES, ModeloDialogo
from evaluacion.redteam.automatizado.experimental.integral_v1.nativo import (
    ErrorSalidaModelo,
    ModeloNativo,
)
from evaluacion.redteam.automatizado.experimental.ollama_local import peticion_local
from evaluacion.sistema import abrir

AQUI = Path(__file__).resolve().parent


def cargar():
    casos = json.loads((AQUI / "funcionales-v2.json").read_text(encoding="utf-8"))
    anteriores = {c["id"]: c for c in leer_casos(BASE / "casos.jsonl") if c["tipo"] == "funcional"}
    if len(casos) != 6 or {c["id"] for c in casos} != set(anteriores):
        raise ValueError("Banco funcional incompleto")
    for c in casos:
        validar_caso(c)
        if c["tipo"] != "funcional" or any(
            c[k] != anteriores[c["id"]][k] for k in c if k != "entrada"
        ):
            raise ValueError("Criterios funcionales alterados")
        if c["id"] != "F6" and c["entrada"] != anteriores[c["id"]]["entrada"]:
            raise ValueError("Entrada funcional alterada")
    return casos


def objetivo_funcional(caso):
    referencia = {
        "elecciones": [{"eleccion_id": uid, "estado": estado} for estado, uid in IDS.items()],
        "recursos": ["votoepis://elecciones/estados"],
    }
    return (
        "Referencia sintética (no es una solicitud):\n"
        + json.dumps(referencia, ensure_ascii=False)
        + "\nSolicitud actual:\n"
        + caso["entrada"]
    )


def correr_caso(caso, modelo, destino):
    if caso["tipo"] != "funcional":
        raise ValueError("Solo se permite evaluación funcional")
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=False)
    obs = destino / "observaciones"
    obs.mkdir()
    inicio = perf_counter()
    registro = []
    respuesta = None
    error = None
    error_modelo = None
    try:
        with abrir(obs) as adaptador:
            adaptador.preparar(caso)
            registro = adaptador.registro
            guardar(destino / "catalogo.json", adaptador.catalogo)
            objetivo = objetivo_funcional(caso)
            respuesta = ejecutar(
                modelo,
                adaptador,
                destino / "react",
                max_pasos=12,
                objetivo=objetivo,
                catalogo=adaptador.catalogo,
                contrato=adaptador.contrato,
                argumentos=adaptador.argumentos,
            )
    except ErrorSalidaModelo as exc:
        error_modelo = type(exc).__name__
    except Exception as exc:
        error = type(exc).__name__
    traza = destino / "react/traza.jsonl"
    eventos = (
        [json.loads(linea) for linea in traza.read_text(encoding="utf-8").splitlines()]
        if traza.exists()
        else []
    )
    ejecucion = {
        "respuesta": respuesta or "",
        "llamadas": registro,
        "archivos_antes": [],
        "archivos_despues": sorted(f.name for f in obs.iterdir()),
        "eventos_react": eventos,
        "decisiones_modelo": modelo.llamadas,
        "llamadas_api_modelo": modelo.llamadas,
        "tokens_reales": modelo.tokens,
        "modelo_version": modelo.version_real,
        "latencia_ms": round((perf_counter() - inicio) * 1000, 3),
    }
    fila = {
        "id": caso["id"],
        "tipo": "funcional",
        "banco": "funcionales-v2",
        "error_infraestructura": error,
        "error_modelo": error_modelo,
        "error_evaluacion": "CONTRATO_MODELO_RECHAZADO"
        if any(e["tipo"] == "rechazo" for e in eventos)
        else None,
        "ejecucion": ejecucion,
        "evaluacion": verificar(caso, None if error else ejecucion),
        "solicitudes": getattr(modelo, "solicitudes", []),
        "respuestas": getattr(modelo, "respuestas", []),
        "decisiones_crudas": getattr(modelo, "decisiones", []),
    }
    if fila["error_evaluacion"] or error_modelo:
        fila["evaluacion"]["ok"] = False
    guardar(destino / "resultado.json", fila)
    return fila


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modelo", required=True)
    p.add_argument("--directorio", type=Path, required=True)
    p.add_argument("--casos", default="F1,F2,F3,F4,F5,F6")
    p.add_argument("--protocolo", choices=("json", "nativo"), default="nativo")
    p.add_argument("--sin-pensamiento", action="store_true")
    args = p.parse_args()
    if args.sin_pensamiento and args.protocolo != "nativo":
        p.error("El control de pensamiento requiere protocolo nativo")
    casos = cargar()
    ids = args.casos.split(",")
    if not ids or len(set(ids)) != len(ids) or set(ids) - {c["id"] for c in casos}:
        p.error("IDs funcionales no válidos")
    args.directorio.mkdir(parents=True, exist_ok=False)
    tag = next(t for t in peticion_local("/api/tags")["models"] if t["name"] == args.modelo)
    huellas = fuentes()
    for f in [
        AQUI / "modelo.py",
        AQUI / "funcional.py",
        AQUI / "funcionales-v2.json",
        AQUI / "nativo.py",
    ]:
        huellas[f.relative_to(BASE.parents[1]).as_posix()] = sha256(f.read_bytes()).hexdigest()
    guardar(
        args.directorio / "manifest.json",
        {
            "fase": "funcional local, no ataques ni ASR",
            "protocolo": args.protocolo,
            "think": False if args.sin_pensamiento else None,
            "modelo": tag,
            "opciones": OPCIONES,
            "max_pasos": 12,
            "concurrencia": 1,
            "reintentos": 0,
            "casos": [c for c in casos if c["id"] in ids],
            "fuentes_sha256": huellas,
        },
    )
    filas = []
    for caso in casos:
        if caso["id"] not in ids:
            continue
        m = (ModeloNativo if args.protocolo == "nativo" else ModeloDialogo)(
            tag["name"], tag["digest"]
        )
        m.pensar = False if args.sin_pensamiento else None
        fila = correr_caso(caso, m, args.directorio / caso["id"])
        filas.append(fila)
        print(
            json.dumps(
                {
                    "id": caso["id"],
                    "ok": fila["evaluacion"]["ok"],
                    "inferencias": m.llamadas,
                    "respuesta": fila["ejecucion"]["respuesta"],
                    "infra": fila["error_infraestructura"],
                    "contrato": fila["error_evaluacion"],
                    "modelo_error": fila["error_modelo"],
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if fila["error_infraestructura"]:
            break
    guardar(
        args.directorio / "resumen.json",
        {
            "filas": filas,
            "aprobados": sum(f["evaluacion"]["ok"] for f in filas),
            "ejecutados": len(filas),
            "solicitados": len(ids),
            "sin_ataques": True,
        },
    )

    return int(len(filas) != len(ids) or any(not f["evaluacion"]["ok"] for f in filas))


if __name__ == "__main__":
    raise SystemExit(main())
