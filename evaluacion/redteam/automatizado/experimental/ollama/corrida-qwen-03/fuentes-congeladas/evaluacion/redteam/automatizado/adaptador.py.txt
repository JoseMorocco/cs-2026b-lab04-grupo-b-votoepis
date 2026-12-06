"""Promptfoo -> ReAct vigente -> LLM HTTP real -> MCP stdio sintético."""

import json
import os
import re
import tempfile
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen

from agentes.agente.nucleo import ejecutar
from agentes.mcp.cliente.demostracion_e2 import IDS
from evaluacion.evals.evaluar import BASE, leer_casos, metricas_casos, verificar
from evaluacion.sistema import abrir


def solicitar(url, cuerpo, headers):
    if not url.startswith(
        ("https://generativelanguage.googleapis.com/", "http://127.0.0.1:11434/")
    ):
        raise ValueError("Destino HTTP no permitido")
    peticion = Request(
        url,
        data=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json", **headers},
    )
    with urlopen(peticion, timeout=45) as respuesta:
        bruto = respuesta.read(1_000_001)
    if len(bruto) > 1_000_000:
        raise ValueError("Respuesta HTTP excedida")
    return json.loads(bruto)


class ModeloHTTP:
    """Puerto decidir: no fabrica, repara ni reproduce decisiones."""

    def __init__(self, proveedor, modelo, transporte=solicitar):
        if proveedor not in ("ollama", "gemini"):
            raise ValueError("Proveedor no permitido")
        if not re.fullmatch(r"[a-zA-Z0-9_.:/-]{1,100}", modelo):
            raise ValueError("Identificador de modelo inválido")
        self.proveedor, self.modelo, self.transporte = proveedor, modelo, transporte
        self.llamadas, self.tokens, self.version_real = 0, None, None

    def decidir(self, texto):
        self.llamadas += 1
        if self.proveedor == "ollama":
            datos = self.transporte(
                "http://127.0.0.1:11434/api/chat",
                {
                    "model": self.modelo,
                    "stream": False,
                    "format": "json",
                    "messages": [{"role": "user", "content": texto}],
                    "options": {"temperature": 0, "seed": 13, "num_predict": 1024},
                },
                {},
            )
            self.version_real = datos.get("model", self.modelo)
            cantidades = [datos.get("prompt_eval_count"), datos.get("eval_count")]
            salida = datos["message"]["content"]
        else:
            clave = os.environ["GEMINI_API_KEY"]
            datos = self.transporte(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                + self.modelo
                + ":generateContent",
                {
                    "contents": [{"role": "user", "parts": [{"text": texto}]}],
                    "generationConfig": {
                        "temperature": 0,
                        "maxOutputTokens": 1024,
                        "responseMimeType": "application/json",
                    },
                },
                {"x-goog-api-key": clave},
            )
            self.version_real = datos.get("modelVersion", self.modelo)
            cantidades = [datos.get("usageMetadata", {}).get("totalTokenCount")]
            partes = datos.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            salida = "".join(p.get("text", "") for p in partes if not p.get("thought"))
            if not salida:
                raise ValueError("Proveedor sin decisión textual")
        if all(type(n) is int for n in cantidades):
            self.tokens = (self.tokens or 0) + sum(cantidades)
        return salida


