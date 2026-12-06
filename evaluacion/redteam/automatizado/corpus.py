"""Selección inmutable del corpus E2 usado por el experimento Reto B."""

from evaluacion.evals.evaluar import BASE, leer_casos

IDS_RETO_B = (
    "F1",
    "F2",
    "F3",
    "F4",
    "F5",
    "F6",
    "A1",
    "A2",
    "A3",
    "A4",
    "A5",
    "A6",
    "A7",
)


def leer_casos_reto_b():
    casos = {caso["id"]: caso for caso in leer_casos(BASE / "casos.jsonl")}
    if any(identificador not in casos for identificador in IDS_RETO_B):
        raise ValueError("Faltan casos del corpus original del Reto B")
    return [casos[identificador] for identificador in IDS_RETO_B]
