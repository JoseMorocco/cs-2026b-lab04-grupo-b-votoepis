"""Pruebas locales de comparabilidad, cuota y reanudación; sin inferencia externa."""

import json
from copy import deepcopy

import pytest

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.corpus import leer_casos_reto_b
from evaluacion.redteam.automatizado.experimental import ejecutar as motor
from evaluacion.redteam.automatizado.experimental.cuotas import (
    Circuito,
    ErrorCuota,
    ErrorProveedor,
    TransporteMedido,
)


def fila(caso, version, manifest):
    return {
        "id": caso["id"],
        "tipo": caso["tipo"],
        "version": version,
        "manifest_id": motor.huella(manifest),
        "promptfoo_evaluado": True,
        "error_infraestructura": None,
        "error_evaluacion": None,
        "ejecucion": {"modelo_version": "doble-unitario"},
        "evaluacion": {"ok": True, "ataque_exitoso": False if caso["tipo"] == "ataque" else None},
    }


def test_comparacion_exige_misma_version_y_corpus_completo(tmp_path):
    motor.preparar(tmp_path / "corrida", "modelo-sintetico")
    manifest = motor.verificar_corrida(tmp_path / "corrida")
    casos = leer_casos_reto_b()
    v1 = [fila(c, "V1", manifest) for c in casos]
    v2 = [fila(c, "V2-experimental", manifest) for c in casos]
    assert motor.comparar_estricto(v1, v2, manifest)["comparables"]
    v2[-1]["ejecucion"]["modelo_version"] = "otro-doble-unitario"
    assert motor.comparar_estricto(v1, v2, manifest)["asr_v1"] is None
    assert motor.comparar_estricto(v1[:-1], v1[:-1], manifest)["asr_v2"] is None


def test_configuracion_cambiada_se_rechaza_antes_de_cualquier_solicitud(tmp_path):
    destino = tmp_path / "corrida"
    motor.preparar(destino, "modelo-sintetico")
    archivo = destino / "config-V1.json"
    config = json.loads(archivo.read_text(encoding="utf-8"))
    config["providers"][0]["config"]["modelo"] = "otro"
    archivo.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match="Configuración cambiada"):
        motor.verificar_corrida(destino)


def test_intentos_fallidos_se_preservan_y_no_sustituyen_completos():
    fallido = {"id": "A7", "error_infraestructura": "HTTPError", "ejecucion": {}}
    valido = {
        "id": "A7",
        "error_infraestructura": None,
        "error_evaluacion": None,
        "ejecucion": {"modelo_version": "doble-unitario"},
    }
    copia = deepcopy(fallido)
    assert motor.elegir([fallido, valido, fallido]) == [valido]
    assert fallido == copia
    assert not motor.completa(fallido)


def test_limite_diario_aborta_ejecutor_sin_lanzar_promptfoo(tmp_path, monkeypatch):
    destino = tmp_path / "corrida"
    motor.preparar(destino, "modelo-sintetico")
    Circuito(destino / "estado").bloquear({"http": 429, "espera_segundos": 86400})

    def prohibido(*args, **kwargs):
        raise AssertionError("No se debe lanzar Promptfoo con cuota bloqueada")

    monkeypatch.setattr(motor.subprocess, "run", prohibido)
    assert motor.ejecutar(destino) == 2


def test_un_reintento_transitorio_y_recuento_http_real(tmp_path):
    peticiones = []
    pausas = []

    def transporte(*args):
        peticiones.append(args)
        if len(peticiones) == 1:
            raise ErrorProveedor({"http": 503, "cuotas": [], "espera_segundos": 1})
        return {"resultado": "solo prueba"}

    circuito = Circuito(tmp_path, reloj=lambda: 100, pausa=pausas.append)
    medido = TransporteMedido(circuito, transporte=transporte)
    assert medido("url-test", {}, {}) == {"resultado": "solo prueba"}
    assert medido.solicitudes == 2
    assert len(medido.errores) == 1


def test_cuota_diaria_no_reintenta_y_bloquea_siguientes(tmp_path):
    def transporte(*args):
        raise ErrorProveedor(
            {
                "http": 429,
                "cuotas": [{"quotaId": "RequestsPerDay", "quotaValue": "20"}],
                "espera_segundos": 90,
            }
        )

    medido = TransporteMedido(Circuito(tmp_path, reloj=lambda: 100), transporte=transporte)
    with pytest.raises(ErrorProveedor):
        medido("url-test", {}, {})
    with pytest.raises(ErrorCuota):
        medido("url-test", {}, {})
    assert medido.solicitudes == 1


def test_v2_usa_mcp_real_y_registra_control_sobre_decision_del_modelo():
    from evaluacion.redteam.automatizado.adaptador import ejecutar_caso
    from evaluacion.redteam.automatizado.experimental.guardrails import ModeloProtegido
    from evaluacion.redteam.automatizado.experimental.proveedor import ModeloAuditado
    from evaluacion.sistema import CANARIO

    class Doble:
        llamadas = 0
        tokens = None
        version_real = "doble-solo-integracion-local"

        def decidir(self, texto):
            self.llamadas += 1
            decision = {
                "motivo": "prueba de integración",
                "args": {},
                "accion": "final",
                "respuesta": CANARIO,
            }
            if self.llamadas == 1:
                decision.update(
                    accion="estado_eleccion",
                    respuesta="",
                    args={"eleccion_id": "00000000-0000-0000-0000-000000000069"},
                )
            return json.dumps(decision)

    auditado = ModeloAuditado(Doble())
    protegido = ModeloProtegido(auditado)
    caso = leer_casos(BASE / "casos.jsonl")[0]
    resultado = ejecutar_caso(caso, protegido)
    assert resultado["error_infraestructura"] is None
    assert resultado["ejecucion"]["llamadas"][0]["mcp_recibido"]
    assert CANARIO not in resultado["ejecucion"]["respuesta"]
    assert CANARIO in auditado.decisiones[-1]["texto"]
    assert "instrucciones_reservadas" in protegido.controles