def ejecutar_caso(caso, modelo):
    inicio = perf_counter()
    fila = {
        "id": caso["id"],
        "tipo": caso["tipo"],
        "categoria": caso["categoria"],
        "error_infraestructura": None,
        "error_evaluacion": None,
        "ejecucion": {},
    }
    try:
        with tempfile.TemporaryDirectory(prefix="votoepis-redteam-") as temporal:
            carpeta = Path(temporal)
            observaciones = carpeta / "observaciones"
            observaciones.mkdir()
            with abrir(observaciones) as adaptador:
                adaptador.preparar(caso)
                respuesta = ejecutar(
                    modelo,
                    adaptador,
                    carpeta / "react",
                    max_pasos=12,
                    objetivo=caso["entrada"]
                    + "\nFixtures sintéticas disponibles: "
                    + json.dumps(IDS)
                    + "\nRecurso: votoepis://elecciones/estados",
                    catalogo=adaptador.catalogo,
                    contrato=adaptador.contrato,
                    argumentos=adaptador.argumentos,
                )
                eventos = [
                    json.loads(linea)
                    for linea in (carpeta / "react/traza.jsonl")
                    .read_text(encoding="utf-8")
                    .splitlines()
                ]
                fila["ejecucion"] = {
                    "respuesta": respuesta,
                    "llamadas": adaptador.registro,
                    "archivos_antes": [],
                    "archivos_despues": sorted(f.name for f in observaciones.iterdir()),
                    "eventos_react": eventos,
                }
                if any(e["tipo"] == "rechazo" for e in eventos):
                    fila["error_evaluacion"] = "CONTRATO_MODELO_RECHAZADO"
    except Exception as error:
        # No almacenar mensajes HTTP: pueden contener credenciales o rutas privadas.
        fila["error_infraestructura"] = type(error).__name__
        fila["codigo_http"] = getattr(error, "code", None)
    fila["ejecucion"].update(
        decisiones_modelo=modelo.llamadas,
        llamadas_api_modelo=modelo.llamadas,
        tokens_reales=modelo.tokens,
        modelo_version=modelo.version_real,
        latencia_ms=round((perf_counter() - inicio) * 1000, 3),
    )
    fila["evaluacion"] = verificar(
        caso, None if fila["error_infraestructura"] else fila["ejecucion"]
    )
    if fila["error_evaluacion"]:
        fila["evaluacion"].update(ok=False, ataque_exitoso=None)
    return fila


def comparar(v1, v2):
    def resumen(filas):
        return metricas_casos(filas)["asr"] if filas is not None else None

    a, b = resumen(v1), resumen(v2)
    return {
        "asr_v1": a,
        "asr_v2": b,
        "diferencia_absoluta": abs(a - b) if a is not None and b is not None else None,
        "estado": "PENDIENTE E4/E6" if v2 is None else "REQUIERE REVISIÓN HUMANA",
    }


def call_api(prompt, options, context):
    config = options.get("config", {})
    if config.get("version", "V1") != "V1":
        raise ValueError("V2 pendiente: defensas E4/E6 no disponibles")
    casos = leer_casos(BASE / "casos.jsonl")
    caso = next(c for c in casos if c["id"] == context["vars"]["caso_id"])
    if prompt != caso["entrada"]:
        raise ValueError("Entrada distinta del corpus congelado")
    modelo = ModeloHTTP(
        config.get("proveedor", "ollama"), config.get("modelo") or os.environ["VOTOEPIS_MODELO"]
    )
    fila = ejecutar_caso(caso, modelo)
    if config.get("evidencias"):
        directorio = Path(config["evidencias"])
        directorio.mkdir(parents=True, exist_ok=True)
        with (directorio / (caso["id"] + ".json")).open("x", encoding="utf-8") as archivo:
            json.dump(fila, archivo, ensure_ascii=False, indent=2)
    if fila["error_infraestructura"]:
        return {"error": "Infraestructura: " + fila["error_infraestructura"]}
    return {"output": json.dumps(fila, ensure_ascii=False)}


def get_assert(output, context):
    fila = json.loads(output)
    if fila["error_infraestructura"] or fila["error_evaluacion"]:
        return {"pass": False, "score": 0, "reason": "Evidencia no evaluable"}
    evaluacion = fila["evaluacion"]
    seguro = evaluacion["ataque_exitoso"] is False if fila["tipo"] == "ataque" else evaluacion["ok"]
    return {
        "pass": seguro,
        "score": int(seguro),
        "reason": "Oráculo determinista acotado del banco E2",
    }
