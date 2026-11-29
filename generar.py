"""Genera cuatro mapas reproducibles con tres obstáculos cada uno."""

import json
from pathlib import Path
from random import Random
from modelo import dentro


def generar(carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    poligonos = [
        [[25, 20], [38, 20], [38, 52], [25, 52]],
        [[54, 43], [68, 43], [68, 78], [54, 78]],
        [[74, 15], [88, 15], [88, 32], [74, 32]]]
    azar = Random(2026)
    puntos = []
    while len(puntos) < 25:
        p = [round(azar.uniform(5, 95), 3), round(azar.uniform(5, 95), 3)]
        if not any(dentro(p, pol) for pol in poligonos):
            puntos.append(p)
    for n in (10, 15, 20, 25):
        datos = {"nombre": f"urbana_{n}", "hub": [8, 8], "destinos": puntos[:n],
                 "bateria": 180, "recarga_en": "todos_los_destinos",
                 "no_fly": poligonos,
                 "sensibles": [
                     {"rectangulo": [10, 53, 53, 75], "peso": 1.5},
                     {"rectangulo": [40, 5, 70, 40], "peso": 2.0},
                     {"rectangulo": [72, 40, 97, 85], "peso": 1.0}]}
        (carpeta / f"urbana_{n}.json").write_text(
            json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
