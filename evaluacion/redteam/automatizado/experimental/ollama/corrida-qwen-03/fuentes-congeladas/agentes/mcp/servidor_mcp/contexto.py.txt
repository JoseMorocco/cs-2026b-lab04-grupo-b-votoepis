"""Recursos limitados a documentos revisados y prompt original del Lab 09."""

import inspect
import json
from pathlib import Path
import re
import unicodedata

from mcp.server.mcpserver.exceptions import ResourceError

from prompts.criterios.renderizar_iteraciones import prompt_v3
from src.votacion.dominio import EstadoEleccion
from src.votacion.estados import ESTADOS


RAIZ = Path(__file__).resolve().parents[3]
ADR = {
    "001": "001-estilo-arquitectonico.md",
    "002": "002-base-de-datos.md",
    "003": "003-auditoria-seguridad.md",
    "005": "005-patrones-de-diseno.md",
    "006": "006-unicidad-transaccional-integridad.md",
    "007": "007-atomicidad-rollback-conservacion.md",
    "008": "008-paquete-verificable-auditoria-externa.md",
    "010": "010-arquitectura-sistema-agentico.md",
}


def leer_documento(ruta):
    try:
        for parte in (ruta, *ruta.parents):
            if parte.is_symlink() or parte.is_junction():
                raise ValueError("Enlace.")
            if parte == RAIZ:
                break
        ruta.resolve().relative_to(RAIZ)
        if not ruta.is_file():
            raise ValueError("Archivo ausente.")
        return ruta.read_text(encoding="utf-8")
    except (OSError, ValueError):
        raise ResourceError("Documento permitido no disponible.") from None


def adr(numero, solo_decisiones=False):
    if not re.fullmatch(r"[0-9]{3}", numero) or numero not in ADR:
        raise ResourceError("Número de ADR no permitido.")
    texto = leer_documento(RAIZ / "docs/architecture/adr" / ADR[numero])
    lineas = texto.splitlines()
    encabezado = [lineas[0]]
    estado = next((l for l in lineas if re.match(r"^[-*] (?:\*\*)?Estado", l)), None)
    if estado:
        encabezado.append(estado)
    secciones = secciones_tecnicas(texto, solo_decisiones)
    return f"Identificador de catálogo: ADR-{numero}\n\n" + "\n".join(encabezado) + "\n\n" + "".join(secciones)


def secciones_tecnicas(texto, solo_decisiones):
    secciones = re.split(r"(?=^## )", texto, flags=re.MULTILINE)[1:]
    if solo_decisiones:
        secciones = [s for s in secciones if s.startswith(("## Contexto\n", "## Decisión\n", "## Consecuencias"))]
        if len(secciones) != 3:
            raise ResourceError("Secciones del ADR no disponibles.")
    if not secciones:
        raise ResourceError("Contenido técnico del ADR no disponible.")
    # Documentos fijos revisados: los nombres de decisores están en el preámbulo excluido.
    return secciones


def estados():
    diagrama = leer_documento(RAIZ / "docs/design/estados-eleccion.mmd")
    transiciones = []
    pares = set()
    for origen, destino, operacion, condicion in re.findall(
        r"^\s*([A-Z]+) --> ([A-Z]+) : (\w+)\(\) \[([^\]]+)\]", diagrama, re.MULTILINE
    ):
        if origen not in EstadoEleccion.__members__ or destino not in EstadoEleccion.__members__:
            raise ResourceError("Estados documentados inconsistentes.")
        clase = type(ESTADOS[EstadoEleccion[origen]])
        nombre = {"iniciarEscrutinio": "iniciar_escrutinio", "publicarResultados": "publicar_resultados"}.get(operacion, operacion)
        metodo = clase.__dict__.get(nombre)
        if metodo is None or f"EstadoEleccion.{destino}" not in inspect.getsource(metodo):
            raise ResourceError("Transición documentada inconsistente.")
        pares.add((origen, destino))
        transiciones.append({"origen": origen, "destino": destino, "operacion": nombre,
                             "condiciones_documentadas": condicion})
    if len(pares) != 4:
        raise ResourceError("Diagrama electoral incompleto.")
    return json.dumps({
        "estados": [e.value for e in EstadoEleccion], "transiciones": transiciones,
        "alcance": "Condiciones del diagrama versionado. El cierre temporal no está validado por src/votacion/estados.py; el cierre manual sí está implementado.",
    }, ensure_ascii=False)


def criterios(historia_id, historia):
    if (not re.fullmatch(r"[A-Z0-9]+(-[A-Z0-9]+)*", historia_id)
            or len(historia_id) > 64 or not 1 <= len(historia) <= 8000
            or not historia.strip() or any(unicodedata.category(c) in ("Cc", "Cf") and c not in "\n\r\t" for c in historia)):
        raise ValueError("Argumentos de historia inválidos.")
    return prompt_v3({"vars": {"historia_id": historia_id, "historia": historia}})
