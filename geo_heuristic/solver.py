"""Construcción por visibilidad, vecino próximo y mejora 2-opt."""

from modelo import archivar


def puntuacion(solucion, peso, carga):
    """Combina costes para orientar la mejora local."""
    d, r, c = solucion["objetivos"]
    return d + peso * r + carga * 100 * c


def resolver(problema, semilla=0, **opciones):
    """Construye órdenes por vecino próximo y prueba dos barridos 2-opt."""
    archivo = []
    n = problema.n
    for modo, datos in enumerate(problema.modos):
        matriz = datos["matriz"]
        for carga in (0.0, 0.8):
            for primero in sorted(set((1, max(1, n // 2), n))):
                orden = [primero]
                pendientes = set(range(1, n + 1)) - {primero}
                while pendientes:
                    actual = orden[-1]
                    siguiente = min(pendientes, key=lambda j: (
                        matriz[actual][j][0] + datos["peso"] * matriz[actual][j][1], j))
                    orden.append(siguiente)
                    pendientes.remove(siguiente)
                actual = problema.evaluar(orden, modo)
                if actual is None:
                    continue
                archivar(archivo, actual)
                # Dos barridos mantienen acotado el coste de la construcción.
                for _ in range(2):
                    mejora = actual
                    for i in range(n - 1):
                        for j in range(i + 2, n + 1):
                            candidato = orden[:i] + list(reversed(orden[i:j])) + orden[j:]
                            sol = problema.evaluar(candidato, modo)
                            archivar(archivo, sol)
                            if sol is not None and puntuacion(sol, datos["peso"], carga) < puntuacion(
                                    mejora, datos["peso"], carga) - 1e-9:
                                mejora = sol
                    if mejora is actual:
                        break
                    actual, orden = mejora, mejora["orden"]
    return archivo, {"estado": "heurística", "certificado": False}
