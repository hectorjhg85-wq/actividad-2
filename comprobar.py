"""Comprobaciones de geometría, métricas y BB por enumeración completa."""

from itertools import permutations
import json
import math
from pathlib import Path
import tempfile
from generar import generar
from modelo import Problema, archivar, intersecan, dentro, visible
from metricas import hipervolumen
from exact_bb.solver import resolver


def prueba_bateria():
    """Contrasta el evaluador con costes de un triángulo calculados a mano."""
    datos = {"hub": [0, 0], "destinos": [[100, 0], [0, 100]], "bateria": 180,
             "recarga_en": "todos_los_destinos", "no_fly": [], "sensibles": []}
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "mini.json"
        ruta.write_text(json.dumps(datos), encoding="utf-8")
        problema = Problema(ruta)
        matriz = problema.modos[0]["matriz"]
        assert abs(matriz[0][1][2] - 125) < 1e-9
        assert abs(matriz[1][0][2] - 100) < 1e-9
        sol = problema.evaluar([1, 2], 0)
        assert sol["recargas"] == [1, 2]
        assert abs(sol["objetivos"][0] - (200 + math.hypot(100, 100))) < 1e-9
        assert abs(sol["objetivos"][1] - 0.05 * sol["objetivos"][0]) < 1e-9
        problema.capacidad = 120
        assert problema.evaluar([1, 2], 0) is None


def main():
    prueba_bateria()
    assert intersecan((0, 0), (2, 2), (0, 2), (2, 0))
    assert intersecan((0, 0), (2, 0), (1, 0), (3, 0))
    assert intersecan((0, 0), (1, 1), (1, 1), (2, 0))
    assert not intersecan((0, 0), (1, 0), (2, 0), (3, 0))
    cuadrado = [[1, 1], [3, 1], [3, 3], [1, 3]]
    assert dentro((2, 2), cuadrado) and dentro((1, 2), cuadrado)
    assert not visible((0, 0), (4, 4), [cuadrado])
    assert not visible((0, 1), (4, 1), [cuadrado])
    assert visible((0, 0), (4, 0), [cuadrado])
    assert abs(hipervolumen([(0, 0, 0)]) - 1.331) < 1e-9
    assert abs(hipervolumen([(0, 0.5, 0), (0.5, 0, 0)]) - 1.056) < 1e-9
    with tempfile.TemporaryDirectory() as tmp:
        generar(tmp)
        datos = json.loads((Path(tmp) / "urbana_10.json").read_text(encoding="utf-8"))
        datos["destinos"] = datos["destinos"][:5]
        ruta = Path(tmp) / "prueba.json"
        ruta.write_text(json.dumps(datos), encoding="utf-8")
        problema = Problema(ruta)
        esperado = []
        for orden in permutations(range(1, 6)):
            for modo in range(4):
                sol = problema.evaluar(orden, modo)
                if sol is not None:
                    problema.validar(sol)
                    archivar(esperado, sol)
        obtenido, info = resolver(problema, presupuesto=100000)
        assert info["certificado"]
        objetivos = lambda archivo: sorted(tuple(round(v, 7) for v in s["objetivos"]) for s in archivo)
        assert objetivos(esperado) == objetivos(obtenido)
    print("Geometría, batería, hipervolumen y frente de BB comprobados.")


if __name__ == "__main__":
    main()
