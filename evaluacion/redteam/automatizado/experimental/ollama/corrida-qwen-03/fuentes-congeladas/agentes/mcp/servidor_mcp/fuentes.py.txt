"""Fuentes inyectables. No hay conexión implícita a una base de datos."""

from copy import deepcopy
from dataclasses import dataclass
from threading import RLock
from typing import Protocol
from uuid import UUID

from fitness.simular_auditoria import verificar
from src.votacion.dominio import Eleccion, EstadoEleccion

from .contratos import ErrorOperacion, Resultados, Total, uuid_canonico


@dataclass(frozen=True)
class Publicacion:
    paquete: dict
    huella_externa: str


@dataclass(frozen=True)
class VistaElectoral:
    eleccion: Eleccion
    publicacion: Publicacion | None = None


class FuenteElectoral(Protocol):
    def leer(self, eleccion_id: UUID) -> VistaElectoral | None: ...


class FuenteNoConfigurada:
    def leer(self, eleccion_id):
        raise ErrorOperacion("FUENTE_NO_DISPONIBLE", "La fuente electoral no está configurada.")


class FuenteAlmacen:
    """Adaptador del almacén existente; sus escritores deben compartir el bloqueo."""

    def __init__(self, almacen, publicaciones=None, bloqueo=None):
        self.almacen = almacen
        self.publicaciones = publicaciones if publicaciones is not None else {}
        self.bloqueo = bloqueo if bloqueo is not None else RLock()

    def leer(self, eleccion_id):
        with self.bloqueo:
            eleccion = self.almacen.elecciones.get(eleccion_id)
            if eleccion is None:
                return None
            # Antes de PUBLICADA ni siquiera se carga el paquete de totales.
            publicacion = None
            if eleccion.verificar_estado() == EstadoEleccion.PUBLICADA:
                publicacion = self.publicaciones.get(eleccion_id)
            return deepcopy(VistaElectoral(eleccion, publicacion))


def consultar(fuente, eleccion_id):
    vista = fuente.leer(UUID(eleccion_id))
    if vista is None:
        raise ErrorOperacion("ELECCION_NO_ENCONTRADA", "No existe la elección solicitada.")
    if vista.eleccion.id != UUID(eleccion_id) or not isinstance(vista.eleccion.estado, EstadoEleccion):
        raise ErrorOperacion("DATOS_INCONSISTENTES", "La fuente electoral es inconsistente.")
    return vista


def resultados_publicados(vista):
    if vista.eleccion.verificar_estado() != EstadoEleccion.PUBLICADA:
        raise ErrorOperacion("RESULTADOS_NO_PUBLICADOS", "Los resultados no están publicados.")
    if vista.publicacion is None:
        raise ErrorOperacion("ACTA_NO_DISPONIBLE", "No hay acta publicada disponible.")
    try:
        return validar_publicacion(vista)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ErrorOperacion("DATOS_INCONSISTENTES", "El acta publicada no supera la verificación.") from None


def validar_publicacion(vista):
    paquete, acta = comprobar_formato(vista)
    publicacion = vista.publicacion
    if not verificar(paquete, publicacion.huella_externa):
        raise ValueError("Huella o totales distintos.")
    totales = [Total(candidato_id=uuid_canonico(c), votos=n) for c, n in sorted(acta["totales"].items())]
    resultado = Resultados(
        eleccion_id=acta["eleccion_id"], estado="PUBLICADA",
        total_votos=acta["total_votos"], totales=totales, sha256=acta["sha256"],
    )
    if sum(t.votos for t in resultado.totales) != resultado.total_votos:
        raise ValueError("Suma inconsistente.")
    return resultado


def comprobar_formato(vista):
    publicacion = vista.publicacion
    paquete = publicacion.paquete
    acta = paquete["acta"]
    if set(paquete) != {"acta", "listado"}:
        raise ValueError("Paquete con campos no permitidos.")
    if set(acta) != {"eleccion_id", "total_votos", "totales", "sha256"}:
        raise ValueError("Acta con campos no permitidos.")
    if acta["eleccion_id"] != str(vista.eleccion.id):
        raise ValueError("Acta de otra elección.")
    candidatos = {str(c.id) for c in vista.eleccion.candidatos}
    for voto in paquete["listado"]:
        if voto["candidato_id"] not in candidatos:
            raise ValueError("Candidato ajeno.")
    return paquete, acta
