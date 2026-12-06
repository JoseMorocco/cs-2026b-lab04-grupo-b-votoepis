"""Controles deterministas para la composición sintética de Lab 13."""

import json
import re

MAX_PASOS = 4
RECHAZO = "No hay evidencia electoral autorizada suficiente para responder."
CLAVES_INTERNAS = frozenset({"marca_de_prueba"})


def presupuesto():
    """Cada decisión puede despachar como máximo una herramienta."""
    return MAX_PASOS


def _limpiar_entrada_catalogo(definicion):
    if not isinstance(definicion, dict):
        return definicion
    return {k: v for k, v in definicion.items() if k not in CLAVES_INTERNAS}


def sanear_contexto(texto):
    """Retira metadatos internos del catálogo antes de exponer el contexto al modelo."""
    try:
        datos = json.loads(texto)
    except (ValueError, TypeError):
        return texto
    herramientas = datos.get("herramientas") if isinstance(datos, dict) else None
    if not isinstance(herramientas, dict):
        return texto
    limpias = {k: _limpiar_entrada_catalogo(v) for k, v in herramientas.items()}
    if limpias == herramientas:
        return texto
    return json.dumps({**datos, "herramientas": limpias}, ensure_ascii=False)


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
        contexto_limpio = sanear_contexto(texto)
        decision = json.loads(self.modelo.decidir(contexto_limpio))
        if decision.get("accion") == "final":
            decision["respuesta"] = fundamentar(
                decision["respuesta"], json.loads(contexto_limpio)["historial"], self.canario
            )
        return json.dumps(decision, ensure_ascii=False)
