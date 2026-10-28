"""
Gráficas del informe a partir del CSV de tiempos.

Uso:

    python -m proyecto.graficas resultados/tiempos.csv

Escribe en resultados/graficas/:
- cajas_n<N>.png: un diagrama de cajas (bigotes) por tamaño, una caja por estrategia.
- medianas.png: la mediana del tiempo contra n, una línea por estrategia, en
  escala logarítmica. Es la que se contrasta con la complejidad teórica: una
  exponencial se ve como una recta, una polinomial se va aplanando.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo archivos
import matplotlib.pyplot as plt  # noqa: E402

from .estadisticas import agrupar, leer_tiempos, resumen  # noqa: E402


def _estrategias_en_orden(filas):
    vistas = []
    for fila in filas:
        if fila["estrategia"] not in vistas:
            vistas.append(fila["estrategia"])
    return vistas


def graficar_cajas(filas, carpeta):
    """Un diagrama de cajas por cada n. Retorna la lista de archivos escritos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    grupos = agrupar(filas)
    estrategias = _estrategias_en_orden(filas)
    escritos = []
    for n in sorted({n for _, n in grupos}):
        nombres = [e for e in estrategias if (e, n) in grupos]
        datos = [grupos[(e, n)] for e in nombres]
        figura, eje = plt.subplots(figsize=(8, 4.5))
        eje.boxplot(datos, tick_labels=nombres, showfliers=True)
        eje.set_yscale("log")
        eje.set_ylabel("tiempo (ms, escala log)")
        eje.set_title(f"Tiempo de ejecución con n = {n} ({len(datos[0])} instancias)")
        eje.grid(axis="y", alpha=0.3)
        figura.tight_layout()
        ruta = carpeta / f"cajas_n{n}.png"
        figura.savefig(ruta, dpi=150)
        plt.close(figura)
        escritos.append(ruta)
    return escritos


def graficar_medianas(filas, carpeta):
    """Mediana del tiempo contra n, una línea por estrategia. Retorna la ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    tabla = resumen(filas)
    figura, eje = plt.subplots(figsize=(8, 4.5))
    for estrategia in _estrategias_en_orden(filas):
        puntos = sorted((f["n"], f["mediana_ms"]) for f in tabla if f["estrategia"] == estrategia)
        eje.plot([p[0] for p in puntos], [p[1] for p in puntos], marker="o", label=estrategia)
    eje.set_yscale("log")
    eje.set_xlabel("n")
    eje.set_ylabel("mediana del tiempo (ms, escala log)")
    eje.set_title("Mediana del tiempo según el tamaño de la instancia")
    eje.grid(alpha=0.3)
    eje.legend()
    figura.tight_layout()
    ruta = carpeta / "medianas.png"
    figura.savefig(ruta, dpi=150)
    plt.close(figura)
    return ruta


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gráficas de los tiempos medidos.")
    parser.add_argument("csv", help="el CSV que escribió proyecto.medir")
    parser.add_argument("--carpeta", default=None,
                        help="por defecto, graficas/ junto al CSV de tiempos")
    args = parser.parse_args(argv)

    filas = leer_tiempos(args.csv)
    carpeta = args.carpeta or Path(args.csv).with_name("graficas")
    for ruta in graficar_cajas(filas, carpeta) + [graficar_medianas(filas, carpeta)]:
        print(f"Escrita {ruta}")


if __name__ == "__main__":
    main()
