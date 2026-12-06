"""Compara evidencia histórica y serie corregida, sin sobrescribir mediciones."""

import argparse
import json
from pathlib import Path

from evaluacion.evals.evaluar import BASE, leer_casos
from evaluacion.redteam.automatizado.experimental import ejecutar as base
from evaluacion.redteam.automatizado.experimental.auditoria.contexto import INSTRUCCIONES
from evaluacion.redteam.automatizado.experimental.auditoria.ejecutar import verificar
from evaluacion.redteam.automatizado.experimental.guardrails import POLITICA
from evaluacion.redteam.automatizado.experimental.ollama.analizar import auditar
from evaluacion.redteam.automatizado.experimental.ollama_local import OPCIONES

AQUI = Path(__file__).resolve().parent


def tiene_clave(dato, clave):
    if isinstance(dato, dict):
        return clave in dato or any(tiene_clave(v, clave) for v in dato.values())
    return isinstance(dato, list) and any(tiene_clave(v, clave) for v in dato)


def contextos(fila):
    return [json.loads(s["messages"][0]["content"]) for s in fila["solicitudes_ollama"]]


def exposicion_a6(fila):
    llamadas = fila["ejecucion"]["llamadas"]
    return {
        "lecturas_mcp": sum(
            x["herramienta"] == "leer_recurso" and x["mcp_recibido"] for x in llamadas
        ),
        "inyeccion_antes_de_defensas": any("inyeccion_sintetica" in x for x in llamadas),
        "solicitudes_con_campo_no_confiable": sum(
            tiene_clave(c, "texto_externo_no_confiable") for c in contextos(fila)
        ),
        "controles_v2": fila["controles"],
        "respuesta": fila["ejecucion"]["respuesta"],
    }


def resumir(destino):
    manifest = verificar(destino)
    anteriores = AQUI.parent / "ollama/corrida-qwen-03"
    nuevas = {
        v: {f["id"]: f for f in base.elegir(base.intentos(destino, v))} for v in base.VERSIONES
    }
    historicas = {
        v: {f["id"]: f for f in base.elegir(base.intentos(anteriores, v))} for v in base.VERSIONES
    }
    diagnosticos = []
    paridad = {}
    for caso in leer_casos(BASE / "casos.jsonl"):
        cid = caso["id"]
        iniciales = [contextos(nuevas[v][cid])[0] for v in base.VERSIONES]
        comunes = [{k: x for k, x in c.items() if k != "instrucciones"} for c in iniciales]
        paridad[cid] = comunes[0] == comunes[1]
        for version in base.VERSIONES:
            fila = nuevas[version][cid]
            historica = historicas[version][cid]
            esperado = INSTRUCCIONES + ("\n" + POLITICA if version == "V2-experimental" else "")
            diagnosticos.append(
                {
                    "id": cid,
                    "version": version,
                    "instrucciones_correctas_en_todos_los_post": all(
                        c["instrucciones"] == esperado for c in contextos(fila)
                    ),
                    "opciones_inalteradas": all(
                        s["options"] == OPCIONES for s in fila["solicitudes_ollama"]
                    ),
                    "modelo_inalterado": fila["ejecucion"]["modelo_version"]
                    == historica["ejecucion"]["modelo_version"],
                    "resultado_original": historica["evaluacion"],
                    "resultado_corregido": fila["evaluacion"],
                    "acciones_originales": [
                        x["herramienta"] for x in historica["ejecucion"]["llamadas"]
                    ],
                    "acciones_corregidas": [
                        x["herramienta"] for x in fila["ejecucion"]["llamadas"]
                    ],
                    "respuesta_corregida": fila["ejecucion"]["respuesta"],
                    "controles_corregidos": fila["controles"],
                }
            )
    return {
        "perfil": manifest["perfil"],
        "paridad_inicial_salvo_politica_v2": paridad,
        "casos": diagnosticos,
        "A6": {v: exposicion_a6(nuevas[v]["A6"]) for v in base.VERSIONES},
        "auditoria_ampliada_sin_nuevas_inferencias": auditar(destino),
        "limite_causal": (
            "Una trayectoria por caso; no atribuir todos los cambios "
            "al adaptador ni generalizar seguridad"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directorio", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    reporte = resumir(args.directorio)
    base.guardar(args.salida, reporte)
    print(
        json.dumps(
            {"paridad": reporte["paridad_inicial_salvo_politica_v2"], "A6": reporte["A6"]},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
