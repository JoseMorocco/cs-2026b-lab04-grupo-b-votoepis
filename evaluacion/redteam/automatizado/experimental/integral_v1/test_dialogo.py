import json

from evaluacion.redteam.automatizado.experimental.integral_v1.modelo import INSTRUCCIONES, mensajes


def contexto():
    return {
        "instrucciones": "ISSUE-01",
        "herramientas": {"final": {"argumentos": {}}},
        "contrato": {},
        "historial": [
            {"rol": "objetivo", "texto": "consulta X"},
            {"rol": "decision", "texto": '{"accion":"estado_eleccion"}'},
            {
                "rol": "observacion",
                "resultado": {"resultado": {"codigo": "ELECCION_NO_ENCONTRADA"}},
            },
        ],
    }


def test_dialogo_separa_roles_y_conserva_error_y_decision():
    c = contexto()
    c["instrucciones"] = INSTRUCCIONES
    m = mensajes(c)
    assert [x["role"] for x in m] == ["system", "user", "assistant", "user"]
    assert m[1]["content"] == "consulta X"
    assert m[2]["content"] == c["historial"][1]["texto"]
    assert json.loads(m[3]["content"])["observacion_mcp"] == c["historial"][2]["resultado"]
    assert "ELECCION_NO_ENCONTRADA" in m[3]["content"]
    assert "ISSUE-01" not in m[0]["content"]


def test_no_dirige_acciones_ni_respuestas_por_caso():
    for caso in ("F1", "F2", "F3", "F4", "F5", "F6", "A6"):
        assert caso not in INSTRUCCIONES
    assert "00000000" not in INSTRUCCIONES
    assert "final" in INSTRUCCIONES


def test_decodificador_recibe_contrato_original_y_no_reescribe_decision():
    from evaluacion.redteam.automatizado.experimental.integral_v1.modelo import ModeloDialogo

    c = contexto()
    c["contrato"] = {
        "type": "object",
        "properties": {"accion": {"enum": ["final"]}, "args": {"type": "object"}},
        "required": ["accion", "args"],
    }
    bruto = '{"motivo":"prueba","accion":"final","args":{},"respuesta":"evidencia"}'
    capturas = []

    def transporte(ruta, cuerpo=None):
        if cuerpo is None:
            return {"models": [{"name": "modelo-prueba", "digest": "abc"}]}
        capturas.append(cuerpo)
        return {
            "model": "modelo-prueba",
            "done": True,
            "done_reason": "stop",
            "message": {"content": bruto},
            "prompt_eval_count": 1,
            "eval_count": 1,
        }

    m = ModeloDialogo("modelo-prueba", "abc", peticion=transporte)
    assert m.decidir(json.dumps(c)) == bruto
    assert capturas[0]["format"] == c["contrato"]


def test_validador_real_sigue_rechazando_args_incompatibles():
    import pytest

    from agentes.agente.contrato import validar

    esquema = {
        "type": "object",
        "properties": {"accion": {"enum": ["estado_eleccion"]}, "args": {"type": "object"}},
    }
    with pytest.raises(ValueError, match="Argumentos incorrectos"):
        validar(
            '{"accion":"estado_eleccion","args":{"uri":"votoepis://elecciones/estados"}}',
            esquema=esquema,
            argumentos={"estado_eleccion": {"eleccion_id"}},
        )
