"""Hipervolumen exacto de cajas en tres objetivos y diversidad normalizada."""

import math
from itertools import combinations


def hipervolumen(puntos, referencia=(1.1, 1.1, 1.1)):
    puntos = [p for p in puntos if all(a <= b for a, b in zip(p, referencia))]
    cortes = sorted(set(p[2] for p in puntos) | {referencia[2]})
    volumen = 0.0
    for inferior, superior in zip(cortes, cortes[1:]):
        activos = sorted((p[0], p[1]) for p in puntos if p[2] <= inferior)
        mejor_y = referencia[1]
        area = 0.0
        for i, (x, y) in enumerate(activos):
            mejor_y = min(mejor_y, y)
            siguiente = activos[i + 1][0] if i + 1 < len(activos) else referencia[0]
            area += max(0, siguiente - x) * max(0, referencia[1] - mejor_y)
        volumen += area * (superior - inferior)
    return volumen


def diversidad(puntos):
    distancias = [math.dist(a, b) for a, b in combinations(puntos, 2)]
    return sum(distancias) / len(distancias) if distancias else 0.0


def normalizar(puntos, minimo, maximo):
    return [tuple((x - a) / max(1e-12, b - a) for x, a, b in zip(
        p, minimo, maximo)) for p in puntos]
