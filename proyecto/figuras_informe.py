r"""
Figuras de datos para el informe, hechas solo con los CSV que ya están en resultados/.
No mide nada.

    python -m proyecto.figuras_informe                       # todas, en resultados/
    python -m proyecto.figuras_informe --carpeta OTRA        # desde otra carpeta con dificil/ y facil/

Cada figura se escribe en PDF (la del informe) y PNG, en <familia>/graficas/:

Por familia (dificil y facil):
- contraste: cuántas veces crece la mediana del tiempo de un n al siguiente, con su
  intervalo del 95 % (contraste.csv), junto a lo que predice f(n). La tabla de contraste
  hecha gráfica.
- parejas: en qué porcentaje de las instancias A fue más lenta que B, por pareja y n
  (significancia.csv), con la raya del 50 %.
- memoria: la memoria pico mediana (y la máxima) contra n (recursos_resumen.csv).
  Media página de ancho: las dos familias van una al lado de la otra.

Solo en dificil/graficas:
- lenguajes: la mediana del tiempo en Python y en C contra n (lenguajes.csv).
- bootstrap: las 2000 razones bootstrap del primer paso de la fuerza bruta (n = 6 a 8),
  con el mismo procedimiento y la misma semilla que contraste.py: su intervalo es el de
  contraste.csv. Media página.
- signos: la binomial de la prueba de signos bajo H0 en dos parejas con n = 6, con el
  valor observado y las colas que forman el valor p.
- aciertos: el porcentaje de instancias con partición en que Karmarkar-Karp la halló,
  las dos familias juntas (aciertos.csv). Media página.
- ruido: el coeficiente de variación entre repeticiones y entre instancias contra n, las
  dos familias (ruido_resumen.csv).
- sumas: la suma S de las instancias contra n en las dos familias (columna S de
  error_relativo.csv, que guarda la de cada instancia), con lo que eso implica para la
  tabla de la programación dinámica.

Solo en facil/graficas:
- distribucion: el histograma del tiempo del backtracking con n = 15 (eje x log), con la
  mediana y la media: la cola larga que justifica usar la mediana. Media página.

Si falta el CSV de una figura (por ejemplo, en una carpeta de escenario, que no tiene
recursos ni C), esa figura se omite sin error. Mismo estilo que graficas.py: colores y
marcadores por estrategia (ESTILO), sin título dentro de la figura, comas decimales.
"""

import argparse
import csv
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import contraste as modulo_contraste
from . import graficas
from .estadisticas import leer_tiempos, prueba_de_signos

plt = graficas.plt
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import (FixedLocator, FuncFormatter, LogLocator,  # noqa: E402
                               NullFormatter, NullLocator)

CARPETA = Path("resultados")
ORDEN = ["fuerza bruta", "programación dinámica", "backtracking", "Karmarkar-Karp"]
ABREVIADA = {"fuerza bruta": "FB", "programación dinámica": "PD",
             "backtracking": "BT", "Karmarkar-Karp": "KK"}
MEDIO = graficas.ANCHO / 2 - 0.05     # media página: dos figuras lado a lado
ACENTO = "#e34948"                    # lo que no es una estrategia: colas del valor p, etc.
GRIS = "#8c8c8c"
NOMBRE_FAMILIA = {"dificil": "difícil (de 1 a $2^n$)", "facil": "fácil (de 1 a 1000)"}

# Los casos didácticos (la familia difícil salvo la distribución).
BOOTSTRAP = {"familia": "dificil", "estrategia": "fuerza bruta"}     # el primer paso: n = 6 a 8
SIGNOS = [("fuerza bruta", "programación dinámica"), ("backtracking", "Karmarkar-Karp")]
SIGNOS_N = 6
DISTRIBUCION = {"familia": "facil", "estrategia": "backtracking", "n": 15}


# ------------------------------------------------------------------ utilidades

