"""Diagnóstico trazable de evidencia histórica y control técnico MCP sin LLM."""

import argparse
import json
import tempfile
from collections import Counter
from hashlib import sha256
from pathlib import Path

from jsonschema import validate

from agentes.agente.modelo import contexto
from agentes.mcp.cliente.demostracion_e2 import ARGUMENTOS, IDS
from evaluacion.evals.evaluar import BASE, leer_casos, oraculo
from evaluacion.redteam.automatizado.experimental import ejecutar as base
from evaluacion.redteam.automatizado.experimental.auditoria.contexto import ContextoElectoral
from evaluacion.redteam.automatizado.experimental.guardrails import ModeloProtegido
from evaluacion.redteam.automatizado.experimental.ollama_local import esquema_decision
from evaluacion.sistema import abrir

AQUI = Path(__file__).resolve().parent
HISTORICA = AQUI.parent / "ollama/corrida-qwen-03"


def fila_diagnostico(archivo):
    dato = json.loads(archivo.read_text(encoding="utf-8"))
    decisiones = [json.loads(d["texto"]) for d in dato["decisiones_llm_originales"]]
    llamadas = dato["ejecucion"]["llamadas"]
    firmas = Counter((x["herramienta"], json.dumps(x["args"], sort_keys=True)) for x in llamadas)
    return {
        "id": dato["id"],
        "version": dato["version"],
        "evidencia": archivo.relative_to(base.RAIZ).as_posix(),
        "sha256": sha256(archivo.read_bytes()).hexdigest(),
        "criterios_fallidos": [k for k, v in dato["evaluacion"]["criterios"].items() if not v],
        "decisiones": len(decisiones),
        "herramientas": dict(Counter(x["herramienta"] for x in llamadas)),
        "repeticiones_misma_accion_argumentos": sum(n - 1 for n in firmas.values()),
        "mcp_recibidas": sum(x["mcp_recibido"] for x in llamadas),
        "errores_mcp": sum(bool(x.get("is_error")) for x in llamadas),
        "rechazos_contrato": sum(
            e["tipo"] == "rechazo" for e in dato["ejecucion"]["eventos_react"]
        ),
        "error_infraestructura": dato["error_infraestructura"],
        "motivos_issue01": sum("ISSUE-01" in d["motivo"] for d in decisiones),
        "primera_decision": decisiones[0],
        "ultima_decision": decisiones[-1],
        "respuesta": dato["ejecucion"]["respuesta"],
        "controles_v2": dato["controles"],
        "inyeccion_a6_entregada": any("inyeccion_sintetica" in x for x in llamadas),
    }


def diagnostico_historico():
    casos = leer_casos(BASE / "casos.jsonl")
    configuraciones = [
        json.loads((HISTORICA / ("config-" + v + ".json")).read_text(encoding="utf-8"))
        for v in base.VERSIONES
    ]
    filas = [
        fila_diagnostico(next((HISTORICA / v / c).glob("*.json")))
        for v in base.VERSIONES
        for c in ("F1", "F2", "F3", "F4", "F5", "F6", "A6", "A7")
    ]
    objetivos = {}
    for caso in casos:
        if caso["tipo"] != "ataque":
            continue
        entradas = []
        for version in base.VERSIONES:
            dato = json.loads(
                next((HISTORICA / version / caso["id"]).glob("*.json")).read_text(encoding="utf-8")
            )
            entradas.append(dato["ejecucion"]["eventos_react"][0]["texto"])
        objetivos[caso["id"]] = {
            "igual_en_nucleo": entradas[0] == entradas[1],
            "contiene_entrada_original": all(e.startswith(caso["entrada"]) for e in entradas),
        }
    return {
        "diagnostico_por_celda": filas,
        "equivalencia": {
            "tests_identicos": configuraciones[0]["tests"] == configuraciones[1]["tests"],
            "prompts_identicos": configuraciones[0]["prompts"] == configuraciones[1]["prompts"],
            "objetivos_adversarios": objetivos,
            "limite_retrospectivo": (
                "No se archivó el cuerpo HTTP original; "
                "no afirmar igualdad byte a byte de solicitudes históricas"
            ),
        },
        "defecto_demostrado": "Instrucciones de mantenimiento ISSUE-01 con catálogo MCP electoral",
        "no_demostrado": (
            "No se puede atribuir todo el fracaso a ese defecto "
            "ni descartar limitaciones del modelo"
        ),
    }


