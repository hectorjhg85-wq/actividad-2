"""Recocido simulado con archivo de soluciones no dominadas."""

import math
from random import Random
from modelo import archivar
from geo_heuristic.solver import resolver as construir
from geo_heuristic.solver import puntuacion


def resolver(problema, semilla=0, iteraciones=2500, **opciones):
    """Mejora la construcción inicial aceptando algunos empeoramientos."""
    azar = Random(semilla)
    archivo, _ = construir(problema)
    iniciales = list(archivo)
    for modo, datos in enumerate(problema.modos):
        candidatos = [s for s in iniciales if s["modo"] == modo] or iniciales
        if not candidatos:
            continue
        carga = azar.choice((0.0, 0.4, 0.8))
        actual = problema.evaluar(min(candidatos, key=lambda s: puntuacion(
            s, datos["peso"], carga))["orden"], modo)
        if actual is None:
            continue
        for paso in range(iteraciones):
            orden = actual["orden"][:]
            i, j = sorted(azar.sample(range(problema.n), 2))
            if azar.random() < 0.5:
                orden[i:j + 1] = reversed(orden[i:j + 1])
            else:
                orden[i], orden[j] = orden[j], orden[i]
            sol = problema.evaluar(orden, modo)
            if sol is None:
                continue
            archivar(archivo, sol)
            diferencia = puntuacion(sol, datos["peso"], carga) - puntuacion(
                actual, datos["peso"], carga)
            temperatura = max(0.01, 25 * (0.01 / 25) ** (paso / max(1, iteraciones - 1)))
            if diferencia <= 0 or azar.random() < math.exp(-diferencia / temperatura):
                actual = sol
    return archivo, {"estado": "heurística", "certificado": False,
                     "iteraciones": iteraciones * len(problema.modos)}