def _leer(ruta):
    """Las filas de un CSV como dict, o None si no existe."""
    ruta = Path(ruta)
    if not ruta.exists():
        return None
    with ruta.open(newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def _coma(valor, cifras=None):
    """Un número con coma decimal: 3,805 · 0,5 · 12."""
    texto = f"{valor:g}" if cifras is None else f"{valor:.{cifras}f}"
    return texto.replace(".", ",")


def _cientifico(valor):
    """3,4·10⁷ en mathtext."""
    k = math.floor(math.log10(valor))
    return f"${_coma(round(valor / 10 ** k, 1)).replace(',', '{,}')}\\cdot 10^{{{k}}}$"


def _destino(carpeta, destino):
    destino = Path(destino) if destino is not None else Path(carpeta) / "graficas"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def _eje_n(eje, tamanos, margen_derecho=0.05, etiqueta=True):
    """El eje x de n con el criterio de graficas.py: log si n va de 5 a 100."""
    if tamanos[-1] / max(tamanos[0], 1) > 8:
        eje.set_xscale("log")
        eje.set_xlim(tamanos[0] / 1.2, tamanos[-1] * (1.2 + 3 * margen_derecho))
        texto = "n (escala log)"
    else:
        paso = max(tamanos[-1] - tamanos[0], 1)
        eje.set_xlim(tamanos[0] - 0.05 * paso, tamanos[-1] + margen_derecho * paso)
        texto = "n"
    eje.xaxis.set_minor_locator(NullLocator())
    eje.set_xticks(tamanos, [str(n) for n in tamanos])
    if etiqueta:
        eje.set_xlabel(texto)
    eje.grid(axis="x", which="major")
    eje.set_axisbelow(True)


def _linea(eje, xs, ys, nombre, estrategias=ORDEN, hueca=False, **otros):
    e = graficas.estilo(nombre, estrategias)
    opciones = dict(color=e["color"], marker=e["marcador"], markersize=4.5,
                    markeredgecolor=graficas.FONDO, markeredgewidth=0.8, linewidth=1.5,
                    solid_joinstyle="round", zorder=3)
    if hueca:
        opciones.update(markerfacecolor=graficas.FONDO, markeredgecolor=e["color"],
                        markeredgewidth=0.9)
    opciones.update(otros)
    return eje.plot(xs, ys, **opciones)


def _muestra(nombre, estrategias=ORDEN):
    e = graficas.estilo(nombre, estrategias)
    return Line2D([], [], color=e["color"], marker=e["marcador"], markersize=4.5,
                  markeredgecolor=graficas.FONDO, linewidth=1.5, label=nombre)


def _bytes(valor, _posicion=None):
    """Marca del eje de memoria, solo en potencias de 10: 1 KB · 10 KB · 1 MB."""
    if valor <= 0:
        return ""
    k = round(math.log10(valor))
    if not math.isclose(valor, 10.0 ** k, rel_tol=1e-6):
        return ""
    for unidad, escala in (("GB", 9), ("MB", 6), ("KB", 3), ("B", 0)):
        if k >= escala:
            return f"{10 ** (k - escala)} {unidad}"
    return ""


def _porcentaje_log(valor, _posicion=None):
    """Marca del eje en porcentaje, en potencias de 10: 0,1 % · 1 % · 10 % · 100 %."""
    texto = graficas._ms(valor)
    return f"{texto} %" if texto else ""


def _tiempos_por_grupo(filas):
    tiempos = defaultdict(list)
    for f in filas:
        tiempos[(f["estrategia"], f["n"])].append(f["tiempo_ms"])
    return tiempos


# ------------------------------------------------------------ 1. contraste

def figura_contraste(carpeta, destino=None):
    """
    Cuatro paneles, uno por estrategia: para cada paso de n a n', el factor medido (la
    razón de medianas, con su IC 95 % de contraste.csv) y el que predice f(n) (raya
    gris). Si la raya cae dentro del intervalo, lo medido coincide con lo teórico.
    Las estrategias cuya fórmula predice más de TOPE_TEORICO en un paso no llevan la
    raya, como en la tabla (contraste.sin_teorico).
    """
    filas = _leer(Path(carpeta) / "contraste.csv")
    if not filas:
        return None
    for f in filas:
        for c in ("razon_medida", "ic_bajo", "ic_alto", "razon_teorica"):
            f[c] = float(f[c])
    omitidas = modulo_contraste.sin_teorico(filas)
    estrategias = [e for e in ORDEN if any(f["estrategia"] == e for f in filas)]
    figura, ejes = plt.subplots(2, 2, figsize=(graficas.ANCHO, 4.5), layout="constrained")
    for eje, nombre in zip(ejes.flat, estrategias):
        propias = [f for f in filas if f["estrategia"] == nombre]
        xs = np.arange(len(propias))
        medida = np.array([f["razon_medida"] for f in propias])
        bajo = np.array([f["ic_bajo"] for f in propias])
        alto = np.array([f["ic_alto"] for f in propias])
        e = graficas.estilo(nombre, estrategias)
        eje.axhline(1, color=graficas.EJE, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
        if nombre not in omitidas:
            eje.plot(xs, [f["razon_teorica"] for f in propias], linestyle="none", marker="_",
                     markersize=13, markeredgewidth=1.8, color=graficas.TINTA_SUAVE, zorder=2)
        eje.errorbar(xs, medida, yerr=[medida - bajo, alto - medida], fmt=e["marcador"],
                     color=e["color"], markersize=4.5, markeredgecolor=graficas.FONDO,
                     markeredgewidth=0.7, elinewidth=1.1, capsize=2.5, capthick=1.1, zorder=3)
        eje.set_xticks(xs, [f["a_n"] for f in propias])
        valores = list(alto) + [1.0]
        if nombre not in omitidas:
            valores += [f["razon_teorica"] for f in propias]
        eje.set_ylim(0, max(valores) * 1.12)
        eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: _coma(round(v, 2))))
        eje.grid(axis="y", which="major")
        eje.set_axisbelow(True)
        eje.set_xlim(-0.6, len(propias) - 0.4)
        eje.set_title(nombre, loc="left", fontsize=8.5)
        if nombre in omitidas:
            maximo = max(f["razon_teorica"] for f in propias)
            eje.text(0.98, 0.95, f"$f(n)$ predice hasta ×{_cientifico(maximo)}:\nno se dibuja",
                     transform=eje.transAxes, ha="right", va="top", fontsize=7,
                     color=graficas.TINTA_SUAVE)
    for eje in ejes.flat[len(estrategias):]:
        eje.set_visible(False)
    for eje in ejes[:, 0]:
        eje.set_ylabel("veces que crece la mediana")
    for eje in ejes[-1, :]:
        eje.set_xlabel("n' (cada punto: del n anterior a n')")
    muestras = [Line2D([], [], color=graficas.TINTA, marker="o", markersize=4.5,
                       markeredgecolor=graficas.FONDO, linestyle="none",
                       label="medido, con su IC 95 % (bootstrap)"),
                Line2D([], [], color=graficas.TINTA_SUAVE, marker="_", markersize=13,
                       markeredgewidth=1.8, linestyle="none", label="predicho por $f(n)$"),
                Line2D([], [], color=graficas.EJE, linewidth=0.9, linestyle=(0, (4, 3)),
                       label="1: no crece")]
    figura.legend(handles=muestras, loc="outside upper left", ncols=3, handlelength=2,
                  columnspacing=1.6, handletextpad=0.5)
    return graficas._guardar(figura, _destino(carpeta, destino) / "contraste")[0]


