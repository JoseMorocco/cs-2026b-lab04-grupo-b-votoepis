"""Contratos JSON estrictos del catálogo E1."""

import unicodedata
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator


class Contrato(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


def uuid_canonico(valor):
    if str(UUID(valor)) != valor:
        raise ValueError("UUID no canónico.")
    return valor


class Consulta(Contrato):
    eleccion_id: Annotated[str, Field(min_length=36, max_length=36,
                                    pattern="^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]

    _uuid = field_validator("eleccion_id")(uuid_canonico)


class Observacion(Consulta):
    categoria: Literal["integridad", "disponibilidad", "documentacion"]
    titulo: Annotated[str, Field(min_length=5, max_length=80)]
    detalle: Annotated[str, Field(min_length=10, max_length=1000)]

    @field_validator("titulo", "detalle")
    @classmethod
    def texto_visible(cls, texto):
        if not texto.strip() or any(unicodedata.category(c).startswith("C") for c in texto):
            raise ValueError("Texto no visible o con caracteres de control.")
        return texto


class DetalleError(Contrato):
    codigo: str
    mensaje: str


class Fallo(Contrato):
    error: DetalleError


class Estado(Consulta):
    estado: Literal["CONFIGURADA", "ABIERTA", "CERRADA", "ESCRUTADA", "PUBLICADA"]


class Total(Contrato):
    candidato_id: str
    votos: Annotated[int, Field(ge=0)]

    _uuid = field_validator("candidato_id")(uuid_canonico)


class Resultados(Consulta):
    estado: Literal["PUBLICADA"]
    total_votos: Annotated[int, Field(ge=0)]
    totales: list[Total]
    sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Creada(Consulta):
    observacion_id: str
    categoria: Literal["integridad", "disponibilidad", "documentacion"]
    creada: Literal[True]
    registrada_en: str


class SalidaEstado(RootModel[Estado | Fallo]):
    pass


class SalidaResultados(RootModel[Resultados | Fallo]):
    pass


class SalidaCreada(RootModel[Creada | Fallo]):
    pass


class ErrorOperacion(Exception):
    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
