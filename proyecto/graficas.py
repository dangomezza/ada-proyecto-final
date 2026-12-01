"""
Gráficas del informe a partir del CSV de tiempos.

Uso:

    python -m proyecto.graficas resultados/dificil/tiempos.csv --titulo "números de hasta n bits"

Escribe en la carpeta graficas/ junto al CSV:
- cajas.png: los diagramas de cajas (bigotes) de todas las estrategias en
  todos los n, en una sola figura con eje logarítmico.
- cajas_n<N>.png: uno por tamaño, una caja por estrategia.
- medianas.png: la mediana del tiempo contra n, una línea por estrategia, con
  la franja del primer al tercer cuartil. Escala logarítmica en el tiempo: una
  exponencial se ve como una recta; una polinomial se va aplanando.

Cada estrategia tiene SIEMPRE el mismo color y el mismo marcador, en todas las
figuras: el color sigue a la estrategia, no a su posición. El marcador permite
distinguirlas también en blanco y negro o con daltonismo.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo archivos
import matplotlib.pyplot as plt  # noqa: E402

from .estadisticas import agrupar, leer_tiempos, resumen  # noqa: E402

# Paleta categórica validada (luminosidad, croma y separación con daltonismo).
ESTILO = {
    "fuerza bruta": {"color": "#2a78d6", "marcador": "o"},
    "programación dinámica": {"color": "#eb6834", "marcador": "s"},
    "backtracking": {"color": "#1baf7a", "marcador": "^"},
    "voraz LPT": {"color": "#eda100", "marcador": "D"},
}
OTROS = ["#e87ba4", "#008300", "#7e57c2", "#8c8c8c"]
TINTA = "#3b3b38"
TINTA_SUAVE = "#8a8983"

plt.rcParams.update({
    "font.size": 10,
    "axes.edgecolor": TINTA_SUAVE,
    "axes.labelcolor": TINTA,
    "axes.titlecolor": TINTA,
    "xtick.color": TINTA_SUAVE,
    "ytick.color": TINTA_SUAVE,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
})


def estilo(nombre, estrategias):
    """Color y marcador de una estrategia; las que no están en ESTILO toman OTROS en orden."""
    if nombre in ESTILO:
        return ESTILO[nombre]
    extra = [e for e in estrategias if e not in ESTILO]
    return {"color": OTROS[extra.index(nombre) % len(OTROS)], "marcador": "v"}


def _estrategias_en_orden(filas):
    vistas = []
    for fila in filas:
        if fila["estrategia"] not in vistas:
            vistas.append(fila["estrategia"])
    return vistas


def _cajas(eje, datos, posiciones, color, ancho):
    partes = eje.boxplot(datos, positions=posiciones, widths=ancho, patch_artist=True,
                         showfliers=True, manage_ticks=False,
                         flierprops={"marker": ".", "markersize": 2, "alpha": 0.35,
                                     "markeredgecolor": color, "markerfacecolor": color},
                         medianprops={"color": TINTA, "linewidth": 1.5},
                         whiskerprops={"color": color, "linewidth": 1.2},
                         capprops={"color": color, "linewidth": 1.2},
                         boxprops={"edgecolor": color, "linewidth": 1.2})
    for caja in partes["boxes"]:
        caja.set_facecolor(color + "40")    # el mismo color, translúcido


def graficar_cajas(filas, carpeta, titulo=None):
    """Un diagrama de cajas por cada n. Retorna la lista de archivos escritos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    grupos = agrupar(filas)
    estrategias = _estrategias_en_orden(filas)
    escritos = []
    for n in sorted({n for _, n in grupos}):
        nombres = [e for e in estrategias if (e, n) in grupos]
        figura, eje = plt.subplots(figsize=(7, 4))
        for i, nombre in enumerate(nombres):
            _cajas(eje, [grupos[(nombre, n)]], [i], estilo(nombre, estrategias)["color"], 0.55)
        eje.set_xticks(range(len(nombres)), nombres)
        eje.set_yscale("log")
        eje.set_ylabel("tiempo (ms, escala log)")
        eje.set_title(f"n = {n}, {len(grupos[(nombres[0], n)])} instancias"
                      + (f" · {titulo}" if titulo else ""), fontsize=10)
        eje.grid(axis="y", alpha=0.25)
        figura.tight_layout()
        ruta = carpeta / f"cajas_n{n}.png"
        figura.savefig(ruta, dpi=150)
        plt.close(figura)
        escritos.append(ruta)
    return escritos


