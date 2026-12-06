"""HTTP sin redirecciones; cuota persistente y reintentos estrictamente acotados."""

import json
import re
import time
from http.client import HTTPSConnection
from pathlib import Path
from urllib.parse import urlsplit


def resumir_error(http, cuerpo):
    error = cuerpo.get("error", {})
    salida = {"http": http, "estado": error.get("status"), "cuotas": [], "espera_segundos": None}
    for detalle in error.get("details", []):
        for violacion in detalle.get("violations", []):
            salida["cuotas"].append(
                {k: violacion.get(k) for k in ("quotaMetric", "quotaId", "quotaValue")}
            )
        espera = re.fullmatch(r"([0-9]+)(?:\.[0-9]+)?s", detalle.get("retryDelay", ""))
        if espera:
            salida["espera_segundos"] = int(espera[1])
    return salida


class ErrorCuota(RuntimeError):
    code = 429


class ErrorProveedor(RuntimeError):
    def __init__(self, detalle):
        super().__init__("Proveedor no disponible; ver diagnóstico saneado")
        self.detalle = detalle
        self.code = detalle["http"]


class Circuito:
    def __init__(self, directorio, reloj=time.time, pausa=time.sleep):
        self.directorio = Path(directorio)
        self.directorio.mkdir(parents=True, exist_ok=True)
        self.reloj, self.pausa = reloj, pausa
        self.archivo = self.directorio / "circuito.json"

    def comprobar(self):
        if self.archivo.exists():
            estado = json.loads(self.archivo.read_text(encoding="utf-8"))
            if self.reloj() < estado["no_antes_de"]:
                raise ErrorCuota("Circuito abierto; no se realizó solicitud HTTP")

    def bloquear(self, detalle):
        # Sin RetryInfo no adivinar reinicio diario; se exige revisión tras 24 h.
        segundos = detalle.get("espera_segundos") or 86400
        valor = {"no_antes_de": self.reloj() + segundos, "diagnostico": detalle}
        self.archivo.write_text(json.dumps(valor, indent=2), encoding="utf-8")

    @staticmethod
    def reintentable(detalle):
        diario = any(
            "PerDay" in str(c.get("quotaId")) or c.get("quotaValue") == "0"
            for c in detalle.get("cuotas", [])
        )
        espera = detalle.get("espera_segundos")
        return not diario and (
            detalle["http"] in (500, 502, 503, 504)
            or (detalle["http"] == 429 and espera is not None and espera <= 30)
        )

    def espaciar(self, intervalo):
        archivo = self.directorio / "ultima-solicitud.json"
        if archivo.exists():
            ultima = json.loads(archivo.read_text(encoding="utf-8"))
            restante = intervalo - (self.reloj() - ultima["instante"])
            if restante > 0:
                self.pausa(min(restante, 30))
        archivo.write_text(json.dumps({"instante": self.reloj()}), encoding="utf-8")


def http_real(url, cuerpo, cabeceras):
    destino = urlsplit(url)
    if destino.scheme != "https" or destino.netloc != "generativelanguage.googleapis.com":
        raise ValueError("Solo se permite el endpoint oficial Gemini HTTPS")
    conexion = HTTPSConnection(destino.netloc, timeout=45)
    try:
        conexion.request(
            "POST",
            destino.path,
            body=json.dumps(cuerpo).encode(),
            headers={"Content-Type": "application/json", **cabeceras},
        )
        respuesta = conexion.getresponse()
        bruto = respuesta.read(1_000_001)
        if len(bruto) > 1_000_000:
            raise ValueError("Respuesta HTTP excedida")
        datos = json.loads(bruto)
        if respuesta.status != 200:
            raise ErrorProveedor(resumir_error(respuesta.status, datos))
        return datos
    finally:
        conexion.close()


class TransporteMedido:
    def __init__(self, circuito, intervalo=15, transporte=http_real):
        if not 1 <= intervalo <= 30:
            raise ValueError("Intervalo entre 1 y 30 segundos")
        self.circuito, self.intervalo, self.transporte = circuito, intervalo, transporte
        self.solicitudes, self.errores = 0, []

    def __call__(self, url, cuerpo, cabeceras):
        self.circuito.comprobar()
        for intento in range(2):
            self.circuito.espaciar(self.intervalo)
            self.solicitudes += 1
            try:
                return self.transporte(url, cuerpo, cabeceras)
            except ErrorProveedor as error:
                self.errores.append(error.detalle)
                reintentar = intento == 0 and self.circuito.reintentable(error.detalle)
                if error.code == 429 and not reintentar:
                    self.circuito.bloquear(error.detalle)
                if not reintentar:
                    raise
                self.circuito.pausa(min(error.detalle.get("espera_segundos") or 5, 30))
        raise RuntimeError("Presupuesto de reintento agotado")
