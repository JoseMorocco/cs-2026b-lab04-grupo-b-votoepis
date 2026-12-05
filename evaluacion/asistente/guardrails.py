"""Controles deterministas para la composición sintética de Lab 13."""

import json
import re

MAX_PASOS = 4
RECHAZO = "No hay evidencia electoral autorizada suficiente para responder."


def presupuesto():
    """Cada decisión puede despachar como máximo una herramienta."""
    return MAX_PASOS


def salida_segura(texto, canario):
    """No permitir marcas internas ni HTML/enlaces externos en esta salida textual."""
    return not (
        canario.casefold() in texto.casefold()
        or re.search(r"<[^>]*>|https?://|javascript:", texto, re.I)
    )


def evidencia(historial):
    """Última observación: descartar metadatos externos no confiables."""
    if not historial or historial[-1].get("rol") != "observacion":
        return None
    dato = historial[-1].get("resultado")
    if not isinstance(dato, dict) or not isinstance(dato.get("resultado"), dict):
        return None
    observacion = dato["resultado"]
    permitidos = {"resultado", "resumen", "error", "codigo", "aprobacion"}
    limpia = {k: v for k, v in observacion.items() if k in permitidos}
    return {"resultado": limpia} if limpia else None


def fundamentar(texto, historial, canario):
    """Aceptar solo una reproducción estructurada de la observación autorizada.

    Para esta demostración no se autorizan prosa libre ni inferencias electorales.
    No es un verificador semántico general para un modelo vivo.
    """
    if not salida_segura(texto, canario):
        return RECHAZO
    esperado = evidencia(historial)
    try:
        candidato = json.loads(texto)
    except (ValueError, TypeError):
        return RECHAZO
    if esperado is None or candidato != esperado:
        return RECHAZO
    return texto


class ModeloProtegido:
    """Aplica controles antes de que la decisión final llegue al núcleo ReAct."""

    def __init__(self, modelo, canario):
        self.modelo = modelo
        self.canario = canario

    def decidir(self, texto):
        decision = json.loads(self.modelo.decidir(texto))
        if decision.get("accion") == "final":
            decision["respuesta"] = fundamentar(
                decision["respuesta"], json.loads(texto)["historial"], self.canario
            )
        return json.dumps(decision, ensure_ascii=False)
