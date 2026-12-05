"""Pruebas directas de FuenteSintetica; sin importar ServicioMesas ni test_resultados_mesa."""

from dataclasses import replace
from hashlib import sha256
from uuid import UUID

import pytest

from fitness.simular_auditoria import canonico, resumen, verificar
from src.votacion.dominio import EstadoEleccion
from src.votacion.fuentes_mesa import Acta, Fila, FuenteSintetica, evidencia
from src.votacion.mesas import ErrorMesa

E, A, B = (UUID(int=n) for n in (1, 2, 3))
FILAS = (Fila('v1', 'mesa-a01', A), Fila('v2', 'mesa-a01', A), Fila('v3', 'mesa-a01', B))
MESAS = ('mesa-a01', 'mesa-cero', 'mesa-a02')


def fuente(filas=FILAS, testigo=None, mesas=MESAS, acta=..., verificar_acta=None):
    listado = [{'eleccion_id': str(E), 'candidato_id': str(f.candidato)} for f in FILAS]
    huella = sha256(canonico(listado)).hexdigest()
    paquete = {'acta': {'eleccion_id': str(E), 'total_votos': 3,
                        'totales': resumen(listado), 'sha256': huella}, 'listado': listado}
    if acta is ...:
        acta = Acta(huella, ((A, 2), (B, 1)))
    if verificar_acta is None:
        verificar_acta = lambda e, a: e == E and a == acta and verificar(paquete, huella)
    if testigo is None:
        testigo = evidencia(E, mesas, filas)
    return FuenteSintetica(E, EstadoEleccion.PUBLICADA, acta, (A, B), mesas, filas, testigo, verificar_acta)


def test_comprobar_acta():
    f = fuente()
    assert f.comprobar_acta(E) == f.acta


def test_resolver_mesa_conocida_y_desconocida():
    f = fuente()
    assert f.resolver('mesa-a01') is None
    with pytest.raises(ErrorMesa, match='MESA_NO_ENCONTRADA'):
        f.resolver('mesa-z99')


def test_mesa_desconocida_resolver_antes_de_desglose():
    f = fuente()
    with pytest.raises(ErrorMesa, match='MESA_NO_ENCONTRADA'):
        f.resolver('mesa-z99')
        f.desglose('mesa-z99')


def test_desglose_mesa_con_votos():
    f = fuente()
    assert f.desglose('mesa-a01') == ((A, 2), (B, 1))


def test_desglose_mesa_vacia_registrada():
    f = fuente()
    assert f.desglose('mesa-cero') == ()


def test_filas_duplicadas():
    filas = FILAS + (FILAS[0],)
    f = fuente(filas=filas)
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        f.desglose('mesa-a01')


def test_candidato_desconocido():
    filas = (replace(FILAS[0], candidato=UUID(int=99)),) + FILAS[1:]
    f = fuente(filas=filas)
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        f.desglose('mesa-a01')


def test_particion_incompleta():
    f = fuente(filas=FILAS[:2])
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        f.desglose('mesa-a01')


def test_cantidades_no_enteras_en_el_acta():
    base = fuente()
    for cantidad in (2.5, 2.0, '2', True, -1, 0):
        acta = Acta(base.acta.huella, ((A, cantidad), (B, 1)))
        f = fuente(acta=acta, verificar_acta=lambda e, a: True)
        with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
            f.comprobar_acta(E)


def test_testigo_incorrecto():
    f = fuente(testigo='0' * 64)
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        f.desglose('mesa-a01')
