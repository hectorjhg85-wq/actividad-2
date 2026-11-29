"""Ejecuta las cinco réplicas, valida las rutas y guarda resultados."""

import argparse
import csv
import json
import platform
from pathlib import Path
from statistics import mean, stdev
from time import process_time, perf_counter
import tracemalloc
from generar import generar
from modelo import Problema
from metricas import hipervolumen, diversidad, normalizar
from exact_bb.solver import resolver as bb
from geo_heuristic.solver import resolver as geo
from metaheuristic.solver import resolver as meta

BASE = Path(__file__).resolve().parent
ALGORITMOS = {"BB": bb, "Geo": geo, "SA": meta}


def ejecutar(ruta, algoritmo, semilla, presupuesto, iteraciones, presupuesto_pequeno=2_000_000):
    """Prepara el mapa y resuelve una réplica con el presupuesto indicado."""
    problema = Problema(ruta)
    if algoritmo == "BB" and problema.n <= 10:
        presupuesto = presupuesto_pequeno
    archivo, info = ALGORITMOS[algoritmo](
        problema, semilla=semilla, presupuesto=presupuesto, iteraciones=iteraciones)
    info["presupuesto_por_perfil"] = presupuesto if algoritmo == "BB" else None
    return problema, archivo, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancia", type=Path, help="JSON de un mapa")
    parser.add_argument("--presupuesto", type=int, default=3000,
                        help="nodos por perfil de BB")
    parser.add_argument("--iteraciones", type=int, default=2500,
                        help="pasos por perfil de recocido")
    parser.add_argument("--presupuesto-pequeno", type=int, default=2_000_000,
                        help="nodos por perfil de BB cuando N es menor o igual a 10")
    parser.add_argument("--salida", type=Path,
                        help="carpeta donde guardar los resultados de esta ejecución")
    args = parser.parse_args()
    if min(args.presupuesto, args.presupuesto_pequeno, args.iteraciones) <= 0:
        parser.error("Los presupuestos deben ser positivos.")
    if args.instancia is None:
        generar(BASE / "dataset")
    rutas = [args.instancia.resolve()] if args.instancia else sorted(
        (BASE / "dataset").glob("urbana_*.json"), key=lambda p: int(p.stem.split("_")[-1]))
    salida = args.salida.resolve() if args.salida else BASE / "resultados"
    if args.instancia is not None and args.salida is None:
        salida = salida / args.instancia.stem
    salida.mkdir(parents=True, exist_ok=True)
    registros = []
    resumen = []
    for ruta in rutas:
        grupo = []
        for algoritmo in ALGORITMOS:
            for replica in range(5):
                inicio_cpu = process_time()
                inicio = perf_counter()
                problema, archivo, info = ejecutar(
                    ruta, algoritmo, 100 + replica, args.presupuesto, args.iteraciones, args.presupuesto_pequeno)
                segundos = perf_counter() - inicio
                cpu = process_time() - inicio_cpu
                if not archivo:
                    raise ValueError(f"No se encontró ruta factible: {ruta.name}, {algoritmo}")
                for solucion in archivo:
                    problema.validar(solucion)
                registro = {"instancia": ruta.stem, "n": problema.n, "algoritmo": algoritmo,
                            "replica": replica + 1, "semilla": 100 + replica,
                            "segundos": segundos, "cpu_s": cpu, "frente": archivo, **info}
                grupo.append(registro)
                print(ruta.stem, algoritmo, replica + 1, f"{segundos:.3f}s",
                      len(archivo), info["estado"], flush=True)
            # La instrumentación de memoria se hace fuera de los lotes temporizados.
            tracemalloc.start()
            try:
                ejecutar(ruta, algoritmo, 100, args.presupuesto, args.iteraciones, args.presupuesto_pequeno)
                pico = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            for registro in grupo:
                if registro["algoritmo"] == algoritmo:
                    registro["pico_bytes"] = pico

        todos = [s["objetivos"] for r in grupo for s in r["frente"]]
        minimo = [min(p[k] for p in todos) for k in range(3)]
        maximo = [max(p[k] for p in todos) for k in range(3)]
        for registro in grupo:
            puntos = normalizar([s["objetivos"] for s in registro["frente"]], minimo, maximo)
            registro["hv"] = hipervolumen(puntos)
            registro["diversidad"] = diversidad(puntos)
            registro["normalizacion"] = {"minimo": minimo, "maximo": maximo}
        for algoritmo in ALGORITMOS:
            filas = [r for r in grupo if r["algoritmo"] == algoritmo]
            resumen.append({
                "n": filas[0]["n"], "algoritmo": algoritmo,
                "tiempo_s": mean(r["segundos"] for r in filas),
                "sd_tiempo": stdev(r["segundos"] for r in filas),
                "cpu_s": mean(r["cpu_s"] for r in filas),
                "pico_KiB": filas[0]["pico_bytes"] / 1024,
                "hv": mean(r["hv"] for r in filas),
                "sd_hv": stdev(r["hv"] for r in filas),
                "diversidad": mean(r["diversidad"] for r in filas),
                "soluciones": mean(len(r["frente"]) for r in filas),
                "recargas_min": min(s["objetivos"][2] for r in filas for s in r["frente"]),
                "recargas_max": max(s["objetivos"][2] for r in filas for s in r["frente"]),
                "certificados": sum(r["certificado"] for r in filas)})
        registros.extend(grupo)
        (salida / "fronteras.json").write_text(json.dumps(
            registros, indent=2, ensure_ascii=False), encoding="utf-8")
        with (salida / "resumen.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(resumen[0]))
            writer.writeheader()
            writer.writerows(resumen)
    (salida / "entorno.json").write_text(json.dumps({
        "python": platform.python_version(), "sistema": platform.platform(),
        "replicas": 5, "presupuesto": args.presupuesto,
        "presupuesto_pequeno": args.presupuesto_pequeno,
        "iteraciones": args.iteraciones}, indent=2), encoding="utf-8")
    from graficas import crear, frontera_svg, mapa_svg, frente_25
    crear(resumen, registros, salida)
    frontera_svg(registros, salida / "fronteras.svg")
    frente_25(registros, salida / "frente_mayor.svg")
    ultimo = [r for r in registros if r["n"] == max(r["n"] for r in registros)
              and r["algoritmo"] == "SA" and r["replica"] == 1][0]
    problema_mapa = Problema(rutas[-1])
    solucion_mapa = min(ultimo["frente"], key=lambda s: s["objetivos"][0])
    mapa_svg(problema_mapa, solucion_mapa, salida / "mapa.svg")
    print("Resultados guardados en", salida, flush=True)


if __name__ == "__main__":
    main()
