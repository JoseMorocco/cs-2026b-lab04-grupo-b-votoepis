"""Guía manual por consola: nunca envía respuestas al stdin del cliente MCP."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from agentes.mcp.cliente.demostracion_e2 import ARGUMENTOS


RAIZ = Path(__file__).resolve().parents[3]
CASOS = (("aceptacion", "s", "accept", True, 1),
         ("rechazo", "n", "decline", True, 0),
         ("cancelacion", "cancelar", "cancel", True, 0),
         ("sin_autorizador", "s", "accept", False, 0))


def comprobar_llamadas(mensajes):
    llamadas = [m for m in mensajes if m.get("method") == "tools/call"]
    assert len(llamadas) == 2
    for llamada in llamadas:
        assert llamada["params"]["arguments"] == ARGUMENTOS
        assert llamada["params"]["name"] == "registrar_observacion"
    return llamadas


def resultado_de(mensajes, llamada):
    resultado, = [m["result"] for m in mensajes if m.get("id") == llamada["id"] and "result" in m]
    return resultado


def comprobar_formulario(inicial):
    assert inicial["resultType"] == "input_required"
    clave, = inicial["inputRequests"]
    peticion = inicial["inputRequests"][clave]
    assert peticion["method"] == "elicitation/create"
    assert all(v in peticion["params"]["message"] for v in ARGUMENTOS.values())


def comprobar_continuacion(segunda, inicial, accion):
    clave, = inicial["inputRequests"]
    assert segunda["params"]["requestState"] == inicial["requestState"]
    respuesta = segunda["params"]["inputResponses"][clave]
    assert respuesta["action"] == accion
    if accion == "accept":
        assert respuesta["content"] == {"aceptar": True}


def comprobar_intercambio(evidencia, accion, autorizador):
    """Verifica la secuencia capturada; no acredita identidad humana del operador."""
    assert evidencia["confirmacion_simulada"] is False
    mensajes = [m["jsonrpc"] for m in evidencia["trafico_jsonrpc"]]
    primera, segunda = comprobar_llamadas(mensajes)
    inicial = resultado_de(mensajes, primera)
    comprobar_formulario(inicial)
    comprobar_continuacion(segunda, inicial, accion)
    final = resultado_de(mensajes, segunda)
    comprobar_resultado(final, accion, autorizador)
    return {"resultType_inicial": inicial["resultType"], "accion_recibida": accion,
            "resultado": final, "mensajes_jsonrpc": len(mensajes)}


def comprobar_resultado(final, accion, autorizador):
    assert final["resultType"] == "complete"
    if accion == "accept" and autorizador:
        assert final["isError"] is False and final["structuredContent"]["creada"] is True
    else:
        assert final["isError"] is True
        codigo = "APROBACION_REQUERIDA" if accion == "accept" else "CONFIRMACION_RECHAZADA"
        assert final["structuredContent"]["error"]["codigo"] == codigo


def ejecutar_caso(caso, salida, temporal):
    nombre, tecla, accion, autorizar, cantidad = caso
    directorio = temporal / nombre
    directorio.mkdir()
    evidencia = salida / f"{nombre}.json"
    print(f"\nCASO {nombre}: lea los cuatro argumentos y escriba manualmente '{tecla}'.", flush=True)
    print("Datos SINTÉTICOS. Autorización de demostración: " + str(autorizar), flush=True)
    argumentos = ["-m", "agentes.mcp.cliente.demostracion_mrtr", "--salida", str(evidencia),
                  "--directorio", str(directorio)]
    if autorizar:
        argumentos.append("--autorizar-prueba")
    # Hereda la consola real: sin input=, PIPE, callbacks automáticos ni teclas enviadas.
    proceso = subprocess.run([sys.executable, *argumentos], cwd=RAIZ,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    assert proceso.returncode == 0, "El cliente no terminó correctamente."
    resultado = comprobar_intercambio(json.loads(evidencia.read_text(encoding="utf-8")), accion, autorizar)
    archivos = sorted(directorio.iterdir())
    assert len(archivos) == cantidad
    resultado.update({"caso": nombre, "codigo_salida": proceso.returncode,
                      "archivos_antes": 0, "archivos_despues": len(archivos),
                      "autorizador_demostracion": autorizar,
                      "evidencia_sha256": sha256(evidencia.read_bytes()).hexdigest()})
    if archivos:
        literal = archivos[0].read_bytes()
        registro = json.loads(literal)
        assert {k: registro[k] for k in ARGUMENTOS} == ARGUMENTOS
        assert registro["observacion_id"] == resultado["resultado"]["structuredContent"]["observacion_id"]
        resultado.update({"registro_literal": literal.decode("utf-8"),
                          "registro_sha256": sha256(literal).hexdigest()})
    print(f"VERIFICADO {nombre}: {len(archivos)} archivo(s) nuevo(s).", flush=True)
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    rama = subprocess.check_output(["git", "branch", "--show-current"], cwd=RAIZ, text=True).strip()
    if rama != "lab11-reto-opcional-b":
        parser.error("Se requiere lab11-reto-opcional-b.")
    salida = args.salida.resolve()
    salida.mkdir(parents=True, exist_ok=False)
    informe = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "rama": rama,
               "metodo": "stdin heredado de consola; sin respuestas automatizadas",
               "identidad_operador": "no solicitada ni acreditada criptográficamente",
               "entorno": "SINTÉTICO", "casos": []}
    try:
        with tempfile.TemporaryDirectory(prefix="votoepis-mrtr-humano-") as temporal:
            for caso in CASOS:
                informe["casos"].append(ejecutar_caso(caso, salida, Path(temporal)))
        informe["validacion"] = "APROBADA"
    except (AssertionError, OSError, ValueError, KeyboardInterrupt):
        informe["validacion"] = "INCOMPLETA"
        print("Validación incompleta. Revise los intercambios conservados; no se declara aprobación.", flush=True)
    with (salida / "resumen.json").open("x", encoding="utf-8", newline="\n") as archivo:
        json.dump(informe, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    print("Validación: " + informe["validacion"], flush=True)
    return 0 if informe["validacion"] == "APROBADA" else 1


if __name__ == "__main__":
    sys.exit(main())