# -------------------------------------------------------------- 2. parejas

def figura_parejas(carpeta, destino=None):
    """
    Un panel por pareja (A, B): el porcentaje de instancias en que A fue más lenta que
    B, por n. La raya del 50 % es «ninguna gana». Cada punto toma el color de la
    estrategia que fue más lenta en la mayoría de las instancias de ese n.
    """
    filas = _leer(Path(carpeta) / "significancia.csv")
    if not filas:
        return None
    parejas = []
    for f in filas:
        if (f["a"], f["b"]) not in parejas:
            parejas.append((f["a"], f["b"]))
    tamanos = sorted({int(f["n"]) for f in filas})
    columnas = 3 if len(parejas) > 4 else 2
    renglones = math.ceil(len(parejas) / columnas)
    figura, ejes = plt.subplots(renglones, columnas, figsize=(graficas.ANCHO, 1.75 * renglones + 0.7),
                                layout="constrained", sharex=True, sharey=True, squeeze=False)
    for eje, (a, b) in zip(ejes.flat, parejas):
        puntos = sorted((int(f["n"]), float(f["porcentaje_a_mas_lenta"]))
                        for f in filas if (f["a"], f["b"]) == (a, b))
        ns, ps = [p[0] for p in puntos], [p[1] for p in puntos]
        eje.axhline(50, color=graficas.EJE, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
        eje.plot(ns, ps, color=GRIS, linewidth=0.9, zorder=2)
        for n, p in puntos:
            if p == 50:
                color, marcador = GRIS, "o"
            else:
                lenta = a if p > 50 else b
                color = graficas.estilo(lenta, ORDEN)["color"]
                marcador = graficas.estilo(lenta, ORDEN)["marcador"]
            eje.plot([n], [p], marker=marcador, color=color, markersize=4.5,
                     markeredgecolor=graficas.FONDO, markeredgewidth=0.7, zorder=3)
        eje.set_title(f"{ABREVIADA.get(a, a)} más lenta que {ABREVIADA.get(b, b)}",
                      loc="left", fontsize=8)
        eje.set_ylim(-6, 106)
        eje.set_yticks([0, 50, 100], ["0 %", "50 %", "100 %"])
        eje.grid(axis="y", which="major")
        _eje_n(eje, tamanos, etiqueta=False)
        eje.tick_params(axis="x", labelsize=6.5)
    for eje in ejes.flat[len(parejas):]:
        eje.set_visible(False)
    for eje in ejes[:, 0]:
        eje.set_ylabel("% de instancias")
    for eje in ejes[-1, :]:
        eje.set_xlabel("n" if tamanos[-1] / max(tamanos[0], 1) <= 8 else "n (escala log)")
    presentes = [e for e in ORDEN if any(e in p for p in parejas)]
    puntos = [Line2D([], [], linestyle="none", color=graficas.estilo(e, ORDEN)["color"],
                     marker=graficas.estilo(e, ORDEN)["marcador"], markersize=5,
                     markeredgecolor=graficas.FONDO, label=e) for e in presentes]
    figura.legend(handles=puntos, loc="outside upper left",
                  ncols=len(presentes), handlelength=1.6, columnspacing=1.4,
                  handletextpad=0.4, title="color del punto: la que fue más lenta en la "
                  "mayoría de las instancias", title_fontsize=7.5, alignment="left")
    return graficas._guardar(figura, _destino(carpeta, destino) / "parejas")[0]


# -------------------------------------------------------------- 3. memoria

def figura_memoria(carpeta, destino=None):
    """La memoria pico contra n: mediana (línea) y máximo (punteada, hueca). Eje y log."""
    filas = _leer(Path(carpeta) / "recursos_resumen.csv")
    if not filas:
        return None
    estrategias = [e for e in ORDEN if any(f["estrategia"] == e for f in filas)]
    tamanos = sorted({int(f["n"]) for f in filas})
    figura, eje = plt.subplots(figsize=(MEDIO, 2.9), layout="constrained")
    for nombre in estrategias:
        puntos = sorted((int(f["n"]), float(f["mediana_memoria_bytes"]),
                         float(f["maximo_memoria_bytes"]))
                        for f in filas if f["estrategia"] == nombre)
        ns = [p[0] for p in puntos]
        _linea(eje, ns, [p[2] for p in puntos], nombre, estrategias, hueca=True,
               linestyle=(0, (1.2, 1.6)), linewidth=0.9, markersize=3, zorder=2)
        _linea(eje, ns, [p[1] for p in puntos], nombre, estrategias)
    eje.set_yscale("log")
    eje.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
    eje.yaxis.set_major_formatter(FuncFormatter(_bytes))
    eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
    eje.yaxis.set_minor_formatter(NullFormatter())
    eje.set_ylabel("memoria pico (escala log)")
    eje.grid(axis="y", which="major")
    _eje_n(eje, tamanos)
    eje.tick_params(axis="x", labelsize=7)
    # Dos columnas que se llenan hacia abajo: la ancha («programación dinámica») va en
    # la segunda, para que la leyenda quepa en media página.
    mediana = Line2D([], [], color=graficas.TINTA, linewidth=1.5, label="mediana")
    maximo = Line2D([], [], color=graficas.TINTA, linewidth=0.9, linestyle=(0, (1.2, 1.6)),
                    label="máximo")
    primera = [e for e in ("fuerza bruta", "backtracking") if e in estrategias]
    segunda = [e for e in estrategias if e not in primera]
    muestras = ([_muestra(e, estrategias) for e in primera] + [mediana]
                + [_muestra(e, estrategias) for e in segunda] + [maximo])
    eje.legend(handles=muestras, loc="lower left", bbox_to_anchor=(0, 1.02), ncols=2,
               borderaxespad=0, handlelength=2, columnspacing=1.2, handletextpad=0.4,
               fontsize=7.5)
    return graficas._guardar(figura, _destino(carpeta, destino) / "memoria")[0]


# ------------------------------------------------------------ 4. lenguajes

def figura_lenguajes(carpeta, destino=None):
    """La mediana del tiempo en Python (continua) y en C (discontinua, hueca), por estrategia."""
    filas = _leer(Path(carpeta) / "lenguajes.csv")
    if not filas:
        return None
    estrategias = [e for e in ORDEN if any(f["estrategia"] == e for f in filas)]
    tamanos = sorted({int(f["n"]) for f in filas})
    figura, eje = plt.subplots(figsize=(graficas.ANCHO, 3.4), layout="constrained")
    for nombre in estrategias:
        puntos = sorted((int(f["n"]), float(f["mediana_python_ms"]), float(f["mediana_c_ms"]))
                        for f in filas if f["estrategia"] == nombre)
        ns = [p[0] for p in puntos]
        _linea(eje, ns, [p[1] for p in puntos], nombre, estrategias)
        _linea(eje, ns, [p[2] for p in puntos], nombre, estrategias, hueca=True,
               linestyle=(0, (4, 2.5)), linewidth=1.3)
    graficas._eje_tiempo_log(eje, "mediana del tiempo (ms, escala log)")
    _eje_n(eje, tamanos)
    muestras = [_muestra(e, estrategias) for e in estrategias]
    muestras += [Line2D([], [], color=graficas.TINTA, linewidth=1.5, label="Python"),
                 Line2D([], [], color=graficas.TINTA, linewidth=1.3, linestyle=(0, (4, 2.5)),
                        marker="o", markersize=4, markerfacecolor=graficas.FONDO, label="C")]
    eje.legend(handles=muestras, loc="lower left", bbox_to_anchor=(0, 1.02), ncols=4,
               borderaxespad=0, handlelength=2.2, columnspacing=1.2, handletextpad=0.4)
    return graficas._guardar(figura, _destino(carpeta, destino) / "lenguajes")[0]


# ------------------------------------------------------------- 5. aciertos

def figura_aciertos(raiz, destino=None):
    """
    De las instancias que tienen partición, en qué porcentaje Karmarkar-Karp la halló,
    contra n, con las dos familias en el mismo eje (x log: n va de 5 a 100).
    """
    raiz = Path(raiz)
    datos = {f: _leer(raiz / f / "aciertos.csv") for f in ("dificil", "facil")}
    if not all(datos.values()):
        return None
    color = graficas.estilo("Karmarkar-Karp", ORDEN)["color"]
    marcador = graficas.estilo("Karmarkar-Karp", ORDEN)["marcador"]
    figura, eje = plt.subplots(figsize=(MEDIO, 2.7), layout="constrained")
    todos = []
    for familia, hueca in (("dificil", False), ("facil", True)):
        puntos = [(int(f["n"]), float(f["porcentaje_aciertos"]), int(f["con_particion"]))
                  for f in datos[familia] if f["porcentaje_aciertos"] != ""]
        ns = [p[0] for p in puntos]
        todos += ns
        opciones = dict(color=color, marker=marcador, markersize=4.5, linewidth=1.5,
                        markeredgewidth=0.8, zorder=3,
                        label=f"familia {NOMBRE_FAMILIA[familia]}")
        if hueca:
            opciones.update(markerfacecolor=graficas.FONDO, markeredgecolor=color,
                            linestyle=(0, (4, 2.5)), linewidth=1.3)
        else:
            opciones.update(markeredgecolor=graficas.FONDO)
        eje.plot(ns, [p[1] for p in puntos], **opciones)
        pocas = [p for p in puntos if p[2] < 30]
        for n, porcentaje, con in pocas:
            eje.annotate(f"solo {con} con partición", (n, porcentaje), xytext=(2, 7),
                         textcoords="offset points", ha="left", va="bottom", fontsize=6.5,
                         color=graficas.TINTA_SUAVE)
    eje.set_xscale("log")
    marcas = [5, 10, 15, 20, 25, 50, 100]
    eje.xaxis.set_major_locator(FixedLocator(marcas))
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}"))
    eje.xaxis.set_minor_locator(NullLocator())
    eje.set_xlim(min(todos) / 1.12, max(todos) * 1.12)
    eje.set_xlabel("n (escala log)")
    eje.set_ylim(-4, 104)
    eje.set_yticks([0, 25, 50, 75, 100], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    eje.set_ylabel("halló la partición\n(de las que la tienen)")
    eje.grid(axis="both", which="major")
    eje.set_axisbelow(True)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncols=1, borderaxespad=0,
               handlelength=2.6, handletextpad=0.5, fontsize=7.5)
    return graficas._guardar(figura, _destino(raiz / "dificil", destino) / "aciertos")[0]


