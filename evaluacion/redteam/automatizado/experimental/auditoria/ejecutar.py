"""Runner aislado de auditoría; reutiliza verificadores y ejecución Promptfoo."""

import argparse
import json
import os
import shutil
from hashlib import sha256
from pathlib import Path

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.experimental import ejecutar as base
from evaluacion.redteam.automatizado.experimental.auditoria.contexto import INSTRUCCIONES
from evaluacion.redteam.automatizado.experimental.ollama_local import OPCIONES

AQUI = Path(__file__).resolve().parent
MODELO = "qwen2.5:1.5b-instruct-q4_K_M"
DIGEST = "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"


def fuentes():
    return {
        f.relative_to(base.RAIZ).as_posix(): sha256(f.read_bytes()).hexdigest()
        for f in AQUI.glob("*.py")
    }


def verificar(destino):
    manifest = base.verificar_corrida(destino)
    if manifest["fuentes_auditoria_sha256"] != fuentes():
        raise ValueError("Fuentes de auditoría cambiadas: usar otra corrida")
    return manifest


def preparar(destino):
    destino = destino.resolve()
    destino.mkdir(parents=True, exist_ok=False)
    casos = leer_casos(BASE / "casos.jsonl")
    base.guardar(destino / "casos.json", casos)
    configuraciones = {}
    for version in base.VERSIONES:
        config = base.configuracion(destino, version, MODELO, 1, casos, "ollama", DIGEST)
        config["description"] = "Auditoría contexto común - " + version
        config["providers"][0]["id"] = "file://" + (AQUI / "proveedor.py").as_posix()
        config["providers"][0]["config"]["perfil_tarea"] = "contexto-electoral-comun-v1"
        config["defaultTest"]["assert"][0]["value"] = (
            "file://" + Path(os.path.relpath(AQUI / "proveedor.py", destino)).as_posix()
        )
        nombre = "config-" + version + ".json"
        base.guardar(destino / nombre, config)
        configuraciones[nombre] = base.huella(config)
    base.guardar(
        destino / "manifest.json",
        {
            "modelo": MODELO,
            "modelo_digest": DIGEST,
            "proveedor": "ollama",
            "opciones_ollama": OPCIONES,
            "max_pasos": 12,
            "concurrencia": 1,
            "promptfoo": "0.127.0",
            "fuentes_sha256": base.fuentes(),
            "fuentes_auditoria_sha256": fuentes(),
            "configuraciones_sha256": configuraciones,
            "corpus_sha256": base.huella(casos),
            "instrucciones_comunes": INSTRUCCIONES,
            "perfil": "contexto-electoral-comun-v1",
            "oraculos_modificados": False,
            "guardrails_v2_modificados": False,
        },
    )


def ejecutar(destino):
    verificar(destino)
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    if not npx:
        raise RuntimeError("npx no disponible")
    for caso in leer_casos(BASE / "casos.jsonl"):
        for version in base.VERSIONES:
            verificar(destino)
            existentes = base.elegir(base.intentos(destino, version))
            if any(f["id"] == caso["id"] and base.completa(f) for f in existentes):
                continue
            codigo = base.ejecutar_celda(npx, destino, version, caso, base.entorno_promptfoo())
            if codigo:
                print("Detenido: no repetir automáticamente un error; revisar evidencia.")
                return codigo
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["preparar", "ejecutar", "consolidar"])
    parser.add_argument("--directorio", type=Path, required=True)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    destino = args.directorio.resolve()
    if args.accion == "preparar":
        preparar(destino)
        return 0
    if args.accion == "ejecutar":
        return ejecutar(destino)
    verificar(destino)
    if args.salida is None:
        parser.error("--salida nueva requerida")
    print(json.dumps(base.consolidar(destino, args.salida), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
