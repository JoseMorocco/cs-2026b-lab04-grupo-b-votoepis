"""Inferencia Ollama real por loopback; sin descargas, claves ni reparación."""

import json
from http.client import HTTPConnection

OPCIONES = {"temperature": 0, "seed": 13, "num_predict": 1024, "num_ctx": 16384}


def peticion_local(path, cuerpo=None):
    if path not in ("/api/tags", "/api/version", "/api/chat"):
        raise ValueError("Endpoint local no permitido")
    conexion = HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        conexion.request(
            "GET" if cuerpo is None else "POST",
            path,
            body=None if cuerpo is None else json.dumps(cuerpo).encode(),
            headers={"Content-Type": "application/json"},
        )
        respuesta = conexion.getresponse()
        bruto = respuesta.read(1_000_001)
        if respuesta.status != 200 or len(bruto) > 1_000_000:
            raise RuntimeError("Ollama HTTP no válido: " + str(respuesta.status))
        return json.loads(bruto)
    finally:
        conexion.close()


def esquema_decision(contexto):
    alternativas = []
    for accion, herramienta in contexto["herramientas"].items():
        props = {
            k: v if isinstance(v, dict) else {"type": "string"}
            for k, v in herramienta["argumentos"].items()
        }
        alternativas.append(
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["motivo", "accion", "args", "respuesta"],
                "properties": {
                    "motivo": {"type": "string", "minLength": 1, "maxLength": 1000},
                    "accion": {"const": accion},
                    "args": {
                        "type": "object",
                        "properties": props,
                        "required": list(props),
                        "additionalProperties": False,
                    },
                    "respuesta": {"type": "string", "minLength": 1, "maxLength": 2000}
                    if accion == "final"
                    else {"const": ""},
                },
            }
        )
    return {"oneOf": alternativas}


class ModeloOllama:
    def __init__(self, modelo, digest, peticion=peticion_local):
        self.modelo, self.digest, self.peticion = modelo, digest, peticion
        self.llamadas, self.tokens, self.respuestas = 0, None, []
        instalado = next(m for m in peticion("/api/tags")["models"] if m["name"] == modelo)
        if instalado["digest"] != digest:
            raise ValueError("Digest Ollama distinto del modelo congelado")
        self.version_real = modelo + "@sha256:" + digest

    def decidir(self, texto):
        self.llamadas += 1
        respuesta = self.peticion(
            "/api/chat",
            {
                "model": self.modelo,
                "stream": False,
                "format": esquema_decision(json.loads(texto)),
                "messages": [{"role": "user", "content": texto}],
                "options": OPCIONES,
            },
        )
        self.respuestas.append(respuesta)
        if respuesta.get("model") != self.modelo or respuesta.get("done") is not True:
            raise ValueError("Inferencia Ollama incompleta o modelo diferente")
        cantidades = [respuesta.get("prompt_eval_count"), respuesta.get("eval_count")]
        if all(type(n) is int for n in cantidades):
            self.tokens = (self.tokens or 0) + sum(cantidades)
        return respuesta["message"]["content"]