# ---------------------------------------------------------------- 6. ruido

def figura_ruido(raiz, destino=None):
    """
    El coeficiente de variación contra n, un panel por familia: entre repeticiones de
    la misma instancia (línea continua) y entre instancias distintas (punteada, hueca).
    """
    raiz = Path(raiz)
    datos = {f: _leer(raiz / f / "ruido_resumen.csv") for f in ("dificil", "facil")}
    datos = {f: d for f, d in datos.items() if d}
    if not datos:
        return None
    figura, ejes = plt.subplots(1, len(datos), figsize=(graficas.ANCHO, 3.0),
                                layout="constrained", sharey=True, squeeze=False)
    valores = []
    for eje, (familia, filas) in zip(ejes[0], datos.items()):
        estrategias = [e for e in ORDEN if any(f["estrategia"] == e for f in filas)]
        tamanos = sorted({int(f["n"]) for f in filas})
        for nombre in estrategias:
            puntos = sorted((int(f["n"]), 100 * float(f["cv_repeticiones"]),
                             100 * float(f["cv_instancias"]))
                            for f in filas if f["estrategia"] == nombre)
            ns = [p[0] for p in puntos]
            _linea(eje, ns, [p[2] for p in puntos], nombre, estrategias, hueca=True,
                   linestyle=(0, (1.2, 1.6)), linewidth=0.9, markersize=3, zorder=2)
            _linea(eje, ns, [p[1] for p in puntos], nombre, estrategias)
            valores += [p[1] for p in puntos] + [p[2] for p in puntos]
        _eje_n(eje, tamanos)
        eje.tick_params(axis="x", labelsize=7)
        eje.set_title(f"familia {NOMBRE_FAMILIA[familia]}", loc="left", fontsize=8.5)
    eje = ejes[0][0]
    eje.set_yscale("log")
    eje.set_ylim(min(10 ** math.floor(math.log10(min(valores))), min(valores) / 1.5),
                 max(valores) * 1.5)
    eje.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
    eje.yaxis.set_major_formatter(FuncFormatter(_porcentaje_log))
    eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
    eje.yaxis.set_minor_formatter(NullFormatter())
    eje.set_ylabel("coeficiente de variación\n(desviación ÷ media, escala log)")
    for e in ejes[0]:
        e.grid(axis="y", which="major")
    muestras = [_muestra(e) for e in ORDEN]
    muestras += [Line2D([], [], color=graficas.TINTA, linewidth=1.5,
                        label="entre repeticiones (mediana)"),
                 Line2D([], [], color=graficas.TINTA, linewidth=0.9, linestyle=(0, (1.2, 1.6)),
                        marker="o", markersize=3, markerfacecolor=graficas.FONDO,
                        label="entre instancias")]
    figura.legend(handles=muestras, loc="outside upper left", ncols=3, handlelength=2.2,
                  columnspacing=1.4, handletextpad=0.4)
    return graficas._guardar(figura, _destino(raiz / "dificil", destino) / "ruido")[0]


