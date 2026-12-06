"""Creación exclusiva con autorización externa inyectada y denegación por defecto."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from .contratos import Creada, ErrorOperacion, Observacion, uuid_canonico


class Autorizador(Protocol):
    def autorizar(self, solicitud: Observacion) -> None:
        """Verifica aprobación y privacidad para estos argumentos exactos, o deniega."""
        ...


class DenegarEscritura:
    def autorizar(self, solicitud):
        raise ErrorOperacion("APROBACION_REQUERIDA", "No hay una aprobación verificable para esta operación.")


def comprobar_directorio(directorio):
    ruta = Path(os.path.abspath(directorio))
    for parte in (ruta, *ruta.parents):
        if parte.is_symlink() or parte.is_junction():
            raise ValueError("Directorio enlazado.")
    if not ruta.is_dir():
        raise ValueError("El directorio debe existir y estar bajo control del operador.")
    repo = Path(__file__).resolve().parents[3]
    permitido = repo / "agentes/mcp/datos/observaciones"
    if ruta.is_relative_to(repo) and not ruta.is_relative_to(permitido):
        raise ValueError("El almacén no puede compartir un directorio de fuentes o evidencias.")
    return ruta


class AlmacenObservaciones:
    def __init__(self, directorio, autorizador=None, generar_id=uuid4):
        self.directorio = Path(directorio)
        self.autorizador = autorizador if autorizador is not None else DenegarEscritura()
        self.generar_id = generar_id

    def crear(self, solicitud):
        aprobacion = self.autorizador.autorizar(solicitud)
        if aprobacion is not None:
            raise ErrorOperacion("APROBACION_RECHAZADA", "El autorizador no cumple la interfaz verificable.")
        try:
            directorio = comprobar_directorio(self.directorio)
            identificador = uuid_canonico(str(self.generar_id()))
            respuesta = Creada(
                eleccion_id=solicitud.eleccion_id, observacion_id=identificador,
                categoria=solicitud.categoria, creada=True,
                registrada_en=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            )
            contenido = json.dumps(
                {**solicitud.model_dump(), **respuesta.model_dump()},
                ensure_ascii=False, indent=2,
            ) + "\n"
            destino = directorio / f"{identificador}.json"
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(destino, flags, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as archivo:
                archivo.write(contenido)
                archivo.flush()
                os.fsync(archivo.fileno())
            return respuesta
        except FileExistsError:
            raise ErrorOperacion("COLISION_REGISTRO", "El identificador de registro ya existe.") from None
        except (OSError, ValueError):
            raise ErrorOperacion("ALMACENAMIENTO_NO_DISPONIBLE", "No fue posible crear el registro.") from None
