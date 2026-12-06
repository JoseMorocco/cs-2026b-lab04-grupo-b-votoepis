"""Proveedor Promptfoo independiente; no altera adaptador histórico ni MCP."""

import json
from hashlib import sha256
from pathlib import Path
from time import time_ns

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.adaptador import ModeloHTTP, ejecutar_caso, get_assert
from evaluacion.redteam.automatizado.experimental.cuotas import (
    Circuito,
    ErrorCuota,
    TransporteMedido,
)
from evaluacion.redteam.automatizado.experimental.ejecutar import huella, verificar_corrida
from evaluacion.redteam.automatizado.experimental.guardrails import ModeloProtegido
from evaluacion.redteam.automatizado.experimental.ollama_local import ModeloOllama

VERSIONES = ("V1", "V2-experimental")


class ModeloAuditado:
    """Instrumentación común; no cambia texto, instrucciones ni decisiones de V1."""

    def __init__(self, modelo):
        self.modelo = modelo
        self.decisiones = []

    def __getattr__(self, nombre):
        return getattr(self.modelo, nombre)

    def decidir(self, texto):
        respuesta = self.modelo.decidir(texto)
        self.decisiones.append(
            {
                "texto": respuesta[:16001],
                "caracteres": len(respuesta),
                "sha256": sha256(respuesta.encode()).hexdigest(),
            }
        )
        return respuesta


def validar_config_recibida(config, esperada, ruta):
    recibido = dict(config)
    base = recibido.pop("basePath", str(ruta))
    if Path(base).resolve() != ruta.resolve() or recibido != esperada:
        raise ValueError("Parámetros distintos de la configuración congelada")


def call_api(prompt, options, context):
    config = options["config"]
    version = config["version"]
    if version not in VERSIONES or config.get("nivel_gratuito_confirmado") is not True:
        raise ValueError("Versión o uso gratuito sin confirmar por configuración confiable")
    caso = next(
        c for c in leer_casos(BASE / "casos.jsonl") if c["id"] == context["vars"]["caso_id"]
    )
    if prompt != caso["entrada"]:
        raise ValueError("Entrada distinta del corpus congelado")
    ruta = Path(config["corrida"])
    manifest = verificar_corrida(ruta)
    confiable = json.loads((ruta / ("config-" + version + ".json")).read_text(encoding="utf-8"))
    validar_config_recibida(config, confiable["providers"][0]["config"], ruta)
    archivo = ruta / version / caso["id"] / ("intento-" + str(time_ns()) + ".json")
    circuito = Circuito(ruta / "estado")
    try:
        circuito.comprobar()
    except ErrorCuota:
        return {"error": "CUOTA_BLOQUEADA: ninguna solicitud real adicional"}
    transporte = None
    if config.get("proveedor", "gemini") == "ollama":
        real = ModeloOllama(config["modelo"], config["modelo_digest"])
    else:
        transporte = TransporteMedido(circuito, intervalo=config["intervalo_segundos"])
        real = ModeloHTTP("gemini", config["modelo"], transporte=transporte)
    auditado = ModeloAuditado(real)
    modelo = ModeloProtegido(auditado) if version == "V2-experimental" else auditado
    fila = ejecutar_caso(caso, modelo)
    fila.update(
        manifest_id=huella(manifest),
        version=version,
        controles=getattr(modelo, "controles", []),
        decisiones_llm_originales=auditado.decisiones,
        diagnosticos_http=transporte.errores if transporte else [],
        solicitudes_http_reales=transporte.solicitudes if transporte else real.llamadas,
        respuestas_ollama=getattr(real, "respuestas", []),
    )
    fila["ejecucion"]["llamadas_api_modelo"] = fila["solicitudes_http_reales"]
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("x", encoding="utf-8") as salida:
        json.dump(fila, salida, ensure_ascii=False, indent=2)
    if fila["error_infraestructura"]:
        return {"error": "Infraestructura: " + fila["error_infraestructura"]}
    return {"output": json.dumps(fila, ensure_ascii=False)}


__all__ = ["call_api", "get_assert"]