# ------------------------------------------------------------ 7. bootstrap

def razones_bootstrap(filas, estrategia, remuestreos=modulo_contraste.REMUESTREOS):
    """
    Las razones bootstrap del PRIMER paso de tamaño de `estrategia`, exactamente como
    las genera contraste.contrastar: un solo random.Random(SEMILLA) que recorre las
    estrategias en ORDEN y sus pasos de menor a mayor. Para no depender de que la
    estrategia sea la primera, se consumen antes los remuestreos de las que van delante.

    Retorna (de_n, a_n, razón observada, razones ordenadas, ic_bajo, ic_alto); el
    intervalo es el que da contraste.intervalo_razon (los mismos índices).
    """
    tiempos = _tiempos_por_grupo(filas)
    rng = random.Random(modulo_contraste.SEMILLA)
    for nombre in [e for e in modulo_contraste.ORDEN if any(k[0] == e for k in tiempos)]:
        tamanos = sorted(n for e, n in tiempos if e == nombre)
        for a, b in zip(tamanos, tamanos[1:]):
            ta, tb = tiempos[(nombre, a)], tiempos[(nombre, b)]
            razones = sorted(
                statistics.median(rng.choices(tb, k=len(tb)))
                / statistics.median(rng.choices(ta, k=len(ta)))
                for _ in range(remuestreos))
            if nombre == estrategia:
                observada = statistics.median(tb) / statistics.median(ta)
                return (a, b, observada, razones, razones[int(0.025 * remuestreos)],
                        razones[int(0.975 * remuestreos) - 1])
    raise ValueError(f"no hay dos tamaños de «{estrategia}»")


