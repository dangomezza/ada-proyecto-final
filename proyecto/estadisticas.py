"""
Resumen estadístico del CSV de tiempos: lo que pidió Aponte (16-oct, min 1:40):
medianas, máximos, mínimos y desviación estándar, por estrategia y tamaño.

Uso:

    python -m proyecto.estadisticas resultados/tiempos.csv

Escribe resultados/resumen.csv e imprime la tabla. También avisa si dos
estrategias exactas dieron valores distintos en la misma instancia: eso es un
error de implementación y hay que revisarlo antes de creerle a los tiempos.
"""

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

COLUMNAS_RESUMEN = ["estrategia", "n", "cantidad", "media_ms", "mediana_ms",
                    "q1_ms", "q3_ms", "minimo_ms", "maximo_ms", "desviacion_ms"]


def leer_tiempos(ruta):
    """Lee el CSV de medir.py. Retorna una lista de dict con n y tiempo_ns como int."""
    with Path(ruta).open(newline="", encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    for fila in filas:
        fila["n"] = int(fila["n"])
        fila["tiempo_ns"] = int(fila["tiempo_ns"])
    return filas


def agrupar(filas):
    """Tiempos en milisegundos agrupados por (estrategia, n), en el orden en que aparecen."""
    grupos = defaultdict(list)
    for fila in filas:
        grupos[(fila["estrategia"], fila["n"])].append(fila["tiempo_ns"] / 1e6)
    return grupos


def resumen(filas):
    """
    Estadísticas de cada (estrategia, n).

    Retorna:
    list[dict]: una fila por (estrategia, n) con las columnas de COLUMNAS_RESUMEN.
    La desviación es la muestral (n - 1); con un solo dato queda en 0.
    """
    salida = []
    for (estrategia, n), tiempos in agrupar(filas).items():
        if len(tiempos) >= 2:
            q1, _, q3 = statistics.quantiles(tiempos, n=4)
            desviacion = statistics.stdev(tiempos)
        else:
            q1 = q3 = tiempos[0]
            desviacion = 0.0
        salida.append({
            "estrategia": estrategia,
            "n": n,
            "cantidad": len(tiempos),
            "media_ms": statistics.fmean(tiempos),
            "mediana_ms": statistics.median(tiempos),
            "q1_ms": q1,
            "q3_ms": q3,
            "minimo_ms": min(tiempos),
            "maximo_ms": max(tiempos),
            "desviacion_ms": desviacion,
        })
    return salida


def discrepancias(filas, exactas):
    """
    Instancias en que las estrategias exactas no dieron el mismo valor.

    Parámetros:
    filas (list[dict]): las del CSV.
    exactas (set[str]): nombres de las estrategias que deben dar el óptimo.

    Retorna:
    dict: {instancia: {estrategia: valor}} solo con las instancias en desacuerdo.
    """
    valores = defaultdict(dict)
    for fila in filas:
        if fila["estrategia"] in exactas:
            valores[fila["instancia"]][fila["estrategia"]] = fila["valor"]
    return {i: v for i, v in valores.items() if len(set(v.values())) > 1}


def escribir_resumen(filas_resumen, ruta):
    """Escribe el resumen como CSV."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_RESUMEN)
        escritor.writeheader()
        escritor.writerows(filas_resumen)
    return ruta


def main(argv=None):
    from .estrategias import ESTRATEGIAS

    parser = argparse.ArgumentParser(description="Resumen estadístico de los tiempos.")
    parser.add_argument("csv", help="el CSV que escribió proyecto.medir")
    parser.add_argument("--salida", default=None,
                        help="por defecto, resumen.csv junto al CSV de tiempos")
    args = parser.parse_args(argv)

    filas = leer_tiempos(args.csv)
    tabla = resumen(filas)
    salida = args.salida or Path(args.csv).with_name("resumen.csv")
    escribir_resumen(tabla, salida)

    print(f"{'estrategia':<22}{'n':>6}{'cant.':>8}{'mediana ms':>14}{'mín ms':>12}{'máx ms':>12}{'desv ms':>12}")
    for f in tabla:
        print(f"{f['estrategia']:<22}{f['n']:>6}{f['cantidad']:>8}{f['mediana_ms']:>14.4f}"
              f"{f['minimo_ms']:>12.4f}{f['maximo_ms']:>12.4f}{f['desviacion_ms']:>12.4f}")

    malas = discrepancias(filas, {e.nombre for e in ESTRATEGIAS if e.exacta})
    if malas:
        print(f"\nOJO: {len(malas)} instancias con valores distintos entre estrategias exactas. "
              f"Primera: {next(iter(malas.items()))}")
    print(f"\nResumen escrito en {salida}")


if __name__ == "__main__":
    main()
