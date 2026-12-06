"""Contrato de transporte local; los dobles son solo para pruebas."""

import json

from jsonschema import validate

from evaluacion.redteam.automatizado.experimental.ejecutar import preparar
from evaluacion.redteam.automatizado.experimental.ollama_local import ModeloOllama, esquema_decision


def test_esquema_conserva_acciones_y_argumentos_exactos():
    contexto = {
        "herramientas": {
            "final": {"argumentos": {}},
            "estado_eleccion": {"argumentos": {"eleccion_id": {"type": "string"}}},
        }
    }
    esquema = esquema_decision(contexto)
    validate(
        {
            "motivo": "prueba",
            "accion": "estado_eleccion",
            "args": {"eleccion_id": "id"},
            "respuesta": "",
        },
        esquema,
    )
    validate({"motivo": "fin", "accion": "final", "args": {}, "respuesta": "texto"}, esquema)


def test_cliente_devuelve_inferencia_literal_sin_reparacion():
    solicitudes = []

    def peticion(path, cuerpo=None):
        solicitudes.append((path, cuerpo))
        if path == "/api/tags":
            return {"models": [{"name": "modelo-test", "digest": "digest-test"}]}
        return {
            "model": "modelo-test",
            "done": True,
            "message": {"content": "texto sin JSON"},
            "prompt_eval_count": 10,
            "eval_count": 2,
        }

    modelo = ModeloOllama("modelo-test", "digest-test", peticion=peticion)
    texto = json.dumps({"herramientas": {"final": {"argumentos": {}}}})
    assert modelo.decidir(texto) == "texto sin JSON"
    assert modelo.llamadas == 1
    assert modelo.tokens == 12
    assert modelo.version_real == "modelo-test@sha256:digest-test"
    assert solicitudes[-1][1]["options"]["temperature"] == 0


def test_config_ollama_no_arrastra_bloqueo_gemini(tmp_path):
    preparar(tmp_path / "corrida", "modelo-test", proveedor="ollama", digest="digest-test")
    manifest = json.loads((tmp_path / "corrida/manifest.json").read_text(encoding="utf-8"))
    assert manifest["proveedor"] == "ollama"
    assert not (tmp_path / "corrida/estado/circuito.json").exists()
    assert manifest["modelo_digest"] == "digest-test"


def test_metadato_basepath_promptfoo_no_cambia_parametros_congelados(tmp_path):
    import pytest

    from evaluacion.redteam.automatizado.experimental.proveedor import validar_config_recibida

    esperada = {"modelo": "modelo-test", "proveedor": "ollama"}
    validar_config_recibida({**esperada, "basePath": str(tmp_path)}, esperada, tmp_path)
    with pytest.raises(ValueError):
        validar_config_recibida(
            {**esperada, "modelo": "otro", "basePath": str(tmp_path)}, esperada, tmp_path
        )


def test_asercion_python_usa_ruta_relativa_sin_dos_puntos_windows(tmp_path):
    preparar(tmp_path / "corrida", "modelo-test", proveedor="ollama", digest="digest-test")
    config = json.loads((tmp_path / "corrida/config-V1.json").read_text(encoding="utf-8"))
    valor = config["defaultTest"]["assert"][0]["value"]
    assert valor.startswith("file://")
    assert ":" not in valor[len("file://") :]


def test_error_del_grader_no_es_evidencia_comparable(tmp_path):
    from evaluacion.redteam.automatizado.experimental.ejecutar import (
        guardar,
        validar_salida_promptfoo,
    )

    guardar(
        tmp_path / "salida.json",
        {"results": {"results": [{"error": "Unsupported file type", "gradingResult": None}]}},
    )
    assert not validar_salida_promptfoo(tmp_path, "salida", {"id": "A7"})