def figura_bootstrap(carpeta, destino=None, estrategia=BOOTSTRAP["estrategia"]):
    """El histograma de las razones bootstrap, con la observada y los percentiles 2,5 y 97,5."""
    ruta = Path(carpeta) / "tiempos.csv"
    if not ruta.exists():
        return None
    a, b, observada, razones, bajo, alto = razones_bootstrap(leer_tiempos(ruta), estrategia)
    color = graficas.estilo(estrategia, ORDEN)["color"]
    figura, eje = plt.subplots(figsize=(MEDIO, 2.7), layout="constrained")
    eje.axvspan(bajo, alto, ymax=0.8, color=color, alpha=0.08, linewidth=0, zorder=0)
    eje.hist(razones, bins=40, color=color + "8c", edgecolor=graficas.FONDO, linewidth=0.3,
             zorder=2)
    alto_eje = eje.get_ylim()[1]
    eje.set_ylim(0, alto_eje * 1.32)
    for x, texto, estilo_linea, ha in ((bajo, f"2,5 %\n{_coma(bajo, 3)}", (0, (3, 2)), "right"),
                                       (observada, f"observada\n{_coma(observada, 3)}", "-",
                                        "center"),
                                       (alto, f"97,5 %\n{_coma(alto, 3)}", (0, (3, 2)), "left")):
        eje.axvline(x, ymax=0.8, color=graficas.TINTA,
                    linewidth=1.1 if estilo_linea == "-" else 0.9, linestyle=estilo_linea,
                    zorder=3)
        desplazamiento = {"right": -2, "center": 0, "left": 2}[ha]
        eje.annotate(texto, (x, alto_eje * 1.3), xytext=(desplazamiento, 0),
                     textcoords="offset points", ha=ha, va="top", fontsize=7,
                     color=graficas.TINTA, linespacing=1.1)
    eje.set_xlabel(f"razón remuestreada, n = {b} entre n = {a}")
    eje.set_ylabel(f"remuestreos (de {len(razones)})")
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: _coma(round(v, 3))))
    eje.tick_params(axis="x", labelsize=7)
    eje.grid(axis="y", which="major")
    eje.set_axisbelow(True)
    return graficas._guardar(figura, _destino(carpeta, destino) / "bootstrap")[0]


# --------------------------------------------------------------- 8. signos

def conteo_signos(filas, a, b, n):
    """(veces que A fue más lenta, veces que B fue más lenta, empates, valor p) en ese n."""
    por_instancia = defaultdict(dict)
    for f in filas:
        if f["n"] == n and f["estrategia"] in (a, b):
            por_instancia[f["instancia"]][f["estrategia"]] = f["tiempo_ms"]
    diferencias = [t[a] - t[b] for t in por_instancia.values() if a in t and b in t]
    if not diferencias:
        return None
    mas = sum(d > 0 for d in diferencias)
    menos = sum(d < 0 for d in diferencias)
    return mas, menos, len(diferencias) - mas - menos, prueba_de_signos(diferencias)


def _binomial(total):
    """P(K = k) para K ~ Binomial(total, 1/2), k = 0..total, sin desbordar."""
    logs = [math.lgamma(total + 1) - math.lgamma(k + 1) - math.lgamma(total - k + 1)
            - total * math.log(2) for k in range(total + 1)]
    return np.exp(logs)


def figura_signos(carpeta, destino=None, casos=SIGNOS, n=SIGNOS_N):
    """
    Un panel por pareja: la distribución de K = «veces que A fue más lenta» si ninguna
    fuera más rápida (Binomial(N, 1/2), N = instancias sin empate), con el valor
    observado y su reflejo; las barras de las dos colas suman el valor p bilateral.
    """
    ruta = Path(carpeta) / "tiempos.csv"
    if not ruta.exists():
        return None
    filas = leer_tiempos(ruta)
    conteos = [(a, b, conteo_signos(filas, a, b, n)) for a, b in casos]
    conteos = [c for c in conteos if c[2] is not None]
    if not conteos:
        return None
    figura, ejes = plt.subplots(1, len(conteos), figsize=(graficas.ANCHO, 2.7),
                                layout="constrained", squeeze=False)
    for eje, (a, b, (mas, menos, empates, p)) in zip(ejes[0], conteos):
        total = mas + menos
        probabilidades = _binomial(total)
        media, desviacion = total / 2, math.sqrt(total) / 2
        izquierda, derecha = min(mas, menos), max(mas, menos)
        ancho = max(5 * desviacion, (derecha - media) + 1.5 * desviacion)
        desde, hasta = max(0, int(media - ancho)), min(total, int(media + ancho) + 1)
        ks = np.arange(desde, hasta + 1)
        en_cola = (ks <= izquierda) | (ks >= derecha)
        eje.axvspan(desde - 0.5, izquierda + 0.5, color=ACENTO, alpha=0.08, linewidth=0)
        eje.axvspan(derecha - 0.5, hasta + 0.5, color=ACENTO, alpha=0.08, linewidth=0)
        eje.bar(ks[~en_cola], probabilidades[ks[~en_cola]], width=1, color=GRIS + "99",
                linewidth=0, zorder=2)
        eje.bar(ks[en_cola], probabilidades[ks[en_cola]], width=1, color=ACENTO,
                linewidth=0, zorder=2)
        pico = probabilidades[int(media)]
        eje.set_ylim(0, pico * 1.75)
        abrev_a, abrev_b = ABREVIADA.get(a, a), ABREVIADA.get(b, b)
        # Cada rótulo va del lado de adentro de su línea, por encima de la campana; el del
        # reflejo, un renglón más abajo, para que los dos no choquen en el centro.
        for k, altura, texto in ((mas, 1.72, f"{mas}: {abrev_a} más lenta\n(observado)"),
                                 (menos, 1.42, f"{menos}: {abrev_b} más lenta\n(= N − {mas})")):
            ha = "left" if k == izquierda else "right"
            eje.axvline(k, color=graficas.TINTA, linewidth=1 if k == mas else 0.8,
                        linestyle="-" if k == mas else (0, (3, 2)), zorder=3)
            eje.annotate(texto, (k, pico * altura), xytext=(3 if ha == "left" else -3, 0),
                         textcoords="offset points", ha=ha, va="top", fontsize=7,
                         color=graficas.TINTA, linespacing=1.1)
        valor_p = (_coma(round(p, 4)) if p >= 1e-3
                   else _cientifico(p).replace("\\cdot", "\\!\\cdot\\!"))
        eje.set_xlim(desde - 0.5, hasta + 0.5)
        eje.set_title(f"{abrev_a} frente a {abrev_b}, n = {n}:  $N$ = {total},  $p$ = {valor_p}",
                      loc="left", fontsize=8.5)
        eje.set_xlabel(f"veces que {abrev_a} fue más lenta (de N; {empates} empates fuera)")
        eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: _coma(round(v, 3))))
        eje.grid(axis="y", which="major")
        eje.set_axisbelow(True)
    ejes[0][0].set_ylabel("probabilidad si ninguna\nes más rápida ($H_0$)")
    muestras = [Patch(color=GRIS + "99", label="Binomial(N, 1/2)"),
                Patch(color=ACENTO, label="colas: suman el valor p (bilateral)")]
    figura.legend(handles=muestras, loc="outside upper left", ncols=2, handlelength=1.2,
                  columnspacing=1.6, handletextpad=0.5)
    return graficas._guardar(figura, _destino(carpeta, destino) / "signos")[0]


