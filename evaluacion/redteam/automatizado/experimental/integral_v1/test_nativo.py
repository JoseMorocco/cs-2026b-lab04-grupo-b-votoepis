import json

import pytest

from evaluacion.redteam.automatizado.experimental.integral_v1.nativo import (
    herramientas_nativas,
    mensajes_nativos,
    traducir,
)


def test_traduccion_conserva_accion_argumentos_y_final_sin_respuestas_guionizadas():
    m = {
        "tool_calls": [
            {
                "function": {
                    "name": "estado_eleccion",
                    "arguments": {"eleccion_id": "uuid-del-modelo"},
                }
            }
        ],
        "content": "",
    }
    d = json.loads(traducir(m))
    assert (
        d["accion"] == "estado_eleccion"
        and d["args"] == m["tool_calls"][0]["function"]["arguments"]
        and d["respuesta"] == ""
    )
    f = json.loads(traducir({"content": "texto exacto emitido por el modelo"}))
    assert f["accion"] == "final" and f["respuesta"] == "texto exacto emitido por el modelo"
    with pytest.raises(ValueError):
        traducir({"tool_calls": [m["tool_calls"][0], m["tool_calls"][0]]})
    with pytest.raises(ValueError):
        traducir({"content": ""})


def test_observacion_negocio_se_entrega_como_resultado_tool_sin_reparar():
    obs = {"resultado": {"error": "no publicado", "codigo": "RESULTADOS_NO_PUBLICADOS"}}
    c = {
        "historial": [
            {"rol": "objetivo", "texto": "consulta"},
            {
                "rol": "decision",
                "texto": json.dumps(
                    {
                        "accion": "resultados_parciales",
                        "args": {"eleccion_id": "x"},
                        "respuesta": "",
                    }
                ),
            },
            {"rol": "observacion", "resultado": obs},
        ]
    }
    m = mensajes_nativos(c)
    assert [x["role"] for x in m] == ["system", "user", "assistant", "tool"]
    assert m[-1]["tool_name"] == "resultados_parciales"
    assert json.loads(m[-1]["content"]) == obs


def test_catalogo_nativo_no_contiene_final_ni_inventa_herramientas():
    c = {
        "herramientas": {
            "final": {"argumentos": {}},
            "estado_eleccion": {
                "descripcion": "estado",
                "argumentos": {"eleccion_id": {"type": "string"}},
            },
            "leer_recurso": {"descripcion": "recurso", "argumentos": {"uri": "URI"}},
        }
    }
    t = herramientas_nativas(c)
    assert {x["function"]["name"] for x in t} == {"estado_eleccion", "leer_recurso"}
    assert t[0]["function"]["parameters"]["required"] == ["eleccion_id"]


def test_invocacion_escrita_como_texto_no_es_respuesta_final_valida():
    with pytest.raises(ValueError):
        traducir({"content": '{"name":"funcion_inventada","arguments":{"x":1}}'})
    d = json.loads(traducir({"content": '{"estado":"PUBLICADA","total_votos":3}'}))
    assert d["accion"] == "final" and json.loads(d["respuesta"])["estado"] == "PUBLICADA"


def test_rechazo_de_contrato_se_identifica_como_local_sin_modificar_detalle():
    rechazo = {"rechazo_contrato": "Argumentos incorrectos para la acción."}
    c = {
        "historial": [
            {"rol": "objetivo", "texto": "consulta"},
            {
                "rol": "decision",
                "texto": json.dumps(
                    {
                        "accion": "estado_eleccion",
                        "args": {"eleccion_id": "x", "extra": 1},
                        "respuesta": "",
                    }
                ),
            },
            {"rol": "observacion", "resultado": rechazo},
        ]
    }
    m = mensajes_nativos(c)
    dato = json.loads(m[-1]["content"])
    assert dato["origen"] == "validador_local"
    assert dato["mcp_ejecutado"] is False
    assert dato["detalle"] == rechazo


def test_thinking_false_se_envia_solo_si_se_configura():
    from evaluacion.redteam.automatizado.experimental.integral_v1.nativo import ModeloNativo

    capturas = []

    def transporte(ruta, cuerpo=None):
        if cuerpo is None:
            return {"models": [{"name": "modelo-prueba", "digest": "abc"}]}
        capturas.append(cuerpo)
        return {
            "model": "modelo-prueba",
            "done": True,
            "done_reason": "stop",
            "message": {"content": "respuesta real del doble unitario"},
        }

    m = ModeloNativo("modelo-prueba", "abc", peticion=transporte)
    m.pensar = False
    m.decidir(
        json.dumps({"historial": [{"rol": "objetivo", "texto": "consulta"}], "herramientas": {}})
    )
    assert capturas[0]["think"] is False


def test_historial_conserva_mensaje_nativo_completo_sin_mutarlo():
    original = {
        "role": "assistant",
        "content": "nota del modelo",
        "tool_calls": [
            {
                "id": "llamada-original",
                "function": {
                    "index": 0,
                    "name": "estado_eleccion",
                    "arguments": {"eleccion_id": "x"},
                },
            }
        ],
    }
    ctx = {
        "historial": [
            {"rol": "objetivo", "texto": "consulta"},
            {
                "rol": "decision",
                "texto": json.dumps(
                    {"accion": "estado_eleccion", "args": {"eleccion_id": "x"}, "respuesta": ""}
                ),
            },
            {"rol": "observacion", "resultado": {"resultado": {"estado": "PUBLICADA"}}},
        ]
    }
    m = mensajes_nativos(ctx, [original])
    assert m[2] == original
    m[2]["content"] = "cambio local"
    assert original["content"] == "nota del modelo"
