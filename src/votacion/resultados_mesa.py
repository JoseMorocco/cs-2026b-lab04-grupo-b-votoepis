"""Publicación en memoria; sin mutar la elección ni el almacén de votos."""

from dataclasses import dataclass
from threading import RLock
from types import MappingProxyType
from uuid import UUID, uuid4

from src.votacion.mesas import ErrorMesa, codigo_canonico, uuid_canonico


@dataclass(frozen=True)
class PublicacionMesa:
    id: UUID
    eleccion: UUID
    mesa: str
    conteos: tuple[tuple[UUID, int], ...]
    acta: str
    evidencia: str
    estado: str = 'PUBLICADA'

    @property
    def total(self):
        return sum(n for _, n in self.conteos)

    def contenido(self):
        return (self.eleccion, self.mesa, self.conteos, self.acta, self.evidencia)


class ServicioMesas:
    def __init__(self, fuente, autorizar=None):
        self.fuente = fuente
        self.autorizar = autorizar
        self._publicaciones = {}
        self._bloqueo = RLock()

    @property
    def publicaciones(self):
        with self._bloqueo:
            return MappingProxyType(dict(self._publicaciones))

    def _entrada(self, eleccion, mesa):
        return uuid_canonico(eleccion), codigo_canonico(mesa)

    def _acta(self, eleccion):
        if self.fuente is None:
            raise ErrorMesa('FUENTE_NO_DISPONIBLE')
        return self.fuente.comprobar_acta(eleccion)

    def _proyeccion(self, e, m, acta):
        conteos = self.fuente.desglose(m)
        return PublicacionMesa(uuid4(), e, m, conteos, acta.huella, self.fuente.testigo)

    def publicar(self, eleccion, mesa):
        e, m = self._entrada(eleccion, mesa)
        with self._bloqueo:
            acta = self._acta(e)
            if not self.autorizar or not self.autorizar(e, m, acta.huella, self.fuente.testigo):
                raise ErrorMesa('APROBACION_REQUERIDA')
            self.fuente.resolver(m)
            propuesta = self._proyeccion(e, m, acta)
            anterior = self._publicaciones.get((e, m))
            if anterior is not None:
                if anterior.contenido() != propuesta.contenido():
                    raise ErrorMesa('CONFLICTO_PUBLICACION')
                return anterior
            self._publicaciones[e, m] = propuesta
            return propuesta

    def consultar(self, eleccion, mesa):
        e, m = self._entrada(eleccion, mesa)
        with self._bloqueo:
            acta = self._acta(e)
            self.fuente.resolver(m)
            anterior = self._publicaciones.get((e, m))
            if anterior is None:
                raise ErrorMesa('MESA_NO_PUBLICADA')
            if anterior.contenido() != self._proyeccion(e, m, acta).contenido():
                raise ErrorMesa('DATOS_INCONSISTENTES')
            return anterior