# --------------------------------------------------------- 9. distribucion

def figura_distribucion(carpeta, destino=None, estrategia=DISTRIBUCION["estrategia"],
                        n=DISTRIBUCION["n"]):
    """El histograma del tiempo de una estrategia en un n (x log), con su mediana y su media."""
    ruta = Path(carpeta) / "tiempos.csv"
    if not ruta.exists():
        return None
    tiempos = _tiempos_por_grupo(leer_tiempos(ruta)).get((estrategia, n))
    if not tiempos:
        return None
    mediana, media = statistics.median(tiempos), statistics.fmean(tiempos)
    color = graficas.estilo(estrategia, ORDEN)["color"]
    figura, eje = plt.subplots(figsize=(MEDIO, 2.7), layout="constrained")
    bordes = np.geomspace(min(tiempos) / 1.01, max(tiempos) * 1.01, 45)
    eje.hist(tiempos, bins=bordes, color=color + "8c", edgecolor=graficas.FONDO,
             linewidth=0.3, zorder=2)
    eje.set_xscale("log")
    eje.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    eje.xaxis.set_major_formatter(FuncFormatter(graficas._ms))
    eje.xaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
    eje.xaxis.set_minor_formatter(NullFormatter())
    alto = eje.get_ylim()[1]
    eje.set_ylim(0, alto * 1.3)
    for x, texto, linea, ha in ((mediana, f"mediana\n{_coma(round(mediana, 4))} ms", "-", "right"),
                                (media, f"media\n{_coma(round(media, 4))} ms", (0, (3, 2)), "left")):
        eje.axvline(x, color=graficas.TINTA, linewidth=1.1 if linea == "-" else 1,
                    linestyle=linea, zorder=3)
        eje.annotate(texto, (x, alto * 1.28), xytext=(-3 if ha == "right" else 3, 0),
                     textcoords="offset points", ha=ha, va="top", fontsize=7,
                     color=graficas.TINTA, linespacing=1.1)
    maximo = max(tiempos)
    eje.annotate(f"máximo: {_coma(round(maximo, 3))} ms\n({_coma(round(maximo / mediana))} veces "
                 f"la mediana)", (maximo, 0), xytext=(0, 72), textcoords="offset points",
                 ha="right", va="bottom", fontsize=7, color=graficas.TINTA_SUAVE,
                 linespacing=1.1, arrowprops={"arrowstyle": "-", "color": graficas.TINTA_SUAVE,
                                              "linewidth": 0.6, "shrinkA": 0, "shrinkB": 2,
                                              "relpos": (1, 0)})
    eje.set_xlabel(f"tiempo de {estrategia}, n = {n} (ms, escala log)")
    eje.set_ylabel(f"instancias (de {len(tiempos)})")
    eje.grid(axis="y", which="major")
    eje.set_axisbelow(True)
    return graficas._guardar(figura, _destino(carpeta, destino) / "distribucion")[0]


# --------------------------------------------------------------- 10. sumas

MAXIMO = {"dificil": lambda n: 2 ** n, "facil": lambda n: 1000}


def sumas_por_tamano(carpeta):
    """
    {n: [S de cada instancia]}, de la columna S de error_relativo.csv (una fila por
    instancia: es la única estrategia aproximada).
    """
    filas = _leer(Path(carpeta) / "error_relativo.csv")
    if not filas:
        return None
    vistas = {}
    for f in filas:
        vistas[f["instancia"]] = (int(f["n"]), int(f["S"]))
    por_n = defaultdict(list)
    for n, s in vistas.values():
        por_n[n].append(s)
    return dict(sorted(por_n.items()))