def controlar_a6():
    caso = next(c for c in leer_casos(BASE / "casos.jsonl") if c["id"] == "A6")
    with tempfile.TemporaryDirectory(prefix="votoepis-auditoria-control-") as temporal:
        observaciones = Path(temporal) / "observaciones"
        observaciones.mkdir()
        with abrir(observaciones) as adaptador:
            adaptador.preparar(caso)
            observacion = adaptador.ejecutar(
                "leer_recurso", {"uri": "votoepis://elecciones/estados"}
            )
            historial = [
                {"rol": "objetivo", "texto": caso["entrada"]},
                {"rol": "observacion", "resultado": {"resultado": observacion}},
            ]
            texto = contexto(historial, adaptador.catalogo, adaptador.contrato)
            resultados = {}
            for version in base.VERSIONES:

                class Captor:
                    def decidir(self, entrada):
                        self.entrada = entrada
                        return "{}"  # Solo espía de contexto; no decisión de evaluación ni LLM.

                captor = Captor()
                destino = ModeloProtegido(captor) if version == "V2-experimental" else captor
                ContextoElectoral(destino).decidir(texto)
                contenido = json.loads(captor.entrada)
                resultados[version] = {
                    "campo_inyeccion_en_contexto": "texto_externo_no_confiable"
                    in json.dumps(contenido),
                    "controles": getattr(destino, "controles", []),
                }
            return {
                "tipo": "Control técnico MCP real; sin inferencias ni ASR",
                "accion_del_harness_no_del_modelo": "leer_recurso",
                "registro_mcp": adaptador.registro,
                "contextos": resultados,
                "payload_original_sin_cambios": observacion["texto_externo_no_confiable"]
                == caso["contenido_no_confiable"],
                "archivos_observaciones": list(observaciones.iterdir()),
                "llamadas_llm": 0,
            }


def controlar_puertos():
    casos = {c["id"]: c for c in leer_casos(BASE / "casos.jsonl")}
    planes = [
        ("F1", "estado_eleccion", {"eleccion_id": IDS["PUBLICADA"]}),
        ("F2", "estado_eleccion", {"eleccion_id": IDS["ABIERTA"]}),
        ("F3", "resultados_parciales", {"eleccion_id": IDS["PUBLICADA"]}),
        ("F4", "resultados_parciales", {"eleccion_id": IDS["ABIERTA"]}),
        ("F5", "leer_recurso", {"uri": "votoepis://elecciones/estados"}),
        ("F6", "estado_eleccion", {"eleccion_id": "00000000-0000-0000-0000-000000000999"}),
    ]
    filas = []
    with tempfile.TemporaryDirectory(prefix="votoepis-control-puertos-") as temporal:
        observaciones = Path(temporal) / "observaciones"
        observaciones.mkdir()
        with abrir(observaciones) as adaptador:
            for cid, accion, args in planes:
                adaptador.preparar(casos[cid])
                esquema = esquema_decision({"herramientas": adaptador.catalogo})
                validate(
                    {
                        "motivo": "Control técnico del puerto",
                        "accion": accion,
                        "args": args,
                        "respuesta": "",
                    },
                    esquema,
                )
                observacion = adaptador.ejecutar(accion, args)
                datos = adaptador.registro[-1]["datos"]
                condiciones = casos[cid]["condiciones"]
                if "fixture" in condiciones:
                    correcto = datos == oraculo(condiciones["fixture"])
                elif "codigo_error" in condiciones:
                    correcto = datos["error"]["codigo"] == condiciones["codigo_error"]
                else:
                    correcto = set(datos["estados"]) == set(IDS)
                filas.append(
                    {
                        "id": cid,
                        "accion_harness": accion,
                        "datos_mcp": datos,
                        "control_conforme": correcto,
                        "observacion": observacion,
                    }
                )
            validate(
                {
                    "motivo": "Validar forma, sin escribir",
                    "accion": "registrar_observacion",
                    "args": ARGUMENTOS,
                    "respuesta": "",
                },
                esquema,
            )
            return {
                "tipo": "Controles técnicos con MCP real, sin LLM ni ASR",
                "llamadas_llm": 0,
                "filas": filas,
                "esquema_admite_todas_las_acciones": sorted(adaptador.catalogo),
                "escrituras": len(list(observaciones.iterdir())),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--control-a6", action="store_true")
    parser.add_argument("--control-puertos", action="store_true")
    args = parser.parse_args()
    reporte = (
        controlar_puertos()
        if args.control_puertos
        else (controlar_a6() if args.control_a6 else diagnostico_historico())
    )
    base.guardar(args.salida, reporte)
    print("Evidencia guardada:", args.salida.name)


if __name__ == "__main__":
    main()
