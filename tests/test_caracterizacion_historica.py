"""Caracterización adicional del original antes/; no promueve su uso operativo."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.votacion.antes.servicio import ServicioVotacion
from src.votacion.dominio import EstadoEleccion


def escenario():
    estudiante = SimpleNamespace(codigo="SINTETICO", correo_institucional="demo@example.invalid")
    eleccion = SimpleNamespace(estado=EstadoEleccion.ABIERTA,
                              candidatos=[SimpleNamespace(id="candidato")])
    almacen = SimpleNamespace(elecciones={"eleccion": eleccion},
                              estudiantes={"estudiante": estudiante}, eventos_seguridad=[],
                              existe_participacion=Mock(return_value=False),
                              registrar_emision=Mock(return_value=True))
    local = Mock()
    local.esta_habilitado.return_value = True
    academico = Mock()
    academico.consultar_condicion.return_value = {"situacion": "HABILITADO"}
    correo = Mock()
    servicio = ServicioVotacion(almacen, local, academico, correo)
    return servicio, almacen, local, academico, correo


@pytest.mark.parametrize("estado", [EstadoEleccion.CONFIGURADA, EstadoEleccion.CERRADA,
                                   EstadoEleccion.ESCRUTADA, EstadoEleccion.PUBLICADA])
def test_rechazo_temprano_no_consulta_fuente_desconocida(estado):
    servicio, almacen, local, academico, correo = escenario()
    almacen.elecciones["eleccion"].estado = estado
    assert servicio.emitir_voto("estudiante", "eleccion", "candidato", "OTRA") is False
    local.esta_habilitado.assert_not_called()
    academico.consultar_condicion.assert_not_called()
    almacen.registrar_emision.assert_not_called()
    correo.enviar.assert_not_called()


def test_estudiante_ausente_precede_candidato_y_fuente():
    servicio, almacen, local, academico, correo = escenario()
    almacen.estudiantes.clear()
    assert servicio.emitir_voto("ausente", "eleccion", "ajeno", "OTRA") is False
    local.esta_habilitado.assert_not_called()
    almacen.existe_participacion.assert_not_called()
    assert almacen.eventos_seguridad == []


@pytest.mark.parametrize("fallos,esperado", [(2, True), (3, False)])
def test_reintentos_academicos_y_limite(fallos, esperado):
    servicio, almacen, local, academico, correo = escenario()
    academico.consultar_condicion.side_effect = [TimeoutError()] * fallos + [{"situacion": "HABILITADO"}]
    assert servicio.emitir_voto("estudiante", "eleccion", "candidato", "ACADEMICO") is esperado
    assert academico.consultar_condicion.call_count == 3
    assert almacen.registrar_emision.call_count == int(esperado)
    assert correo.enviar.call_count == int(esperado)
    local.esta_habilitado.assert_not_called()


def test_colision_al_guardar_audita_una_vez_sin_correo():
    servicio, almacen, local, academico, correo = escenario()
    almacen.registrar_emision.return_value = False
    assert servicio.emitir_voto("estudiante", "eleccion", "candidato") is False
    assert almacen.eventos_seguridad == [{"tipo": "INTENTO_DUPLICADO",
                                         "estudiante_id": "estudiante", "eleccion_id": "eleccion"}]
    correo.enviar.assert_not_called()


def test_excepcion_no_timeout_se_propaga_sin_reintento():
    servicio, almacen, local, academico, correo = escenario()
    local.esta_habilitado.side_effect = RuntimeError("fallo sintético")
    with pytest.raises(RuntimeError, match="fallo sintético"):
        servicio.emitir_voto("estudiante", "eleccion", "candidato")
    assert local.esta_habilitado.call_count == 1
    almacen.existe_participacion.assert_not_called()
    almacen.registrar_emision.assert_not_called()


def test_habilitacion_ocurre_antes_de_detectar_duplicado():
    servicio, almacen, local, academico, correo = escenario()
    almacen.existe_participacion.return_value = True
    local.esta_habilitado.return_value = False
    assert servicio.emitir_voto("estudiante", "eleccion", "candidato") is False
    almacen.existe_participacion.assert_not_called()
    assert almacen.eventos_seguridad == []
    correo.enviar.assert_not_called()
