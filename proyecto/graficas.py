"""
Gráficas del informe a partir del CSV de tiempos.

Uso:

    python -m proyecto.graficas resultados/dificil/tiempos.csv --titulo "números de hasta n bits"

Escribe en la carpeta graficas/ junto al CSV:
- cajas.pdf (y cajas.png): los diagramas de cajas (bigotes) de todas las
  estrategias en todos los n, en una sola figura con eje logarítmico.
- medianas.pdf (y medianas.png): la mediana del tiempo contra n, una línea por
  estrategia, con la franja del primer al tercer cuartil. Escala logarítmica en
  el tiempo: una exponencial se ve como una recta; una polinomial se va aplanando.
- cajas_n<N>.png: una por tamaño, una caja por estrategia (para explorar; no
  van en el informe).

El informe incluye los PDF: son vectoriales y se dibujan al ancho exacto del
texto (ANCHO), así que la letra sale a su tamaño real, sin escalar. El PNG
queda para verlas rápido fuera de LaTeX.

Cada estrategia tiene SIEMPRE el mismo color y el mismo marcador, en todas las
figuras: el color sigue a la estrategia, no a su posición. El marcador permite
distinguirlas también en blanco y negro o con daltonismo.
"""

import argparse
import logging
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo archivos
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

from .estadisticas import agrupar, leer_tiempos, resumen  # noqa: E402

# fontTools avisa de rarezas inofensivas de Helvetica.ttc al incrustarla en el PDF.
logging.getLogger("fontTools").setLevel(logging.ERROR)

# Ancho del texto del informe: A4 (21 cm) menos 2,3 cm de margen a cada lado.
ANCHO = 16.4 / 2.54

# Paleta categórica de cuatro colores, validada con un validador de paletas
# (OKLab, simulación de daltonismo) comparando TODAS las parejas (en la gráfica de medianas cualquier
# línea puede quedar junto a cualquier otra): separación con daltonismo
# (protanopia, deuteranopia) ΔE ≥ 13 en la peor pareja y ΔE ≥ 24 con visión
# normal. El amarillo queda por debajo de 3:1 de contraste con el blanco: por
# eso cada línea lleva además su nombre al final y su marcador propio, y las
# cifras están en las tablas.
ESTILO = {
    "fuerza bruta": {"color": "#2a78d6", "marcador": "o"},
    "programación dinámica": {"color": "#d55181", "marcador": "s"},
    "backtracking": {"color": "#008300", "marcador": "^"},
    "Karmarkar-Karp": {"color": "#eda100", "marcador": "D"},
}
OTROS = ["#6250d6", "#e34948", "#1baf7a", "#8c8c8c"]
TINTA = "#1e2430"          # el color del texto del informe
TINTA_SUAVE = "#52514e"    # números de los ejes
REJILLA = "#e1e0d9"        # líneas de la rejilla: finas, continuas, discretas
EJE = "#c3c2b7"            # la línea de los ejes
FONDO = "#ffffff"

