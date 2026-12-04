"""Analyze the recorded JSON-RPC traffic and render a Mermaid sequence diagram.

Usage: python -m agentes.mcp.cliente.traza_mcp [traffic.jsonl] [server.py]
"""

import argparse
import ast
from collections import defaultdict
from datetime import datetime
import json
from math import ceil
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
TRAZA = RAIZ / "trazas/e4/mcp_trafico.jsonl"
SERVIDOR = RAIZ / "servidor_mcp/votoepis_mcp.py"


def cargar(archivo):
    with Path(archivo).open(encoding="utf-8") as entrada:
        eventos = [json.loads(linea) for linea in entrada if linea.strip()]
    if not eventos or any(not isinstance(e.get("mensaje"), dict) for e in eventos):
        raise ValueError("La traza debe contener mensajes JSON-RPC en cada línea.")
    return eventos


def _bytes_reconstruidos(mensaje):
    # The spy stored parsed JSON, not the original wire bytes. This is a
    # reproducible compact-JSON reconstruction, not an exact wire capture.
    return len(json.dumps(mensaje, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _solicitudes(eventos):
    return {e["mensaje"]["id"]: (e["mensaje"]["method"],
                                  datetime.fromisoformat(e["ts"]))
            for e in eventos if e["direccion"] == "cliente->servidor"
            and "method" in e["mensaje"] and "id" in e["mensaje"]}


def analizar(archivo=TRAZA):
    eventos = cargar(archivo)
    pendientes = _solicitudes(eventos)
    solicitudes = len(pendientes)
    latencias = defaultdict(list)
    errores = 0
    respuestas = 0
    for evento in eventos:
        mensaje = evento["mensaje"]
        if evento["direccion"] != "servidor->cliente" or "id" not in mensaje:
            continue
        respuestas += 1
        if mensaje["id"] not in pendientes:
            raise ValueError(f"Respuesta sin solicitud: {mensaje['id']}")
        metodo, inicio = pendientes.pop(mensaje["id"])
        duracion = (datetime.fromisoformat(evento["ts"]) - inicio).total_seconds() * 1000
        latencias[metodo].append(round(duracion, 3))
        errores += bool("error" in mensaje or mensaje.get("result", {}).get("isError"))
    if pendientes:
        raise ValueError(f"Solicitudes sin respuesta: {sorted(pendientes)}")
    return {
        "mensajes": len(eventos), "solicitudes": solicitudes, "respuestas": respuestas,
        "bytes_reconstruidos": sum(_bytes_reconstruidos(e["mensaje"]) for e in eventos),
        "errores": errores,
        "metodos": {metodo: {"llamadas": len(valores), "latencias_ms": valores,
                              "promedio_ms": round(sum(valores) / len(valores), 3)}
                    for metodo, valores in sorted(latencias.items())},
    }


def _descripciones_servidor(archivo):
    arbol = ast.parse(Path(archivo).read_text(encoding="utf-8"))
    nombres = {"estado_eleccion", "resultados_parciales", "registrar_observacion"}
    return {nodo.name: ast.get_docstring(nodo) for nodo in ast.walk(arbol)
            if isinstance(nodo, ast.FunctionDef) and nodo.name in nombres}


def _herramientas_e4(eventos):
    for evento in eventos:
        if evento["direccion"] != "servidor->cliente":
            continue
        resultado = evento["mensaje"].get("result", {})
        if "tools" in resultado:
            return resultado["tools"]
    raise ValueError("No hay respuesta tools/list en la traza.")


def catalogos(archivo=TRAZA, servidor=SERVIDOR):
    herramientas = _herramientas_e4(cargar(archivo))
    descripciones = _descripciones_servidor(servidor)
    nombres = [h["name"] for h in herramientas]
    if set(nombres) != set(descripciones):
        raise ValueError("El catálogo actual difiere del registrado en E4.")
    optimizado = [{**h, "description": descripciones[h["name"]]} for h in herramientas]
    serializar = lambda valor: json.dumps(valor, ensure_ascii=False, separators=(",", ":"))
    antes = ceil(len(serializar(herramientas)) / 4)
    despues = ceil(len(serializar(optimizado)) / 4)
    def sin_descripcion(h):
        return {k: v for k, v in h.items() if k != "description"}
    return {
        "nombres": nombres,
        "descripciones_antes": {h["name"]: h["description"] for h in herramientas},
        "descripciones_despues": descripciones,
        "contrato_identico": [sin_descripcion(h) for h in herramientas] ==
                            [sin_descripcion(h) for h in optimizado],
        "metodo_tokens": "estimación: caracteres Unicode de JSON compacto / 4, redondeo superior",
        "tokens_estimados_antes": antes,
        "tokens_estimados_despues": despues,
        "reduccion_tokens_estimada": antes - despues,
        "reduccion_porcentaje": round((antes - despues) * 100 / antes, 2),
    }


def diagrama(archivo=TRAZA):
    eventos = cargar(archivo)
    lineas = ["sequenceDiagram", "    autonumber", "    participant A as Agente/cliente",
              "    participant S as Servidor MCP"]
    metodos = {}
    for evento in eventos:
        mensaje = evento["mensaje"]
        if evento["direccion"] == "cliente->servidor" and "method" in mensaje:
            nombre = mensaje.get("params", {}).get("name", "")
            metodo = mensaje["method"]
            metodos[mensaje.get("id")] = metodo
            lineas.append(f"    A->>S: {metodo}" + (f" ({nombre})" if nombre else ""))
        elif evento["direccion"] == "servidor->cliente" and "id" in mensaje:
            error = "error" in mensaje or mensaje.get("result", {}).get("isError")
            estado = "error" if error else "resultado"
            lineas.append(f"    S-->>A: {estado} de {metodos.get(mensaje['id'], 'solicitud')}")
    return "\n".join(lineas) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traza", nargs="?", type=Path, default=TRAZA)
    parser.add_argument("servidor", nargs="?", type=Path, default=SERVIDOR)
    parser.add_argument("--diagrama", type=Path)
    parser.add_argument("--metricas", type=Path)
    args = parser.parse_args()
    datos = {"trafico": analizar(args.traza), "catalogo": catalogos(args.traza, args.servidor)}
    if args.diagrama:
        args.diagrama.write_text(diagrama(args.traza), encoding="utf-8")
    if args.metricas:
        args.metricas.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(datos, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
