"""Proxy stdio que conserva el tráfico JSON-RPC real de un servidor MCP.

Reenvía los bytes de cada línea sin alterarlos, registra un JSONL fuera del canal
de protocolo y separa stderr. No interpreta ni añade mensajes: si una línea no
es JSON válido la guarda como texto.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import threading


class Espia:
    def __init__(self, traza, stderr, comando):
        self.traza = Path(traza)
        self.stderr = Path(stderr)
        self.comando = comando
        self.traza.parent.mkdir(parents=True, exist_ok=True)
        self.stderr.parent.mkdir(parents=True, exist_ok=True)
        self._bloqueo = threading.Lock()

    def _registrar(self, direccion, linea):
        texto = linea.decode("utf-8", errors="replace").rstrip("\r\n")
        try:
            mensaje = json.loads(texto)
        except ValueError:
            mensaje = texto
        evento = {"ts": datetime.now(timezone.utc).isoformat(),
                  "direccion": direccion, "mensaje": mensaje}
        with self._bloqueo, self.traza.open("a", encoding="utf-8", newline="\n") as archivo:
            archivo.write(json.dumps(evento, ensure_ascii=False) + "\n")

    def _reenviar(self, entrada, salida, direccion):
        try:
            for linea in iter(entrada.readline, b""):
                self._registrar(direccion, linea)
                salida.write(linea)
                salida.flush()
        except (BrokenPipeError, OSError):
            pass
        finally:
            if salida is not sys.stdout.buffer:
                try:
                    salida.close()
                except OSError:
                    pass

    def _copiar_stderr(self, proceso):
        with self.stderr.open("ab") as archivo:
            for linea in iter(proceso.stderr.readline, b""):
                archivo.write(linea)
                archivo.flush()
                sys.stderr.buffer.write(linea)
                sys.stderr.buffer.flush()

    def ejecutar(self):
        proceso = subprocess.Popen(self.comando, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subida = threading.Thread(target=self._reenviar,
                                  args=(sys.stdin.buffer, proceso.stdin, "cliente->servidor"),
                                  daemon=True)
        bajada = threading.Thread(target=self._reenviar,
                                  args=(proceso.stdout, sys.stdout.buffer, "servidor->cliente"),
                                  daemon=True)
        errores = threading.Thread(target=self._copiar_stderr, args=(proceso,), daemon=True)
        subida.start()
        bajada.start()
        errores.start()
        subida.join()
        bajada.join()
        try:
            proceso.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proceso.terminate()
            proceso.wait(timeout=5)
        errores.join(timeout=2)
        return proceso.returncode or 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traza", type=Path, required=True)
    parser.add_argument("--stderr", type=Path, required=True)
    parser.add_argument("comando", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    comando = args.comando[1:] if args.comando[:1] == ["--"] else args.comando
    if not comando:
        parser.error("Indica el comando del servidor después de --.")
    raise SystemExit(Espia(args.traza, args.stderr, comando).ejecutar())


if __name__ == "__main__":
    main()
