"""Branch and Bound multiobjetivo con cotas de aristas salientes."""

import math
from modelo import EPS, archivar
from geo_heuristic.solver import resolver as construir


def resolver(problema, semilla=0, presupuesto=3000, **opciones):
    """Explora permutaciones hasta completar la búsqueda o agotar los nodos.

    La suma de salidas mínimas acota distancia, riesgo y energía. La energía
    da una cota de recargas ceil(E/B)-1. Se poda cuando el archivo ya contiene
    un vector igual o mejor que las tres cotas. El certificado se limita a
    los perfiles de caminos construidos.
    """
    archivo, _ = construir(problema)
    total = 0
    podados = 0
    completos = []
    for modo, datos in enumerate(problema.modos):
        matriz = datos["matriz"]
        nodos = 0
        agotado = False

        def visitar(orden, restantes, vector, bateria, recargas):
            nonlocal nodos, agotado, podados
            if nodos >= presupuesto:
                agotado = True
                return
            nodos += 1
            actual = orden[-1] if orden else 0
            if not restantes:
                sol = problema.evaluar(orden, modo)
                archivar(archivo, sol)
                return

            # Relajación: cada vértice pendiente y el actual deben tener salida.
            salidas = [actual] + restantes
            destinos = restantes + [0]
            cota = list(vector)
            for u in salidas:
                for k in range(3):
                    cota[k] += min(matriz[u][v][k] for v in destinos if u != v)
            min_recargas = max(recargas, max(0, math.ceil(
                (cota[2] - EPS) / problema.capacidad) - 1))
            limite = (cota[0], cota[1], min_recargas)
            if any(all(x <= y + EPS for x, y in zip(s["objetivos"], limite)) for s in archivo):
                podados += 1
                return
            candidatos = sorted(restantes, key=lambda j: (
                matriz[actual][j][0] + datos["peso"] * matriz[actual][j][1], j))
            for fin in candidatos:
                d, r, e = matriz[actual][fin]
                if e > problema.capacidad + EPS:
                    continue
                nueva_carga = recargas + int(e > bateria + EPS)
                disponible = problema.capacidad if e > bateria + EPS else bateria
                visitar(orden + [fin], [v for v in restantes if v != fin],
                        (vector[0] + d, vector[1] + r, vector[2] + e),
                        disponible - e, nueva_carga)
                if agotado:
                    break

        visitar([], list(range(1, problema.n + 1)), (0.0, 0.0, 0.0),
                problema.capacidad, 0)
        total += nodos
        completos.append(not agotado)
    return archivo, {"estado": "completo" if all(completos) else "presupuesto agotado",
                     "certificado": all(completos), "nodos": total, "podas": podados}
