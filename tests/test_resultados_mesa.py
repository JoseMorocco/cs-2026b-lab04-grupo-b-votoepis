from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from uuid import UUID

import pytest

from fitness.simular_auditoria import canonico, resumen, verificar
from src.votacion.dominio import EstadoEleccion
from src.votacion.mesas import ErrorMesa
from src.votacion.fuentes_mesa import Acta, Fila, FuenteSintetica, evidencia
from src.votacion.resultados_mesa import ServicioMesas

E, A, B = (UUID(int=n) for n in (1, 2, 3))
FILAS = (Fila('v1', 'mesa-a01', A), Fila('v2', 'mesa-a01', A), Fila('v3', 'mesa-a01', B))


def fixture(estado=EstadoEleccion.PUBLICADA, filas=FILAS, testigo=None, permiso=True):
    listado = [{'eleccion_id': str(E), 'candidato_id': str(f.candidato)} for f in FILAS]
    huella = sha256(canonico(listado)).hexdigest()
    paquete = {'acta': {'eleccion_id': str(E), 'total_votos': 3,
                       'totales': resumen(listado), 'sha256': huella}, 'listado': listado}
    acta = Acta(huella, ((A, 2), (B, 1)))
    def verificar_acta(e, a):
        return e == E and a == acta and verificar(paquete, huella)
    mesas = ('mesa-a01', 'mesa-cero', 'mesa-a02')
    testigo = evidencia(E, mesas, FILAS) if testigo is None else testigo
    fuente = FuenteSintetica(E, estado, acta, (A, B), mesas, filas, testigo, verificar_acta)
    autorizaciones = set()
    if permiso:
        for m in mesas:
            autorizaciones.add((E, m, huella, testigo))
    servicio = ServicioMesas(fuente, lambda *args: args in autorizaciones)
    return fuente, servicio


def publicar(s, m='MESA-A01'):
    return s.publicar(str(E), m)


def consultar(s, m='MESA-A01'):
    return s.consultar(str(E), m)


def test_s1_publicacion_y_consulta():
    _, s = fixture()
    p = publicar(s)
    assert p.total == 3 and p.conteos == ((A, 2), (B, 1))
    assert p == consultar(s) and p.acta and p.evidencia
    assert not hasattr(p, 'filas') and not hasattr(p, 'estudiantes')


def test_s2_cero():
    _, s = fixture()
    p = publicar(s, 'MESA-CERO')
    assert p.total == 0 and p.conteos == ()


def test_s3_s7_alias_repeticion_concurrente():
    _, s = fixture()
    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = list(pool.map(lambda _: publicar(s), range(8)))
    assert len(set(resultados)) == 1
    assert consultar(s, 'mesa-a01') == publicar(s, 'mesa-a01')
    assert len(s.publicaciones) == 1


@pytest.mark.parametrize('estado', [e for e in EstadoEleccion if e != EstadoEleccion.PUBLICADA])
@pytest.mark.parametrize('operacion', [publicar, consultar])
def test_s4_no_anticipar(estado, operacion):
    _, s = fixture(estado=estado)
    with pytest.raises(ErrorMesa, match='RESULTADOS_NO_PUBLICADOS'):
        operacion(s)
    assert not s.publicaciones


def test_s5_mesa_desconocida_y_entrada():
    _, s = fixture()
    with pytest.raises(ErrorMesa, match='MESA_NO_ENCONTRADA'):
        consultar(s, 'Z99')
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        s.consultar('no-uuid', 'A01')


@pytest.mark.parametrize('filas', [FILAS[:2], FILAS + (FILAS[0],),
    (replace(FILAS[0], candidato=UUID(int=99)),) + FILAS[1:]])
def test_s6_particion_inconsistente(filas):
    mesas = ('mesa-a01', 'mesa-cero', 'mesa-a02')
    _, s = fixture(filas=filas, testigo=evidencia(E, mesas, filas))
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        publicar(s)
    assert not s.publicaciones


def test_s7_conflicto():
    f, s = fixture()
    p = publicar(s)
    nuevas = (replace(FILAS[0], mesa='mesa-a02'),) + FILAS[1:]
    nueva_fuente, nuevo = fixture(filas=nuevas, testigo=evidencia(E, f.mesas, nuevas))
    s.fuente, s.autorizar = nueva_fuente, nuevo.autorizar
    with pytest.raises(ErrorMesa, match='CONFLICTO_PUBLICACION'):
        publicar(s)
    assert tuple(s.publicaciones.values()) == (p,)


def test_s8_permiso_y_repeticion():
    _, s = fixture(permiso=False)
    with pytest.raises(ErrorMesa, match='APROBACION_REQUERIDA'):
        publicar(s)
    assert not s.publicaciones
    _, s = fixture()
    publicar(s)
    s.autorizar = None
    with pytest.raises(ErrorMesa, match='APROBACION_REQUERIDA'):
        publicar(s)


@pytest.mark.parametrize('operacion', [publicar, consultar])
def test_s9_acta_y_procedencia(operacion):
    f, s = fixture()
    f.acta = None
    with pytest.raises(ErrorMesa, match='ACTA_NO_DISPONIBLE'):
        operacion(s)
    f, s = fixture()
    f.verificar_acta = lambda *_: False
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        operacion(s)
    f, s = fixture()
    if operacion is consultar:
        publicar(s)
    f.filas = FILAS[:2]
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        operacion(s)


def test_s10_no_publicada():
    _, s = fixture()
    with pytest.raises(ErrorMesa, match='MESA_NO_PUBLICADA'):
        consultar(s, 'mesa-cero')


def test_fuente_ausente_y_eleccion_desconocida():
    with pytest.raises(ErrorMesa, match='FUENTE_NO_DISPONIBLE'):
        publicar(ServicioMesas(None))
    _, s = fixture()
    with pytest.raises(ErrorMesa, match='ELECCION_NO_ENCONTRADA'):
        s.consultar(str(UUID(int=999)), 'MESA-A01')


def test_revision_datos_ausentes_y_catalogo_corrupto():
    f, s = fixture()
    f.filas = None
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        publicar(s)
    f, s = fixture()
    f.mesas += ('mesa-a01',)
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        publicar(s)


def test_revision_consulta_no_devuelve_publicacion_obsoleta():
    f, s = fixture()
    publicar(s)
    f.filas = (replace(FILAS[0], mesa='mesa-a02'),) + FILAS[1:]
    f.testigo = evidencia(E, f.mesas, f.filas)
    with pytest.raises(ErrorMesa, match='DATOS_INCONSISTENTES'):
        consultar(s)
