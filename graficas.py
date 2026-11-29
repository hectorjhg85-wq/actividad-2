"""Gráficas SVG reproducibles sin instalar paquetes."""

import math
from html import escape
from pathlib import Path

COLORES = {"BB": "#245586", "Geo": "#b76316", "SA": "#22764b"}


def grafica_lineas(resumen, campo, titulo, eje, ruta, log=False):
    ancho, alto = 800, 380
    izquierda, derecha, arriba, abajo = 120, 770, 50, 315
    valores = [r[campo] for r in resumen]
    transformar = math.log10 if log else lambda x: x
    minimo = min(transformar(v) for v in valores) if log else 0
    maximo = max(transformar(v) for v in valores)
    margen = max(0.1, (maximo - minimo) * 0.12)
    minimo, maximo = minimo - (margen if log else 0), maximo + margen
    ns = sorted(set(r["n"] for r in resumen))

    def x(n):
        return izquierda + (n - min(ns)) / max(1, max(ns) - min(ns)) * (derecha - izquierda)

    def y(v):
        return abajo - (transformar(v) - minimo) / (maximo - minimo) * (abajo - arriba)

    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}">',
              '<rect width="100%" height="100%" fill="white"/>',
              '<g font-family="Arial" font-size="20" fill="#202020">',
              f'<text x="400" y="25" text-anchor="middle" font-size="24">{escape(titulo)}</text>']
    for i in range(5):
        valor = minimo + (maximo - minimo) * i / 4
        v = 10 ** valor if log else valor
        yy = y(v)
        partes += [f'<line x1="{izquierda}" y1="{yy}" x2="{derecha}" y2="{yy}" stroke="#dddddd"/>',
                   f'<text x="110" y="{yy+5}" text-anchor="end">{v:.3f}</text>']
    for n in ns:
        partes.append(f'<text x="{x(n)}" y="337" text-anchor="middle">{n}</text>')
    partes += [f'<text x="430" y="365" text-anchor="middle">Número de destinos N</text>',
               f'<text x="20" y="190" transform="rotate(-90 20 190)" text-anchor="middle">{escape(eje)}</text>']
    for index, (algoritmo, color) in enumerate(COLORES.items()):
        filas = sorted((r for r in resumen if r["algoritmo"] == algoritmo), key=lambda r: r["n"])
        puntos = " ".join(f'{x(r["n"]):.2f},{y(r[campo]):.2f}' for r in filas)
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for r in filas:
            partes.append(f'<circle cx="{x(r["n"])}" cy="{y(r[campo])}" r="4" fill="{color}"/>')
        partes.append(f'<text x="{570+index*65}" y="48" fill="{color}">{algoritmo}</text>')
    partes.append('</g></svg>')
    Path(ruta).write_text("".join(partes), encoding="utf-8")


def crear(resumen, registros, carpeta):
    grafica_lineas(resumen, "tiempo_s", "Tiempo medio de cinco réplicas", "Segundos en escala logarítmica",
                   carpeta / "tiempo.svg", log=True)
    grafica_lineas(resumen, "hv", "Hipervolumen normalizado de los tres objetivos",
                   "Hipervolumen", carpeta / "hipervolumen.svg")
    grafica_lineas(resumen, "diversidad", "Distancia media entre soluciones",
                   "Distancia euclídea normalizada", carpeta / "diversidad.svg")