plt.rcParams.update({
    # Helvetica es la sans del sistema más parecida a TeX Gyre Heros, la de los
    # pies de figura del informe; Arial y DejaVu Sans quedan de respaldo.
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8.5,
    "axes.titlesize": 9,
    "axes.edgecolor": EJE,
    "axes.linewidth": 0.6,
    "axes.labelcolor": TINTA,
    "axes.titlecolor": TINTA,
    "axes.facecolor": FONDO,
    "figure.facecolor": FONDO,
    "xtick.color": EJE,
    "ytick.color": EJE,
    "xtick.labelcolor": TINTA_SUAVE,
    "ytick.labelcolor": TINTA_SUAVE,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "ytick.minor.width": 0.4,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "ytick.minor.size": 1.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": REJILLA,
    "grid.linewidth": 0.5,
    "grid.linestyle": "-",
    "legend.frameon": False,
    "pdf.fonttype": 42,        # fuentes TrueType incrustadas: texto seleccionable en el PDF
    "svg.fonttype": "none",
    "savefig.dpi": 200,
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


def _ms(valor, _posicion=None):
    """Marca del eje de tiempo en milisegundos con coma decimal: 0,001 · 0,1 · 1 · 100."""
    if valor <= 0:
        return ""
    k = round(math.log10(valor))
    if not math.isclose(valor, 10.0 ** k, rel_tol=1e-6):
        return ""
    return f"{valor:.{max(0, -k)}f}".replace(".", ",")


def _eje_tiempo_log(eje, etiqueta):
    """Eje y logarítmico en ms: una marca por potencia de 10, escrita como número."""
    eje.set_yscale("log")
    eje.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
    eje.yaxis.set_major_formatter(FuncFormatter(_ms))
    eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
    eje.yaxis.set_minor_formatter(NullFormatter())
    eje.set_ylabel(etiqueta)
    eje.grid(axis="y", which="major")
    eje.set_axisbelow(True)


def _guardar(figura, ruta_base, formatos=("pdf", "png")):
    """Guarda la figura en cada formato. Retorna las rutas, la primera es la del informe."""
    rutas = []
    for formato in formatos:
        ruta = Path(ruta_base).with_suffix("." + formato)
        figura.savefig(ruta, facecolor=FONDO, metadata={"CreationDate": None}
                       if formato == "pdf" else None)
        rutas.append(ruta)
    plt.close(figura)
    return rutas


def _cajas(eje, datos, posiciones, color, ancho):
    partes = eje.boxplot(datos, positions=posiciones, widths=ancho, patch_artist=True,
                         showfliers=True, manage_ticks=False,
                         flierprops={"marker": "o", "markersize": 1.6, "alpha": 0.35,
                                     "markeredgewidth": 0, "markerfacecolor": color},
                         medianprops={"color": TINTA, "linewidth": 1.1,
                                      "solid_capstyle": "butt"},
                         whiskerprops={"color": color, "linewidth": 0.9},
                         capprops={"color": color, "linewidth": 0.9},
                         boxprops={"edgecolor": color, "linewidth": 0.9})
    for caja in partes["boxes"]:
        caja.set_facecolor(color + "40")    # el mismo color, translúcido


def _leyenda_cajas(eje, estrategias, columnas=4):
    """Leyenda en una fila sobre el área de datos: nunca tapa una caja."""
    muestras = [Patch(facecolor=estilo(e, estrategias)["color"] + "40",
                      edgecolor=estilo(e, estrategias)["color"], linewidth=0.9, label=e)
                for e in estrategias]
    eje.legend(handles=muestras, loc="lower left", bbox_to_anchor=(0, 1.02),
               ncols=min(columnas, len(estrategias)), borderaxespad=0,
               handlelength=1.1, handleheight=0.9, columnspacing=1.6, handletextpad=0.5)


def graficar_cajas(filas, carpeta, titulo=None):
    """Un diagrama de cajas por cada n (PNG, para explorar). Retorna la lista de archivos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    grupos = agrupar(filas)
    estrategias = _estrategias_en_orden(filas)
    escritos = []
    for n in sorted({n for _, n in grupos}):
        nombres = [e for e in estrategias if (e, n) in grupos]
        figura, eje = plt.subplots(figsize=(ANCHO * 0.75, 3.0), layout="constrained")
        for i, nombre in enumerate(nombres):
            _cajas(eje, [grupos[(nombre, n)]], [i], estilo(nombre, estrategias)["color"], 0.55)
        eje.set_xticks(range(len(nombres)), nombres)
        eje.tick_params(axis="x", length=0)
        _eje_tiempo_log(eje, "tiempo por instancia (ms, escala log)")
        eje.set_title(f"n = {n}, {len(grupos[(nombres[0], n)])} instancias"
                      + (f" · {titulo}" if titulo else ""), loc="left")
        escritos += _guardar(figura, carpeta / f"cajas_n{n}", formatos=("png",))
    return escritos


def graficar_cajas_juntas(filas, carpeta, titulo=None):
    """Todas las cajas en una figura: n en el eje x, una caja por estrategia en cada n.

    Retorna la ruta del PDF (escribe también el PNG). El título de la familia
    no se dibuja: lo lleva el pie de figura del informe.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    grupos = agrupar(filas)
    estrategias = _estrategias_en_orden(filas)
    tamanos = sorted({n for _, n in grupos})
    k = len(estrategias)
    ancho = 0.84 / k
    figura, eje = plt.subplots(figsize=(ANCHO, 3.3), layout="constrained")
    # Una franja gris muy suave cada dos tamaños: agrupa las cajas de un mismo n.
    for i in range(0, len(tamanos), 2):
        eje.axvspan(i - 0.5, i + 0.5, color="#f4f5f7", zorder=0, linewidth=0)
    for j, nombre in enumerate(estrategias):
        presentes = [i for i, n in enumerate(tamanos) if (nombre, n) in grupos]
        posiciones = [i - 0.42 + ancho * (j + 0.5) for i in presentes]
        datos = [grupos[(nombre, tamanos[i])] for i in presentes]
        _cajas(eje, datos, posiciones, estilo(nombre, estrategias)["color"], ancho * 0.78)
    eje.set_xticks(range(len(tamanos)), [str(n) for n in tamanos])
    eje.set_xlim(-0.5, len(tamanos) - 0.5)
    eje.tick_params(axis="x", length=0)
    eje.set_xlabel("n (cuántos números tiene la instancia)")
    _eje_tiempo_log(eje, "tiempo por instancia (ms, escala log)")
    _leyenda_cajas(eje, estrategias)
    return _guardar(figura, carpeta / "cajas")[0]


def _muestras_en_pantalla(eje, xs, ys, por_tramo=24):
    """Puntos (en píxeles) a lo largo de una línea, para saber qué tapa una etiqueta."""
    puntos = eje.transData.transform(np.column_stack([xs, ys]))
    if len(puntos) < 2:
        return puntos
    tramos = [np.linspace(a, b, por_tramo) for a, b in zip(puntos, puntos[1:])]
    return np.vstack(tramos)


def _etiquetar_finales(figura, eje, series):
    """El nombre de cada estrategia junto al último punto de su línea, sin choques.

    Prueba posiciones alrededor del punto final (derecha, arriba a la izquierda,
    arriba, abajo...) y se queda con la primera que no pisa otra etiqueta ni
    ninguna línea ni marcador, y que cabe dentro del área de datos. Así la
    etiqueta sigue pegada a su línea, sin apilarse ni alejarse de ella.
    """
    figura.canvas.draw()
    pintor = figura.canvas.get_renderer()
    escala = figura.dpi / 72
    area = eje.get_window_extent(pintor)
    obstaculos = np.vstack([_muestras_en_pantalla(eje, xs, ys) for _, xs, ys in series])
    candidatos = [((6, 0), "left", "center"), ((-3, 4), "right", "bottom"),
                  ((0, 6), "center", "bottom"), ((3, -4), "left", "top"),
                  ((0, -6), "center", "top"), ((-6, 0), "right", "center")]
    ocupadas = []
    for nombre, xs, ys in series:
        elegido = None
        for desplazamiento, ha, va in candidatos:
            texto = eje.annotate(nombre, (xs[-1], ys[-1]), xytext=desplazamiento,
                                 textcoords="offset points", ha=ha, va=va,
                                 fontsize=8, color=TINTA)
            caja = texto.get_window_extent(pintor).padded(1.5 * escala)
            dentro = (caja.x0 >= area.x0 and caja.x1 <= area.x1
                      and caja.y0 >= area.y0 and caja.y1 <= area.y1)
            pisa_linea = bool(np.any((obstaculos[:, 0] > caja.x0) & (obstaculos[:, 0] < caja.x1)
                                     & (obstaculos[:, 1] > caja.y0) & (obstaculos[:, 1] < caja.y1)))
            pisa_texto = any(caja.overlaps(otra) for otra in ocupadas)
            if dentro and not pisa_linea and not pisa_texto:
                elegido = caja
                break
            texto.remove()
        if elegido is None:      # sin hueco libre: a la derecha, como siempre
            texto = eje.annotate(nombre, (xs[-1], ys[-1]), xytext=candidatos[0][0],
                                 textcoords="offset points", ha="left", va="center",
                                 fontsize=8, color=TINTA)
            elegido = texto.get_window_extent(pintor)
        ocupadas.append(elegido)


def graficar_medianas(filas, carpeta, titulo=None):
    """Mediana del tiempo contra n, con la franja Q1-Q3.

    Retorna la ruta del PDF (escribe también el PNG). El título de la familia
    no se dibuja: lo lleva el pie de figura del informe.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    tabla = resumen(filas)
    estrategias = _estrategias_en_orden(filas)
    tamanos = sorted({f["n"] for f in tabla})
    figura, eje = plt.subplots(figsize=(ANCHO, 3.5), layout="constrained")
    series = []
    for nombre in estrategias:
        puntos = sorted((f["n"], f["mediana_ms"], f["q1_ms"], f["q3_ms"])
                        for f in tabla if f["estrategia"] == nombre)
        ns = [p[0] for p in puntos]
        medianas = [p[1] for p in puntos]
        e = estilo(nombre, estrategias)
        eje.fill_between(ns, [p[2] for p in puntos], [p[3] for p in puntos],
                         color=e["color"], alpha=0.14, linewidth=0, zorder=1)
        eje.plot(ns, medianas, color=e["color"], marker=e["marcador"], markersize=5,
                 markeredgecolor=FONDO, markeredgewidth=0.9, linewidth=1.6,
                 solid_joinstyle="round", solid_capstyle="round", label=nombre, zorder=3)
        series.append((nombre, ns, medianas))
    _eje_tiempo_log(eje, "mediana del tiempo (ms, escala log)")
    if tamanos[-1] / max(tamanos[0], 1) > 8:
        # n muy disperso (5 a 100): eje x logarítmico. En log-log una
        # polinomial n^k se ve como una recta de pendiente k.
        eje.set_xscale("log")
        eje.minorticks_off()
        eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
        eje.yaxis.set_minor_formatter(NullFormatter())
        eje.set_xlabel("n (cuántos números tiene la instancia, escala log)")
        eje.set_xlim(tamanos[0] / 1.25, tamanos[-1] * 1.9)
    else:
        eje.set_xlabel("n (cuántos números tiene la instancia)")
        paso = tamanos[-1] - tamanos[0]
        eje.set_xlim(tamanos[0] - 0.05 * paso, tamanos[-1] + 0.2 * paso)
    eje.set_xticks(tamanos, [str(n) for n in tamanos])
    eje.grid(axis="x", which="major")
    # Margen arriba (medio orden de magnitud) para que quepan las etiquetas.
    bajo = min(f["q1_ms"] for f in tabla)
    alto = max(f["q3_ms"] for f in tabla)
    eje.set_ylim(bajo / 1.6, alto * 3.5)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncols=min(len(estrategias), 4),
               borderaxespad=0, handlelength=2.2, columnspacing=1.6, handletextpad=0.5)
    _etiquetar_finales(figura, eje, series)
    return _guardar(figura, carpeta / "medianas")[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gráficas de los tiempos medidos.")
    parser.add_argument("csv", help="el CSV que escribió proyecto.medir")
    parser.add_argument("--carpeta", default=None,
                        help="por defecto, graficas/ junto al CSV de tiempos")
    parser.add_argument("--titulo", default=None,
                        help="qué familia de instancias es (va en las cajas por tamaño)")
    args = parser.parse_args(argv)

    filas = leer_tiempos(args.csv)
    carpeta = Path(args.carpeta or Path(args.csv).with_name("graficas"))
    escritos = graficar_cajas(filas, carpeta, args.titulo)
    for ruta in (graficar_cajas_juntas(filas, carpeta, args.titulo),
                 graficar_medianas(filas, carpeta, args.titulo)):
        escritos += [ruta, ruta.with_suffix(".png")]
    for ruta in escritos:
        print(f"Escrita {ruta}")


if __name__ == "__main__":
    main()
