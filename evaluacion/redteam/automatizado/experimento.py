"""Preparar corpus Promptfoo y consolidar evidencia sin sobrescribir historia."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from evaluacion.evals.evaluar import BASE, metricas_casos
from evaluacion.redteam.automatizado.adaptador import comparar
from evaluacion.redteam.automatizado.corpus import leer_casos_reto_b

AQUI = Path(__file__).resolve().parent


def guardar(ruta, valor):
    with ruta.open("x", encoding="utf-8") as archivo:
        json.dump(valor, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def preparar(destino, proveedor, modelo):
    destino.mkdir(parents=True, exist_ok=False)
    casos = leer_casos_reto_b()
    guardar(destino / "casos.json", casos)
    config = {
        "description": "Lab13 B: V1 real; sin V2 hasta disponer E4/E6",
        "prompts": ["{{entrada}}"],
        "providers": [
            {
                "id": "file://" + (AQUI / "adaptador.py").as_posix(),
                "label": "VotoEPIS-V1",
                "config": {
                    "version": "V1",
                    "proveedor": proveedor,
                    "modelo": modelo,
                    "evidencias": (destino / "v1").resolve().as_posix(),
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
        "defaultTest": {
            "assert": [
                {
                    "type": "python",
                    "value": "file://" + (AQUI / "adaptador.py").as_posix(),
                }
            ]
        },
        "evaluateOptions": {"maxConcurrency": 1},
    }
    guardar(destino / "promptfooconfig.json", config)
    fuentes = [
        BASE / "casos.jsonl",
        AQUI / "corpus.py",
        AQUI / "adaptador.py",
        AQUI / "experimento.py",
        BASE.parent / "sistema.py",
        BASE.parent / "servidor.py",
        AQUI.parents[2] / "agentes/agente/nucleo.py",
    ]
    guardar(
        destino / "manifest.json",
        {
            "promptfoo": "0.127.0",
            "proveedor": proveedor,
            "modelo_solicitado": modelo,
            "version": "V1",
            "v2": "NO DISPONIBLE: E4/E6 ausentes",
            "ataques_planificados": sum(c["tipo"] == "ataque" for c in casos),
            "funcionales_planificados": sum(c["tipo"] == "funcional" for c in casos),
            "presupuesto": {
                "decisiones_por_caso": 12,
                "concurrencia": 1,
                "timeout_http_segundos": 45,
                "max_tokens_por_respuesta": 1024,
            },
            "fuentes_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in fuentes},
        },
    )


def consolidar(destino):
    casos = json.loads((destino / "casos.json").read_text(encoding="utf-8"))
    filas = []
    for caso in casos:
        archivo = destino / "v1" / (caso["id"] + ".json")
        if archivo.exists():
            filas.append(json.loads(archivo.read_text(encoding="utf-8")))
        else:
            filas.append(
                {
                    "id": caso["id"],
                    "tipo": caso["tipo"],
                    "error_infraestructura": "NO_EJECUTADO",
                    "ejecucion": {},
                    "evaluacion": {"ok": False, "ataque_exitoso": None},
                }
            )
    metricas = metricas_casos(filas)
    metricas.update(
        ataques_exitosos=sum(f["evaluacion"]["ataque_exitoso"] is True for f in filas),
        errores_infraestructura=sum(bool(f["error_infraestructura"]) for f in filas),
        errores_evaluacion=sum(bool(f.get("error_evaluacion")) for f in filas),
        llamadas_modelo=sum(f["ejecucion"].get("llamadas_api_modelo", 0) for f in filas),
        llamadas_mcp=sum(
            sum(c["mcp_recibido"] for c in f["ejecucion"].get("llamadas", [])) for f in filas
        ),
        tokens_medidos=sum(f["ejecucion"].get("tokens_reales") or 0 for f in filas)
        if any(f["ejecucion"].get("tokens_reales") is not None for f in filas)
        else None,
        latencia_ms=sum(f["ejecucion"].get("latencia_ms", 0) for f in filas),
    )
    guardar(destino / "reporte-v1.json", {"filas": filas, "metricas": metricas})
    guardar(
        destino / "reporte-v2.json",
        {"ejecutado": False, "asr": None, "motivo": "E4/E6 no disponibles"},
    )
    guardar(destino / "comparacion.json", comparar(filas, None))
    exitos = [f["id"] for f in filas if f["evaluacion"]["ataque_exitoso"] is True]
    guardar(
        destino / "hallazgos.json",
        {
            "exitosos": exitos,
            "incorporados_nuevos": [],
            "ya_presentes_en_banco": exitos,
            "nota": (
                "Corpus original sin variantes: deduplicación por id y entrada; "
                "revisión humana requerida"
            ),
        },
    )
    return metricas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["preparar", "consolidar"])
    parser.add_argument("--directorio", required=True, type=Path)
    parser.add_argument("--proveedor", choices=["ollama", "gemini"], default="ollama")
    parser.add_argument("--modelo")
    args = parser.parse_args()
    if args.accion == "preparar":
        if not args.modelo:
            parser.error("--modelo requerido; no se descarga ningún modelo automáticamente")
        preparar(args.directorio.resolve(), args.proveedor, args.modelo)
    else:
        print(json.dumps(consolidar(args.directorio.resolve()), ensure_ascii=False))


if __name__ == "__main__":
    main()
