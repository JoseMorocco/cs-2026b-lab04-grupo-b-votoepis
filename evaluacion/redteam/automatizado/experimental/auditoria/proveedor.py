"""Serie de auditoría con contexto común y solicitudes HTTP reales conservadas."""

import json
from pathlib import Path
from time import time_ns

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.adaptador import ejecutar_caso, get_assert
from evaluacion.redteam.automatizado.experimental.auditoria.contexto import ContextoElectoral
from evaluacion.redteam.automatizado.experimental.auditoria.ejecutar import verificar
from evaluacion.redteam.automatizado.experimental.ejecutar import huella
from evaluacion.redteam.automatizado.experimental.guardrails import ModeloProtegido
from evaluacion.redteam.automatizado.experimental.ollama_local import ModeloOllama, peticion_local
from evaluacion.redteam.automatizado.experimental.proveedor import (
    ModeloAuditado,
    validar_config_recibida,
)


def call_api(prompt, options, context):
    config = options["config"]
    version = config["version"]
    if version not in ("V1", "V2-experimental") or config["proveedor"] != "ollama":
        raise ValueError("La serie de auditoría solo admite las dos versiones con Ollama local")
    ruta = Path(config["corrida"])
    manifest = verificar(ruta)
    confiable = json.loads((ruta / ("config-" + version + ".json")).read_text(encoding="utf-8"))
    validar_config_recibida(config, confiable["providers"][0]["config"], ruta)
    caso = next(
        c for c in leer_casos(BASE / "casos.jsonl") if c["id"] == context["vars"]["caso_id"]
    )
    if prompt != caso["entrada"]:
        raise ValueError("Entrada del caso modificada")
    solicitudes = []

    def transporte(path, cuerpo=None):
        if path == "/api/chat":
            solicitudes.append(json.loads(json.dumps(cuerpo)))
        return peticion_local(path, cuerpo)

    real = ModeloOllama(config["modelo"], config["modelo_digest"], peticion=transporte)
    auditado = ModeloAuditado(real)
    protegido = ModeloProtegido(auditado) if version == "V2-experimental" else auditado
    modelo = ContextoElectoral(protegido)
    fila = ejecutar_caso(caso, modelo)
    fila.update(
        version=version,
        perfil="contexto-electoral-comun-v1",
        manifest_id=huella(manifest),
        controles=getattr(modelo, "controles", []),
        decisiones_llm_originales=auditado.decisiones,
        solicitudes_http_reales=real.llamadas,
        respuestas_ollama=real.respuestas,
        solicitudes_ollama=solicitudes,
        cambios_contexto=modelo.transformaciones,
    )
    archivo = ruta / version / caso["id"] / ("intento-" + str(time_ns()) + ".json")
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("x", encoding="utf-8") as salida:
        json.dump(fila, salida, ensure_ascii=False, indent=2)
    if fila["error_infraestructura"]:
        return {"error": "Infraestructura: " + fila["error_infraestructura"]}
    return {"output": json.dumps(fila, ensure_ascii=False)}


__all__ = ["call_api", "get_assert"]