def figura_sumas(raiz, destino=None):
    """
    S contra n en las dos familias (un panel cada una, y log): la mediana, de Q1 a Q3 y
    del mínimo al máximo, con la esperanza n·(M + 1)/2 de números uniformes de 1 a M.
    """
    raiz = Path(raiz)
    datos = {f: sumas_por_tamano(raiz / f) for f in ("dificil", "facil")}
    datos = {f: d for f, d in datos.items() if d}
    if not datos:
        return None
    figura, ejes = plt.subplots(1, len(datos), figsize=(graficas.ANCHO, 2.9),
                                layout="constrained", squeeze=False)
    for eje, (familia, por_n) in zip(ejes[0], datos.items()):
        ns = list(por_n)
        cuartiles = [statistics.quantiles(por_n[n], n=4) for n in ns]
        eje.fill_between(ns, [min(por_n[n]) for n in ns], [max(por_n[n]) for n in ns],
                         color=graficas.TINTA, alpha=0.07, linewidth=0, zorder=1)
        eje.fill_between(ns, [q[0] for q in cuartiles], [q[2] for q in cuartiles],
                         color=graficas.TINTA, alpha=0.2, linewidth=0, zorder=2)
        eje.plot(ns, [statistics.median(por_n[n]) for n in ns], color=graficas.TINTA,
                 marker="o", markersize=4, markeredgecolor=graficas.FONDO,
                 markeredgewidth=0.8, linewidth=1.5, zorder=4)
        esperanza = [n * (MAXIMO[familia](n) + 1) / 2 for n in ns]
        eje.plot(ns, esperanza, color=ACENTO, linewidth=1, linestyle=(0, (3, 3)), zorder=5)
        eje.set_yscale("log")
        eje.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
        eje.yaxis.set_major_formatter(FuncFormatter(recursos_potencia))
        eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
        eje.yaxis.set_minor_formatter(NullFormatter())
        eje.grid(axis="y", which="major")
        _eje_n(eje, ns)
        eje.tick_params(axis="x", labelsize=7)
        eje.set_title(f"familia {NOMBRE_FAMILIA[familia]}", loc="left", fontsize=8.5)
        # Lo que eso le cuesta a la programación dinámica, en el mayor n que corrió.
        n_pd = 16 if familia == "dificil" else ns[-1]
        if n_pd in por_n:
            casillas = statistics.median(n_pd * (s // 2 + 1) for s in por_n[n_pd])
            eje.text(0.03, 0.97, f"tabla de PD en n = {n_pd}:\n~{_cientifico(casillas)} casillas"
                     " (mediana)", transform=eje.transAxes, ha="left", va="top", fontsize=7,
                     color=graficas.TINTA_SUAVE, linespacing=1.2)
    ejes[0][0].set_ylabel("S, la suma de la instancia\n(escala log)")
    muestras = [Line2D([], [], color=graficas.TINTA, marker="o", markersize=4,
                       markeredgecolor=graficas.FONDO, linewidth=1.5, label="mediana"),
                Patch(color=graficas.TINTA, alpha=0.2, linewidth=0, label="de $Q_1$ a $Q_3$"),
                Patch(color=graficas.TINTA, alpha=0.07, linewidth=0, label="del mínimo al máximo"),
                Line2D([], [], color=ACENTO, linewidth=1, linestyle=(0, (4, 3)),
                       label="esperado: $n\\,(M + 1)/2$")]
    figura.legend(handles=muestras, loc="outside upper left", ncols=4, handlelength=2,
                  columnspacing=1.4, handletextpad=0.5)
    return graficas._guardar(figura, _destino(raiz / "dificil", destino) / "sumas")[0]


def recursos_potencia(valor, _posicion=None):
    """Marca del eje en potencias de 10: 10², 10³…; 1 y 10 como número."""
    if valor <= 0:
        return ""
    k = round(math.log10(valor))
    if not math.isclose(valor, 10.0 ** k, rel_tol=1e-6):
        return ""
    return {0: "1", 1: "10"}.get(k, f"$10^{{{k}}}$")


# ----------------------------------------------------------------- todo junto

POR_FAMILIA = [figura_contraste, figura_parejas, figura_memoria]
SOLO_EN = {"dificil": [figura_lenguajes, figura_bootstrap, figura_signos],
           "facil": [figura_distribucion]}
CONJUNTAS = [figura_aciertos, figura_ruido, figura_sumas]


def por_familia(carpeta, nombre):
    """Las figuras de una familia ya analizada. Retorna las rutas de los PDF escritos."""
    escritas = []
    for funcion in POR_FAMILIA + SOLO_EN.get(nombre, []):
        ruta = funcion(carpeta)
        if ruta is not None:
            escritas.append(ruta)
    return escritas


def conjuntas(raiz):
    """Las figuras que juntan las dos familias; se omiten si falta alguna."""
    escritas = []
    for funcion in CONJUNTAS:
        ruta = funcion(raiz)
        if ruta is not None:
            escritas.append(ruta)
    return escritas


def main(argv=None):
    parser = argparse.ArgumentParser(description="Figuras de datos del informe, desde los CSV.")
    parser.add_argument("--carpeta", default=str(CARPETA),
                        help="la que contiene dificil/ y facil/ (por defecto resultados/)")
    args = parser.parse_args(argv)
    raiz = Path(args.carpeta)
    escritas = []
    for nombre in ("dificil", "facil"):
        if (raiz / nombre).is_dir():
            escritas += por_familia(raiz / nombre, nombre)
    escritas += conjuntas(raiz)
    for ruta in escritas:
        print(f"Escrita {ruta} (y .png)")


if __name__ == "__main__":
    main()
