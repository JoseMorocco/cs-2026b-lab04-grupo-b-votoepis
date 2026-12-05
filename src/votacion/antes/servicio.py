"""Versión inicial del flujo de emisión de voto de VotoEPIS."""

from src.votacion.dominio import EstadoEleccion


class ServicioVotacion:
    def __init__(self, almacen, padron_local, sistema_academico, correo):
        self.almacen = almacen
        self.padron_local = padron_local
        self.sistema_academico = sistema_academico
        self.correo = correo

    def emitir_voto(self, estudiante_id, eleccion_id, candidato_id,
                    fuente="LOCAL"):

        eleccion = self.almacen.elecciones.get(eleccion_id)

        if eleccion is None:
            return False

        if eleccion.estado != EstadoEleccion.ABIERTA:
            return False

        estudiante = self.almacen.estudiantes.get(estudiante_id)

        if estudiante is None:
            return False

        if candidato_id not in [c.id for c in eleccion.candidatos]:
            return False

        habilitado = self._consultar_habilitacion(
            estudiante, estudiante_id, eleccion_id, fuente
        )

        if not habilitado:
            return False

        if self.almacen.existe_participacion(
            estudiante_id, eleccion_id
        ):
            self.almacen.eventos_seguridad.append({
                "tipo": "INTENTO_DUPLICADO",
                "estudiante_id": estudiante_id,
                "eleccion_id": eleccion_id,
            })
            return False

        guardado = self.almacen.registrar_emision(
            estudiante_id, eleccion_id, candidato_id
        )

        if not guardado:
            self.almacen.eventos_seguridad.append({
                "tipo": "INTENTO_DUPLICADO",
                "estudiante_id": estudiante_id,
                "eleccion_id": eleccion_id,
            })
            return False

        if estudiante.correo_institucional:
            self.correo.enviar(
                estudiante.correo_institucional,
                "Confirmación de participación en VotoEPIS",
                "Tu participación en la elección fue registrada.",
            )

        return True

    def _consultar_habilitacion(self, estudiante, estudiante_id, eleccion_id, fuente):
        if fuente == "LOCAL":
            return self._habilitacion_local(estudiante_id, eleccion_id)
        if fuente == "ACADEMICO":
            return self._habilitacion_academica(estudiante, eleccion_id)
        raise ValueError(f"Fuente de habilitación no soportada: {fuente}")

    def _habilitacion_local(self, estudiante_id, eleccion_id):
        for intento in range(3):
            try:
                return self.padron_local.esta_habilitado(estudiante_id, eleccion_id)
            except TimeoutError:
                if intento == 2:
                    return False

    def _habilitacion_academica(self, estudiante, eleccion_id):
        for intento in range(3):
            try:
                respuesta = self.sistema_academico.consultar_condicion(
                    estudiante.codigo, eleccion_id
                )
                return respuesta["situacion"] == "HABILITADO"
            except TimeoutError:
                if intento == 2:
                    return False