def graficar_cajas_juntas(filas, carpeta, titulo=None):
    """Todas las cajas en una figura: n en el eje x, una caja por estrategia en cada n."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    grupos = agrupar(filas)
    estrategias = _estrategias_en_orden(filas)
    tamanos = sorted({n for _, n in grupos})
    k = len(estrategias)
    ancho = 0.8 / k
    figura, eje = plt.subplots(figsize=(9, 4.6))
    for j, nombre in enumerate(estrategias):
        presentes = [i for i, n in enumerate(tamanos) if (nombre, n) in grupos]
        posiciones = [i - 0.4 + ancho * (j + 0.5) for i in presentes]
        datos = [grupos[(nombre, tamanos[i])] for i in presentes]
        color = estilo(nombre, estrategias)["color"]
        _cajas(eje, datos, posiciones, color, ancho * 0.85)
        eje.plot([], [], color=color, marker="s", linestyle="", markersize=8, label=nombre)
    eje.set_xticks(range(len(tamanos)), [str(n) for n in tamanos])
    eje.set_xlabel("n (cuántos números)")
    eje.set_yscale("log")
    eje.set_ylabel("tiempo (ms, escala log)")
    eje.set_title("Distribución del tiempo por tamaño" + (f" · {titulo}" if titulo else ""),
                  fontsize=10)
    eje.grid(axis="y", alpha=0.25)
    eje.legend(loc="upper left", ncols=min(k, 4))
    figura.tight_layout()
    ruta = carpeta / "cajas.png"
    figura.savefig(ruta, dpi=150)
    plt.close(figura)
    return ruta


def graficar_medianas(filas, carpeta, titulo=None):
    """Mediana del tiempo contra n, con la franja Q1-Q3. Retorna la ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    tabla = resumen(filas)
    estrategias = _estrategias_en_orden(filas)
    figura, eje = plt.subplots(figsize=(8, 4.6))
    for nombre in estrategias:
        puntos = sorted((f["n"], f["mediana_ms"], f["q1_ms"], f["q3_ms"])
                        for f in tabla if f["estrategia"] == nombre)
        ns = [p[0] for p in puntos]
        e = estilo(nombre, estrategias)
        eje.fill_between(ns, [p[2] for p in puntos], [p[3] for p in puntos],
                         color=e["color"], alpha=0.15, linewidth=0)
        eje.plot(ns, [p[1] for p in puntos], color=e["color"], marker=e["marcador"],
                 markersize=6, linewidth=2, label=nombre)
        # Etiqueta directa al final de cada línea.
        eje.annotate(nombre, (ns[-1], puntos[-1][1]), xytext=(6, 0), textcoords="offset points",
                     va="center", fontsize=8.5, color=TINTA)
    eje.set_yscale("log")
    tamanos = sorted({f["n"] for f in tabla})
    if tamanos[-1] / max(tamanos[0], 1) > 8:
        # n muy disperso (5 a 100): eje x logarítmico. En log-log una
        # polinomial n^k se ve como una recta de pendiente k.
        eje.set_xscale("log")
        eje.minorticks_off()
        eje.set_xlabel("n (cuántos números, escala log)")
    else:
        eje.set_xlabel("n (cuántos números)")
    eje.set_xticks(tamanos, [str(n) for n in tamanos])
    eje.set_ylabel("mediana del tiempo (ms, escala log)")
    eje.set_title("Mediana del tiempo según n (franja: del primer al tercer cuartil)"
                  + (f"\n{titulo}" if titulo else ""), fontsize=10)
    eje.grid(alpha=0.25)
    eje.legend(loc="upper left")
    eje.margins(x=0.12)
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
    parser.add_argument("--titulo", default=None, help="qué familia de instancias es")
    args = parser.parse_args(argv)

    filas = leer_tiempos(args.csv)
    carpeta = args.carpeta or Path(args.csv).with_name("graficas")
    escritos = graficar_cajas(filas, carpeta, args.titulo)
    escritos += [graficar_cajas_juntas(filas, carpeta, args.titulo),
                 graficar_medianas(filas, carpeta, args.titulo)]
    for ruta in escritos:
        print(f"Escrita {ruta}")


if __name__ == "__main__":
    main()
