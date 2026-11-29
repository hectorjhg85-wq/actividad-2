"""Geometría, grafo dirigido, batería y archivo de Pareto."""

import heapq
import json
import math
from pathlib import Path

EPS = 1e-9
RIESGO_BASE = 0.05
VIENTO_ESTE = 0.25
MARGEN_VERTICE = 0.02
PESOS_PERFIL = (0.0, 0.5, 2.0, 8.0)


def orientacion(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def en_segmento(a, b, p):
    return abs(orientacion(a, b, p)) <= EPS and all(
        min(a[k], b[k]) - EPS <= p[k] <= max(a[k], b[k]) + EPS for k in (0, 1)
    )


def intersecan(a, b, c, d):
    """Devuelve si los segmentos se cruzan, se tocan o se solapan."""
    giros = (orientacion(a, b, c), orientacion(a, b, d),
             orientacion(c, d, a), orientacion(c, d, b))
    if giros[0] * giros[1] < -EPS and giros[2] * giros[3] < -EPS:
        return True
    return any((abs(g) <= EPS and en_segmento(u, v, p)) for g, u, v, p in (
        (giros[0], a, b, c), (giros[1], a, b, d),
        (giros[2], c, d, a), (giros[3], c, d, b)))


def dentro(p, poligono):
    """Incluye el borde y comprueba el interior por paridad de cruces."""
    cruces = False
    for a, b in zip(poligono, poligono[1:] + poligono[:1]):
        if en_segmento(a, b, p):
            return True
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x:
                cruces = not cruces
    return cruces


def visible(a, b, poligonos):
    """Comprueba que el segmento no toque ni atraviese ningún obstáculo."""
    for pol in poligonos:
        if dentro(a, pol) or dentro(b, pol):
            return False
        if any(intersecan(a, b, c, d) for c, d in zip(pol, pol[1:] + pol[:1])):
            return False
    return True


def longitud_en_rectangulo(a, b, rect):
    """Recorta un segmento contra una zona sensible rectangular."""
    t0, t1 = 0.0, 1.0
    for k in (0, 1):
        delta = b[k] - a[k]
        if abs(delta) < EPS:
            if not rect[k] <= a[k] <= rect[k + 2]:
                return 0.0
        else:
            limites = sorted(((rect[k] - a[k]) / delta, (rect[k + 2] - a[k]) / delta))
            t0, t1 = max(t0, limites[0]), min(t1, limites[1])
            if t0 >= t1:
                return 0.0
    return (t1 - t0) * math.dist(a, b)


def domina(a, b):
    """Compara costes a minimizar, con tolerancia para el redondeo."""
    return all(x <= y + EPS for x, y in zip(a, b)) and any(
        x < y - EPS for x, y in zip(a, b))


def archivar(archivo, solucion):
    """Añade un vector nuevo y elimina las soluciones que domina."""
    if solucion is None:
        return
    f = solucion["objetivos"]
    if any(domina(s["objetivos"], f) or all(
        abs(x - y) <= EPS for x, y in zip(s["objetivos"], f)) for s in archivo):
        return
    archivo[:] = [s for s in archivo if not domina(f, s["objetivos"])]
    archivo.append(solucion)


class Problema:
    def __init__(self, ruta):
        self.datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
        datos = self.datos
        self.puntos = [datos["hub"]] + datos["destinos"]
        self.n = len(self.puntos) - 1
        self.capacidad = float(datos["bateria"])
        self.poligonos = datos["no_fly"]
        if datos.get("recarga_en") != "todos_los_destinos":
            raise ValueError("El modelo requiere recarga disponible en cada destino.")
        if self.capacidad <= 0 or self.n < 2:
            raise ValueError("La batería debe ser positiva y hacen falta al menos dos destinos.")
        if any(dentro(p, pol) for p in self.puntos for pol in self.poligonos):
            raise ValueError("Un punto de servicio está en una zona restringida.")
        # Los vértices auxiliares quedan fuera de los polígonos, con margen.
        self.vertices = list(self.puntos)
        for pol in self.poligonos:
            centro = [sum(p[k] for p in pol) / len(pol) for k in (0, 1)]
            for p in pol:
                self.vertices.append([p[k] + MARGEN_VERTICE * (p[k] - centro[k]) for k in (0, 1)])
        cantidad = len(self.vertices)
        self.grafo = [[] for _ in self.vertices]
        for i in range(cantidad):
            for j in range(i + 1, cantidad):
                a, b = self.vertices[i], self.vertices[j]
                if not visible(a, b, self.poligonos):
                    continue
                distancia = math.dist(a, b)
                if distancia <= EPS:
                    continue
                riesgo = RIESGO_BASE * distancia + sum(
                    zona["peso"] * longitud_en_rectangulo(a, b, zona["rectangulo"])
                    for zona in datos["sensibles"])
                for origen, fin in ((i, j), (j, i)):
                    viento = max(0.0, (self.vertices[fin][0] - self.vertices[origen][0]) / distancia)
                    energia = distancia * (1 + VIENTO_ESTE * viento)
                    self.grafo[origen].append((fin, (distancia, riesgo, energia)))
        self.modos = []
        for peso in PESOS_PERFIL:
            matriz, caminos = self.cierre(peso)
            self.modos.append({"peso": peso, "matriz": matriz, "caminos": caminos})

    def cierre(self, peso):
        """Obtiene costes y trayectorias entre servicios mediante Dijkstra."""
        tam = len(self.puntos)
        matriz = [[None] * tam for _ in range(tam)]
        caminos = [[None] * tam for _ in range(tam)]
        for origen in range(tam):
            costes = [math.inf] * len(self.vertices)
            costes[origen] = 0.0
            previo = {}
            cola = [(0.0, origen)]
            while cola:
                coste, actual = heapq.heappop(cola)
                if coste > costes[actual] + EPS:
                    continue
                for fin, vector in self.grafo[actual]:
                    nuevo = coste + vector[0] + peso * vector[1]
                    if nuevo < costes[fin] - EPS:
                        costes[fin] = nuevo
                        previo[fin] = (actual, vector)
                        heapq.heappush(cola, (nuevo, fin))
            for fin in range(tam):
                if fin == origen:
                    continue
                if fin not in previo:
                    raise ValueError("No existe un camino visible entre todos los puntos.")
                vector = [0.0, 0.0, 0.0]
                camino = [fin]
                actual = fin
                while actual != origen:
                    anterior, valores = previo[actual]
                    vector = [x + y for x, y in zip(vector, valores)]
                    camino.append(anterior)
                    actual = anterior
                matriz[origen][fin] = tuple(vector)
                caminos[origen][fin] = list(reversed(camino))
        return matriz, caminos

    def evaluar(self, orden, modo):
        """Calcula distancia, riesgo y recargas; devuelve None si falta autonomía."""
        if len(orden) != self.n or set(orden) != set(range(1, self.n + 1)):
            raise ValueError("Cada destino debe aparecer una vez.")
        matriz = self.modos[modo]["matriz"]
        secuencia = [0] + list(orden) + [0]
        bateria = self.capacidad
        distancia = riesgo = 0.0
        recargas = []
        for a, b in zip(secuencia, secuencia[1:]):
            d, r, e = matriz[a][b]
            if e > self.capacidad + EPS:
                return None
            if e > bateria + EPS:
                recargas.append(a)
                bateria = self.capacidad
            bateria -= e
            distancia += d
            riesgo += r
        return {"orden": list(orden), "modo": modo, "objetivos": (distancia, riesgo, len(recargas)),
                "recargas": recargas}

    def validar(self, solucion):
        """Recalcula los costes y comprueba la visibilidad de cada segmento."""
        otra = self.evaluar(solucion["orden"], solucion["modo"])
        if otra is None or any(abs(a - b) > 1e-7 for a, b in zip(
                otra["objetivos"], solucion["objetivos"])):
            raise AssertionError("La ruta incumple las restricciones o los costes.")
        puntos = [0] + solucion["orden"] + [0]
        caminos = self.modos[solucion["modo"]]["caminos"]
        for a, b in zip(puntos, puntos[1:]):
            camino = caminos[a][b]
            for u, v in zip(camino, camino[1:]):
                if not visible(self.vertices[u], self.vertices[v], self.poligonos):
                    raise AssertionError("La ruta cruza una zona restringida.")
