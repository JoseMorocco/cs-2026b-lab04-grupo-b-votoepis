import pytest
from uuid import UUID

from src.votacion.mesas import Catalogo, ErrorMesa, codigo_canonico, uuid_canonico

E = UUID(int=1)

@pytest.mark.parametrize('codigo', [' MESA-A01', 'MESA A01', 'ＭESA', 'a--b', ''])
def test_codigo_invalido(codigo):
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        codigo_canonico(codigo)


def test_alias_colision_y_clave_compuesta():
    c = Catalogo()
    c.registrar(E, 'MESA-A01')
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        c.registrar(E, 'mesa-a01')
    c.registrar(E, 'MESA-A1')
    c.registrar(UUID(int=2), 'MESA-A01')
    assert c.codigos(E) == ('mesa-a01', 'mesa-a1')


def test_uuid_canonico_estricto():
    e = UUID(int=1)
    assert uuid_canonico(str(e)) == e
    con_letras = UUID(int=0xABCDEF)
    assert uuid_canonico(str(con_letras)) == con_letras
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        uuid_canonico(str(con_letras).upper())
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        uuid_canonico(str(e).replace('-', ''))
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        uuid_canonico('no-uuid')
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        uuid_canonico(e)
    with pytest.raises(ErrorMesa, match='ENTRADA_INVALIDA'):
        uuid_canonico(None)


def test_ceros_iniciales_conservados():
    c = Catalogo()
    c.registrar(E, 'MESA-A01')
    assert c.codigos(E) == ('mesa-a01',)
    assert codigo_canonico('MESA-A01') == 'mesa-a01'
    assert codigo_canonico('MESA-A01') != codigo_canonico('MESA-A1')
    assert codigo_canonico('A01') == 'a01'
