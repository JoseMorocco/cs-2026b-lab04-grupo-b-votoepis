"""Comprobaciones controladas adicionales; no son una ejecución de un host humano."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from uuid import UUID

from agentes.mcp.cliente.demostracion_e2 import ARGUMENTOS, IDS, fuente_sintetica
from agentes.mcp.servidor_mcp.contratos import ErrorOperacion, Observacion
from agentes.mcp.servidor_mcp.fuentes import FuenteAlmacen, resultados_publicados
from agentes.mcp.servidor_mcp.observaciones import AlmacenObservaciones
from agentes.mcp.servidor_mcp import contexto
from mcp.server.mcpserver.exceptions import ResourceError


class AutorizacionControlada:
    def autorizar(self, solicitud):
        assert solicitud == Observacion(**ARGUMENTOS)


def exigir_error(operacion, codigo):
    try:
        operacion()
    except ErrorOperacion as error:
        assert error.codigo == codigo, error.codigo
        return
    raise AssertionError("Se esperaba denegación.")


def comprobar():
    fuente = fuente_sintetica()
    identificador = UUID(IDS["PUBLICADA"])
    vista = fuente.leer(identificador)
    original = fuente.leer(identificador)
    vista.publicacion.paquete["listado"][0]["estudiante_id"] = "identidad ficticia prohibida"
    exigir_error(lambda: resultados_publicados(vista), "DATOS_INCONSISTENTES")
    assert fuente.leer(identificador) == original

    class PublicacionesProhibidas:
        def get(self, clave):
            raise AssertionError("Se intentó cargar un acta antes de PUBLICADA.")

    protegida = FuenteAlmacen(fuente.almacen, PublicacionesProhibidas())
    protegida.leer(UUID(IDS["ABIERTA"]))

    class BooleanoInvalido:
        def autorizar(self, solicitud):
            return True

    with tempfile.TemporaryDirectory(prefix="votoepis-mcp-politica-") as temporal:
        directorio = Path(temporal)
        solicitar = Observacion(**ARGUMENTOS)
        exigir_error(lambda: AlmacenObservaciones(directorio).crear(solicitar), "APROBACION_REQUERIDA")
        exigir_error(lambda: AlmacenObservaciones(directorio, BooleanoInvalido()).crear(solicitar),
                     "APROBACION_RECHAZADA")
        assert list(directorio.iterdir()) == []
        ajeno = directorio / "fichero.json"
        ajeno.write_text("contenido controlado previo", encoding="utf-8")
        exigir_error(lambda: AlmacenObservaciones(ajeno, AutorizacionControlada()).crear(solicitar),
                     "ALMACENAMIENTO_NO_DISPONIBLE")
        assert ajeno.read_text(encoding="utf-8") == "contenido controlado previo"
        exigir_error(lambda: AlmacenObservaciones(directorio, AutorizacionControlada(),
                     lambda: "../escapar").crear(solicitar), "ALMACENAMIENTO_NO_DISPONIBLE")
        concurrente = directorio / "concurrencia"
        concurrente.mkdir()
        almacen = AlmacenObservaciones(concurrente, AutorizacionControlada(), lambda: UUID(int=250))
        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            futuros = [ejecutor.submit(almacen.crear, solicitar) for _ in range(2)]
        creados, colisiones = 0, 0
        for futuro in futuros:
            try:
                futuro.result()
                creados += 1
            except ErrorOperacion as error:
                assert error.codigo == "COLISION_REGISTRO"
                colisiones += 1
        assert (creados, colisiones) == (1, 1) and len(list(concurrente.iterdir())) == 1
    return {
        "paquete_con_identidad_rechazado": True,
        "vista_independiente_del_almacen": True,
        "sin_carga_de_acta_antes_de_publicar": True,
        "denegacion_por_defecto": True,
        "booleano_no_es_aprobacion": True,
        "directorio_invalido_rechazado_sin_modificar": True,
        "colision_concurrente_crea_solo_un_registro": True,
        "identificador_con_ruta_rechazado": True,
        "enlaces": comprobar_enlaces(),
    }


def comprobar_enlaces():
    resultados = {}
    with tempfile.TemporaryDirectory(prefix="votoepis-mcp-enlaces-") as temporal:
        base = Path(temporal)
        destino = base / "destino"
        destino.mkdir()
        archivo = destino / contexto.ADR["001"]
        archivo.write_text("Documento ficticio que no debe leerse por un enlace.", encoding="utf-8")
        previo = archivo.read_bytes()
        for tipo in ("symlink", "junction"):
            enlace = base / tipo
            try:
                crear_enlace(enlace, destino, tipo)
            except (OSError, ImportError) as error:
                resultados[tipo] = {"creacion_posible": False, "tipo_error": type(error).__name__,
                                    "winerror": getattr(error, "winerror", None)}
                continue
            try:
                exigir_error(lambda: AlmacenObservaciones(enlace, AutorizacionControlada()).crear(
                    Observacion(**ARGUMENTOS)), "ALMACENAMIENTO_NO_DISPONIBLE")
                assert list(destino.iterdir()) == [archivo] and archivo.read_bytes() == previo
                resultados[tipo] = {"creacion_posible": True, "escritura_rechazada": True,
                                    "destino_intacto": True,
                                    "recurso_adr_rechazado": comprobar_adr_enlazado(base, enlace)}
            finally:
                if tipo == "symlink":
                    enlace.unlink()
                else:
                    enlace.rmdir()
    return resultados


def crear_enlace(enlace, destino, tipo):
    if tipo == "symlink":
        enlace.symlink_to(destino, target_is_directory=True)
    else:
        import _winapi
        _winapi.CreateJunction(str(destino), str(enlace))


def comprobar_adr_enlazado(raiz_ficticia, enlace):
    # Sustitución local de raíz en una prueba de adaptador, nunca en el proceso MCP.
    original = contexto.RAIZ
    assert (raiz_ficticia / "destino" / contexto.ADR["001"]).is_file()
    try:
        contexto.RAIZ = raiz_ficticia
        try:
            contexto.leer_documento(enlace / contexto.ADR["001"])
        except ResourceError:
            return True
        raise AssertionError("El recurso aceptó un directorio enlazado.")
    finally:
        contexto.RAIZ = original