def frontera_svg(registros, ruta):
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="640" viewBox="0 0 900 640">',
              '<rect width="100%" height="100%" fill="white"/>',
              '<g font-family="Arial" font-size="13" fill="#202020">',
              '<text x="450" y="24" text-anchor="middle" font-size="24">Fronteras de la primera réplica</text>']
    for indice, n in enumerate(sorted(set(r["n"] for r in registros))):
        filas = [r for r in registros if r["n"] == n and r["replica"] == 1]
        puntos = [s["objetivos"] for r in filas for s in r["frente"]]
        min_d, max_d = min(p[0] for p in puntos), max(p[0] for p in puntos)
        min_r, max_r = min(p[1] for p in puntos), max(p[1] for p in puntos)
        izq, sup = 70 + (indice % 2) * 440, 65 + (indice // 2) * 280
        x = lambda v: izq + 320 * (v - min_d) / max(1, max_d - min_d)
        y = lambda v: sup + 195 - 170 * (v - min_r) / max(1, max_r - min_r)
        partes += [f'<text x="{izq+160}" y="{sup-10}" text-anchor="middle">N = {n}</text>',
                   f'<path d="M {izq} {sup} V {sup+205} H {izq+340}" fill="none" stroke="#777"/>',
                   f'<text x="{izq+160}" y="{sup+243}" text-anchor="middle">Distancia ({min_d:.0f} a {max_d:.0f})</text>',
                   f'<text x="{izq-18}" y="{sup+100}" transform="rotate(-90 {izq-18} {sup+100})" text-anchor="middle">Riesgo ({min_r:.0f} a {max_r:.0f})</text>']
        for fila in filas:
            color = COLORES[fila["algoritmo"]]
            for sol in fila["frente"]:
                d, r, c = sol["objetivos"]
                xx, yy = x(d), y(r)
                if fila["algoritmo"] == "BB":
                    partes.append(f'<rect x="{xx-4}" y="{yy-4}" width="8" height="8" fill="none" stroke="{color}" stroke-width="2"/>')
                elif fila["algoritmo"] == "Geo":
                    partes.append(f'<path d="M {xx} {yy-5} L {xx-5} {yy+4} L {xx+5} {yy+4} Z" fill="none" stroke="{color}" stroke-width="2"/>')
                else:
                    partes.append(f'<circle cx="{xx}" cy="{yy}" r="3" fill="{color}"/>')
                partes.append(f'<text x="{xx+5}" y="{yy-5}" fill="{color}" font-size="10">{c}</text>')
    partes.append('<text x="450" y="628" text-anchor="middle">Azul BB · naranja Geo · verde SA · número junto al punto = recargas</text></g></svg>')
    Path(ruta).write_text("".join(partes), encoding="utf-8")


def mapa_svg(problema, solucion, ruta):
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="470" viewBox="0 0 800 470">',
              '<rect width="100%" height="100%" fill="white"/>',
              '<g font-family="Arial" font-size="20">',
              f'<text x="400" y="24" text-anchor="middle" font-size="24">Mapa de {problema.n} destinos y una ruta factible de SA</text>']
    xy = lambda p: (200 + 4 * p[0], 430 - 4 * p[1])
    for zona in problema.datos["sensibles"]:
        a, b, c, d = zona["rectangulo"]
        x1, y1 = xy((a, d))
        x2, y2 = xy((c, b))
        partes.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="#f4e5c9" stroke="none"/>')
    for pol in problema.poligonos:
        puntos = " ".join(f"{xy(p)[0]},{xy(p)[1]}" for p in pol)
        partes.append(f'<polygon points="{puntos}" fill="#c6c6c6" stroke="#777"/>')
    secuencia = [0] + solucion["orden"] + [0]
    for a, b in zip(secuencia, secuencia[1:]):
        camino = problema.modos[solucion["modo"]]["caminos"][a][b]
        puntos = " ".join(f"{xy(problema.vertices[i])[0]},{xy(problema.vertices[i])[1]}" for i in camino)
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="#22764b" stroke-width="1.5"/>')
    for i, p in enumerate(problema.puntos):
        x, y = xy(p)
        color = "#a32c23" if i == 0 else "#202020"
        partes.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        if i == 0:
            partes.append(f'<text x="{x+5}" y="{y-5}">H</text>')
        if i in solucion["recargas"]:
            partes.append(f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="#245586" stroke-width="2"/>')
    partes.append('<text x="400" y="460" text-anchor="middle">Gris no-fly · beige zona sensible · círculo azul parada de recarga</text></g></svg>')
    Path(ruta).write_text("".join(partes), encoding="utf-8")

def frente_25(registros, ruta):
    n = max(r["n"] for r in registros)
    filas = [r for r in registros if r["n"] == n and r["replica"] == 1]
    puntos = [s["objetivos"] for r in filas for s in r["frente"]]
    d0, d1 = min(p[0] for p in puntos), max(p[0] for p in puntos)
    r0, r1 = min(p[1] for p in puntos), max(p[1] for p in puntos)
    x = lambda v: 105 + 600 * (v-d0) / max(1,d1-d0)
    y = lambda v: 300 - 215 * (v-r0) / max(1,r1-r0)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="410">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g font-family="Arial" font-size="20" fill="#202020">',
         f'<text x="400" y="28" text-anchor="middle" font-size="24">Distancia y riesgo con N = {n}</text>']
    for i in range(4):
        d=d0+(d1-d0)*i/3
        r=r0+(r1-r0)*i/3
        s += [f'<text x="{x(d)}" y="340" text-anchor="middle">{d:.0f}</text>',
              f'<text x="85" y="{y(r)+6}" text-anchor="end">{r:.0f}</text>',
              f'<line x1="100" y1="{y(r)}" x2="740" y2="{y(r)}" stroke="#ddd"/>']
    s += ['<text x="420" y="375" text-anchor="middle">Distancia</text>',
          '<text x="30" y="190" transform="rotate(-90 30 190)" text-anchor="middle">Riesgo</text>']
    for fila in filas:
        c=COLORES[fila["algoritmo"]]
        for sol in fila["frente"]:
            d,r,rec=sol["objetivos"]
            xx,yy=x(d),y(r)
            if fila["algoritmo"]=="BB":
                s.append(f'<rect x="{xx-6}" y="{yy-6}" width="12" height="12" fill="none" stroke="{c}" stroke-width="2"/>')
            elif fila["algoritmo"]=="Geo":
                s.append(f'<path d="M {xx} {yy-8} L {xx-8} {yy+6} L {xx+8} {yy+6} Z" fill="none" stroke="{c}" stroke-width="2"/>')
            else:
                s.append(f'<circle cx="{xx}" cy="{yy}" r="5" fill="{c}"/>')
            s.append(f'<text x="{xx+8}" y="{yy-7}" fill="{c}">{rec}</text>')
    s.append('<text x="400" y="405" text-anchor="middle">Azul BB · naranja Geo · verde SA · números = recargas</text></g></svg>')
    Path(ruta).write_text("".join(s),encoding="utf-8")
