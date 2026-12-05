import re
from uuid import UUID


class ErrorMesa(ValueError):
    """Código de error público sin datos electorales."""


def codigo_canonico(codigo):
    if not isinstance(codigo, str) or not re.fullmatch(r'[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*', codigo):
        raise ErrorMesa('ENTRADA_INVALIDA')
    return codigo.casefold()


def uuid_canonico(valor):
    try:
        resultado = UUID(valor)
    except (ValueError, TypeError, AttributeError):
        raise ErrorMesa('ENTRADA_INVALIDA') from None
    if str(resultado) != valor:
        raise ErrorMesa('ENTRADA_INVALIDA')
    return resultado


class Catalogo:
    def __init__(self):
        self._claves = set()

    def registrar(self, eleccion, codigo):
        if not isinstance(eleccion, UUID):
            raise ErrorMesa('ENTRADA_INVALIDA')
        clave = (eleccion, codigo_canonico(codigo))
        if clave in self._claves:
            raise ErrorMesa('ENTRADA_INVALIDA')
        self._claves.add(clave)

    def codigos(self, eleccion):
        return tuple(sorted(c for e, c in self._claves if e == eleccion))
