"""Adaptador sintético: testigo independiente inyectado, sin identidades personales."""

import json
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID

from src.votacion.dominio import EstadoEleccion
from src.votacion.mesas import ErrorMesa, codigo_canonico


@dataclass(frozen=True)
class Acta:
    huella: str
    conteos: tuple[tuple[UUID, int], ...]


@dataclass(frozen=True)
class Fila:
    voto: str
    mesa: str
    candidato: UUID


def evidencia(eleccion, mesas, filas):
    contenido = [str(eleccion), sorted(mesas),
                 sorted((f.voto, f.mesa, str(f.candidato)) for f in filas)]
    return sha256(json.dumps(contenido, separators=(',', ':')).encode()).hexdigest()


class FuenteSintetica:
    def __init__(self, eleccion, estado, acta, candidatos, mesas, filas, testigo, verificar_acta):
        self.eleccion = eleccion
        self.estado = estado
        self.acta = acta
        self.candidatos = candidatos
        self.mesas = mesas
        self.filas = filas
        self.testigo = testigo
        self.verificar_acta = verificar_acta

    def comprobar_acta(self, eleccion):
        if eleccion != self.eleccion:
            raise ErrorMesa('ELECCION_NO_ENCONTRADA')
        if self.estado != EstadoEleccion.PUBLICADA:
            raise ErrorMesa('RESULTADOS_NO_PUBLICADOS')
        if self.acta is None:
            raise ErrorMesa('ACTA_NO_DISPONIBLE')
        if not self.verificar_acta(eleccion, self.acta):
            raise ErrorMesa('DATOS_INCONSISTENTES')
        self._comprobar_conteos()
        return self.acta

    def _comprobar_conteos(self):
        conteos = self.acta.conteos
        if len(dict(conteos)) != len(conteos):
            raise ErrorMesa('DATOS_INCONSISTENTES')
        for candidato, cantidad in conteos:
            if candidato not in self.candidatos or type(cantidad) is not int or cantidad <= 0:
                raise ErrorMesa('DATOS_INCONSISTENTES')

    def _comprobar_catalogo(self):
        try:
            validos = all(codigo_canonico(c) == c for c in self.mesas)
        except ErrorMesa:
            validos = False
        if not validos or len(set(self.mesas)) != len(self.mesas):
            raise ErrorMesa('DATOS_INCONSISTENTES')

    def resolver(self, codigo):
        self._comprobar_catalogo()
        if codigo not in self.mesas:
            raise ErrorMesa('MESA_NO_ENCONTRADA')

    def _comprobar_filas(self):
        ids = set()
        for fila in self.filas:
            if not isinstance(fila.voto, str) or not fila.voto or fila.voto in ids:
                raise ErrorMesa('DATOS_INCONSISTENTES')
            if fila.mesa not in self.mesas or fila.candidato not in self.candidatos:
                raise ErrorMesa('DATOS_INCONSISTENTES')
            ids.add(fila.voto)

    def desglose(self, codigo):
        if self.filas is None or not self.testigo:
            raise ErrorMesa('DATOS_INCONSISTENTES')
        self._comprobar_filas()
        if evidencia(self.eleccion, self.mesas, self.filas) != self.testigo:
            raise ErrorMesa('DATOS_INCONSISTENTES')
        if Counter(f.candidato for f in self.filas) != dict(self.acta.conteos):
            raise ErrorMesa('DATOS_INCONSISTENTES')
        return tuple(sorted(Counter(f.candidato for f in self.filas if f.mesa == codigo).items()))
