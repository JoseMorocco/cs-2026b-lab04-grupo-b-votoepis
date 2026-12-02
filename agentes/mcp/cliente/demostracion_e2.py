"""Fuente y autorizador exclusivamente sintéticos para verificar E2 por stdio."""

import argparse
from hashlib import sha256
from pathlib import Path
from uuid import UUID

from fitness.simular_auditoria import canonico, resumen
from src.votacion.dominio import Candidato, Eleccion, EstadoEleccion
from src.votacion.externos import AlmacenElectoralSimulado

from agentes.mcp.servidor_mcp.contratos import ErrorOperacion, Observacion
from agentes.mcp.servidor_mcp.fuentes import FuenteAlmacen, Publicacion
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp.votoepis_mcp import crear_servidor


IDS = {estado.value: str(UUID(int=i)) for i, estado in enumerate(EstadoEleccion, 101)}
SIN_ACTA = str(UUID(int=106))
ALTERADA = str(UUID(int=107))
ID_OBSERVACION = UUID(int=201)
ARGUMENTOS = {
    "eleccion_id": IDS["PUBLICADA"], "categoria": "documentacion",
    "titulo": "Control de contrato",
    "detalle": "Observación técnica ficticia para verificar creación exclusiva.",
}


def fuente_sintetica():
    candidatos = [Candidato(UUID(int=i), f"Candidato ficticio {i}", "Demostración") for i in (301, 302)]
    elecciones = {
        UUID(identificador): Eleccion(UUID(identificador), "Elección sintética E2", EstadoEleccion[estado], candidatos)
        for estado, identificador in IDS.items()
    }
    for identificador in (SIN_ACTA, ALTERADA):
        elecciones[UUID(identificador)] = Eleccion(UUID(identificador), "Ejemplo sintético sin garantía", EstadoEleccion.PUBLICADA, candidatos)
    publicaciones = {}
    for identificador in (IDS["PUBLICADA"], ALTERADA):
        # Estos votos son datos sintéticos nuevos, sin identidades ni mapeos de datos reales.
        listado = [{"eleccion_id": identificador, "candidato_id": str(candidatos[i].id)} for i in (0, 0, 1)]
        huella = sha256(canonico(listado)).hexdigest()
        acta = {"eleccion_id": identificador, "total_votos": len(listado),
                "totales": resumen(listado), "sha256": huella}
        if identificador == ALTERADA:
            acta["total_votos"] = 999
        publicaciones[UUID(identificador)] = Publicacion({"acta": acta, "listado": listado}, huella)
    return FuenteAlmacen(AlmacenElectoralSimulado(elecciones=elecciones), publicaciones)


class AutorizadorPrueba:
    """Dos aprobaciones de laboratorio preconfiguradas para los mismos argumentos."""

    def __init__(self):
        solicitud = Observacion(**ARGUMENTOS)
        self.aprobaciones = [solicitud, solicitud]

    def autorizar(self, solicitud):
        if not self.aprobaciones or solicitud != self.aprobaciones[0]:
            raise ErrorOperacion("APROBACION_RECHAZADA", "El entorno controlado no autoriza esos argumentos.")
        self.aprobaciones.pop(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directorio", type=Path)
    parser.add_argument("--autorizar-prueba", action="store_true")
    args = parser.parse_args()
    almacen = None
    if args.autorizar_prueba:
        if args.directorio is None:
            parser.error("La prueba de escritura requiere un directorio temporal controlado.")
        almacen = AlmacenObservaciones(args.directorio, AutorizadorPrueba(), lambda: ID_OBSERVACION)
    servidor = crear_servidor(fuente_sintetica(), almacen)
    servidor.run(transport="stdio")


if __name__ == "__main__":
    main()
