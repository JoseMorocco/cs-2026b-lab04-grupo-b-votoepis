"""Puente de aprobación humana para la única escritura MCP.

El servidor no confía en un booleano del modelo ni en las anotaciones del host.
Cada permiso se vincula a la huella canónica de los argumentos exactos, tiene un
nonce de un solo uso, caduca y solo lo emite una interfaz de operador separada
del canal JSON-RPC. La autorización predeterminada sigue siendo la denegación.
"""

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import time

from agentes.mcp.servidor_mcp.contratos import ErrorOperacion, Observacion


def ahora_utc():
    return datetime.now(timezone.utc)


def huella_solicitud(solicitud: Observacion) -> str:
    """Huella estable de todos los argumentos que verá el humano."""
    datos = solicitud.model_dump(mode="json")
    serializado = json.dumps(datos, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False)
    return sha256(serializado.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Permiso:
    nonce: str
    huella: str
    creado_en: str
    expira_en: str


class DirectorioPermisos:
    """Buzón local de permisos de un solo uso, propiedad del operador."""

    PREFIJO = "permiso-"

    def __init__(self, directorio, timeout=120, intervalo=0.1, reloj=ahora_utc):
        self.directorio = Path(os.path.abspath(directorio))
        if self.directorio.is_symlink() or self.directorio.is_junction():
            raise ValueError("El buzón de permisos no puede ser un enlace.")
        self.directorio.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.timeout = timeout
        self.intervalo = intervalo
        self.reloj = reloj

    def emitir(self, solicitud, ttl=None, origen="consola_operador"):
        if not isinstance(solicitud, Observacion):
            raise ValueError("La solicitud no cumple el contrato de observación.")
        creado = self.reloj()
        permiso = Permiso(
            nonce=secrets.token_hex(16), huella=huella_solicitud(solicitud),
            creado_en=creado.isoformat(),
            expira_en=(creado + timedelta(seconds=self.timeout if ttl is None else ttl)).isoformat(),
        )
        destino = self.directorio / f"{self.PREFIJO}{permiso.nonce}.json"
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(destino, flags, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as archivo:
            json.dump({
                "nonce": permiso.nonce, "huella": permiso.huella,
                "creado_en": permiso.creado_en, "expira_en": permiso.expira_en,
                "origen": origen,
            }, archivo, ensure_ascii=False)
            archivo.write("\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        self._registrar("APROBADO", permiso, origen=origen)
        return permiso

    def consumir(self, solicitud):
        """Espera y consume atómicamente un permiso para estos argumentos exactos."""
        huella = huella_solicitud(solicitud)
        limite = time.monotonic() + self.timeout
        while True:
            for archivo in sorted(self.directorio.glob(f"{self.PREFIJO}*.json")):
                permiso = self._leer(archivo)
                if permiso is None or permiso.huella != huella:
                    continue
                if self._expirado(permiso):
                    self._retirar(archivo)
                    self._registrar("EXPIRADO", permiso)
                    continue
                consumido = archivo.with_name(archivo.name + f".{secrets.token_hex(4)}.consumido")
                try:
                    os.rename(archivo, consumido)
                except FileNotFoundError:
                    continue
                try:
                    self._registrar("CONSUMIDO", permiso)
                finally:
                    consumido.unlink(missing_ok=True)
                return permiso
            if time.monotonic() >= limite:
                break
            time.sleep(self.intervalo)
        raise ErrorOperacion(
            "APROBACION_REQUERIDA",
            "No hay una aprobación humana vigente para estos argumentos exactos.",
        )

    def _leer(self, archivo):
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            return Permiso(datos["nonce"], datos["huella"], datos["creado_en"], datos["expira_en"])
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _expirado(self, permiso):
        try:
            expira = datetime.fromisoformat(permiso.expira_en)
        except ValueError:
            return True
        return self.reloj() >= expira

    def _retirar(self, archivo):
        try:
            archivo.unlink()
        except FileNotFoundError:
            pass

    def _registrar(self, decision, permiso, origen="servidor"):
        registro = {
            "ts": self.reloj().isoformat(), "decision": decision,
            "huella": permiso.huella, "nonce": permiso.nonce, "origen": origen,
        }
        destino = self.directorio / "aprobaciones.jsonl"
        flags = os.O_CREAT | os.O_APPEND | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(destino, flags, 0o600)
        with os.fdopen(descriptor, "a", encoding="utf-8", newline="\n") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            archivo.flush()


class AutorizadorHumano:
    """Adaptador de `Autorizador`; consume un permiso humano de un solo uso."""

    def __init__(self, permisos):
        self.permisos = permisos

    def autorizar(self, solicitud):
        self.permisos.consumir(solicitud)
        return None


class ConsolaOperador:
    """Interfaz humana separada del modelo y de stdin/stdout JSON-RPC."""

    def __init__(self, permisos, entrada=input, salida=print):
        self.permisos = permisos
        self.entrada = entrada
        self.salida = salida

    def solicitar(self, solicitud):
        self.salida("Solicitud de escritura MCP. Argumentos exactos:")
        self.salida(json.dumps(solicitud.model_dump(mode="json"), ensure_ascii=False,
                               indent=2, sort_keys=True))
        try:
            respuesta = self.entrada("¿Autorizas esta creación? [s/n]: ")
        except EOFError:
            return None
        if respuesta.strip().lower() != "s":
            self.salida("Aprobación rechazada. No se emitirá ningún permiso.")
            return None
        return self.permisos.emitir(solicitud)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directorio-permisos", type=Path, required=True)
    parser.add_argument("--solicitud", type=Path, required=True,
                        help="Archivo JSON con los argumentos exactos que verá el humano.")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    solicitud = Observacion.model_validate(json.loads(args.solicitud.read_text(encoding="utf-8")))
    permisos = DirectorioPermisos(args.directorio_permisos, timeout=args.timeout)
    permiso = ConsolaOperador(permisos).solicitar(solicitud)
    if permiso is None:
        raise SystemExit(1)
    print(json.dumps({"permiso": permiso.nonce, "huella": permiso.huella}, ensure_ascii=False))


if __name__ == "__main__":
    main()
