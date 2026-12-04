r"""
Contraste de los tiempos medidos con la complejidad teórica de cada estrategia.

    python -m proyecto.contraste resultados/dificil

Lee tiempos.csv de esa carpeta y escribe:

- contraste.csv y tabla_contraste.tex: para cada paso de un tamaño n al
  siguiente n', cuántas veces crece la mediana del tiempo (con su intervalo de
  confianza del 95 % por bootstrap) y cuántas veces crece la función de
  complejidad f(n) de esa estrategia.
- graficas/razon_teorica.pdf (y .png): la «prueba de la razón» (McGeoch, 2012):
  la mediana del tiempo dividida entre f(n), con valor 1 en el menor n. Si la
  curva queda plana, el tiempo crece como f; si baja, crece más despacio.

Las funciones f son las del análisis del informe:
- fuerza bruta: n·2^n
- programación dinámica: n·(S/2 + 1), las casillas de la tabla; como S cambia
  de una instancia a otra, se usa la mediana entre las instancias de ese
  tamaño, regeneradas desde la semilla que guarda el CSV
- backtracking: 2^n, su cota de peor caso
- Karmarkar-Karp: n·log2(n)

El intervalo: se remuestrean con reemplazo las instancias de cada tamaño
(REMUESTREOS veces, semilla fija), se recalcula la razón de medianas y se toman
los percentiles 2,5 y 97,5. Solo usa la biblioteca estándar.
"""

import argparse
import csv
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

from . import tablas
from .estadisticas import leer_tiempos
from .instancias import instancia_desde_semilla
from .medir import generador_con_maximo

REMUESTREOS = 2000
# Una cota que predice más de este factor en un solo paso no describe nada
# medible (la del backtracking en la familia fácil predice ×33 millones de
# n = 25 a 50): su columna teórica y su curva en la gráfica se omiten.
TOPE_TEORICO = 1000
SEMILLA = 20261201

ORDEN = ["fuerza bruta", "programación dinámica", "backtracking", "Karmarkar-Karp"]
NOMBRE_FORMULA = {
    "fuerza bruta": r"$n \cdot 2^n$",
    "programación dinámica": r"$n \cdot S$",
    "backtracking": r"cota $2^n$",
    "Karmarkar-Karp": r"$n \log n$",
}
# En la figura (mathtext de matplotlib, que no espacia \log como LaTeX).
FORMULA_FIGURA = {
    "fuerza bruta": r"$n \cdot 2^n$",
    "programación dinámica": r"$n \cdot S$",
    "backtracking": r"$2^n$",
    "Karmarkar-Karp": r"$n \cdot \log_2 n$",
}
COLUMNAS = ["estrategia", "de_n", "a_n", "razon_medida", "ic_bajo", "ic_alto", "razon_teorica"]


def _maximo_de(carpeta):
    """El máximo de cada número de la familia, tal como lo guardó tiempos.json."""
    import json
    datos = json.loads((Path(carpeta) / "tiempos.json").read_text(encoding="utf-8"))
    return datos["parametros"]["maximo"]


def casillas_por_tamano(filas, maximo):
    """
    Mediana de n·(S/2 + 1) entre las instancias de cada tamaño.

    Regenera cada instancia desde su semilla (una vez por instancia, no por
    estrategia) y suma sus números. La semilla se pasa a int aunque llegue
    como texto: random.Random("123") no genera lo mismo que random.Random(123).
    """
    generador = generador_con_maximo(maximo)
    vistas = {}
    for f in filas:
        if f["instancia"] not in vistas:
            instancia = instancia_desde_semilla(generador, f["n"], int(f["semilla"]))
            vistas[f["instancia"]] = (f["n"], f["n"] * (sum(instancia) // 2 + 1))
    por_n = defaultdict(list)
    for n, casillas in vistas.values():
        por_n[n].append(casillas)
    return {n: statistics.median(c) for n, c in por_n.items()}


def formula(estrategia, n, casillas):
    """f(n) de la estrategia, para dividir tiempos entre ella."""
    if estrategia == "fuerza bruta":
        return n * 2 ** n
    if estrategia == "programación dinámica":
        return casillas[n]
    if estrategia == "backtracking":
        return 2 ** n
    if estrategia == "Karmarkar-Karp":
        return n * math.log2(n)
    raise ValueError(f"sin fórmula para «{estrategia}»")


def intervalo_razon(a, b, rng, remuestreos=REMUESTREOS):
    """Percentiles 2,5 y 97,5 de mediana(b*)/mediana(a*), remuestreando a y b por separado."""
    razones = sorted(
        statistics.median(rng.choices(b, k=len(b))) / statistics.median(rng.choices(a, k=len(a)))
        for _ in range(remuestreos))
    return razones[int(0.025 * remuestreos)], razones[int(0.975 * remuestreos) - 1]


def contrastar(filas, maximo):
    """Una fila por estrategia y paso de tamaño: razón medida, su intervalo y la teórica."""
    tiempos = defaultdict(list)
    for f in filas:
        tiempos[(f["estrategia"], f["n"])].append(f["tiempo_ms"])
    casillas = casillas_por_tamano(filas, maximo)
    rng = random.Random(SEMILLA)
    resultado = []
    for estrategia in [e for e in ORDEN if any(k[0] == e for k in tiempos)]:
        tamanos = sorted(n for e, n in tiempos if e == estrategia)
        for a, b in zip(tamanos, tamanos[1:]):
            ta, tb = tiempos[(estrategia, a)], tiempos[(estrategia, b)]
            bajo, alto = intervalo_razon(ta, tb, rng)
            resultado.append({
                "estrategia": estrategia, "de_n": a, "a_n": b,
                "razon_medida": statistics.median(tb) / statistics.median(ta),
                "ic_bajo": bajo, "ic_alto": alto,
                "razon_teorica": formula(estrategia, b, casillas) / formula(estrategia, a, casillas),
            })
    return resultado, casillas


def sin_teorico(contraste):
    """Las estrategias cuya fórmula predice, en algún paso, más de TOPE_TEORICO."""
    return {c["estrategia"] for c in contraste if c["razon_teorica"] > TOPE_TEORICO}


def tabla_contraste(contraste):
    """Filas: pasos de n a n'. Columnas: por estrategia, medido [IC 95 %] y teórico."""
    estrategias = [e for e in ORDEN if any(c["estrategia"] == e for c in contraste)]
    omitidas = sin_teorico(contraste)
    ancho = {e: 2 if e in omitidas else 3 for e in estrategias}
    inicio, columna = {}, 2
    for e in estrategias:
        inicio[e] = columna
        columna += ancho[e]
    pasos = sorted({(c["de_n"], c["a_n"]) for c in contraste})
    por_clave = {(c["estrategia"], c["de_n"], c["a_n"]): c for c in contraste}
    lineas = [tablas.CIFRAS,
              r"\begin{tabular}{l" + "".join(" rl" if ancho[e] == 2 else " rlr" for e in estrategias) + "}",
              r"\toprule",
              " & " + " & ".join(rf"\multicolumn{{{ancho[e]}}}{{c}}{{{e}}}" for e in estrategias) + r" \\",
              "".join(rf"\cmidrule(lr){{{inicio[e]}-{inicio[e] + ancho[e] - 1}}}" for e in estrategias),
              r"de $n$ a $n'$ & " + " & ".join(
                  r"medido & \textcolor{gris}{\scriptsize IC 95\,\%}"
                  + ("" if e in omitidas else f" & {NOMBRE_FORMULA[e]}")
                  for e in estrategias) + r" \\",
              r"\midrule"]
    cuerpo = []
    for a, b in pasos:
        celdas = [f"{a} $\\to$ {b}"]
        for e in estrategias:
            c = por_clave.get((e, a, b))
            if c is None:
                celdas += [""] * ancho[e]
                continue
            celdas += [tablas.numero(c["razon_medida"], 3),
                       r"\textcolor{gris}{\scriptsize " + tablas.numero(c["ic_bajo"], 3) + "--"
                       + tablas.numero(c["ic_alto"], 3) + "}"]
            if e not in omitidas:
                celdas.append(tablas.numero(c["razon_teorica"], 3))
        cuerpo.append(celdas)
    columnas = [inicio[e] - 1 for e in estrategias] + [inicio[e] + 1 for e in estrategias
                                                         if e not in omitidas]
    lineas += tablas._cuerpo(cuerpo, columnas)
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def graficar_razon(filas, casillas, carpeta, omitidas=()):
    """La prueba de la razón: mediana(t)/f(n), igual a 1 en el menor n de cada estrategia.

    Las estrategias de `omitidas` (ver sin_teorico) no se dibujan."""
    from . import graficas                      # fija el estilo de matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter, NullLocator

    tiempos = defaultdict(list)
    for f in filas:
        tiempos[(f["estrategia"], f["n"])].append(f["tiempo_ms"])
    estrategias = [e for e in ORDEN if any(k[0] == e for k in tiempos) and e not in omitidas]
    tamanos = sorted({n for _, n in tiempos})
    figura, eje = plt.subplots(figsize=(graficas.ANCHO, 3.3), layout="constrained")
    eje.axhline(1, color=graficas.EJE, linewidth=1.1, linestyle=(0, (4, 3)), zorder=2)
    # La línea del 1 entra como obstáculo de las etiquetas (sin nombre: no se rotula).
    series = [("", [tamanos[0], tamanos[-1]], [1, 1])]
    for nombre in estrategias:
        ns = sorted(n for e, n in tiempos if e == nombre)
        razon = [statistics.median(tiempos[(nombre, n)]) / formula(nombre, n, casillas) for n in ns]
        valores = [r / razon[0] for r in razon]
        e = graficas.estilo(nombre, estrategias)
        eje.plot(ns, valores, color=e["color"], marker=e["marcador"], markersize=5,
                 markeredgecolor=graficas.FONDO, markeredgewidth=0.9, linewidth=1.6,
                 solid_joinstyle="round", label=f"{nombre} ÷ {FORMULA_FIGURA[nombre]}",
                 zorder=3)
        series.append((nombre, ns, valores))
    eje.set_yscale("log")
    todos = [v for _, _, vs in series for v in vs]
    marcas = [m for m in (0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10)
              if min(todos) / 1.5 <= m <= max(todos) * 1.5]
    eje.yaxis.set_major_locator(FixedLocator(marcas))
    eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}".replace(".", ",")))
    eje.yaxis.set_minor_locator(NullLocator())
    eje.yaxis.set_minor_formatter(NullFormatter())
    eje.set_ylim(min(todos) / 1.6, max(todos) * 1.6)
    eje.set_ylabel("tiempo ÷ f(n), relativo al menor n")
    if tamanos[-1] / max(tamanos[0], 1) > 8:
        eje.set_xscale("log")
        eje.minorticks_off()
        eje.yaxis.set_minor_locator(NullLocator())
        eje.set_xlabel("n (cuántos números tiene la instancia, escala log)")
        eje.set_xlim(tamanos[0] / 1.25, tamanos[-1] * 1.9)
    else:
        eje.set_xlabel("n (cuántos números tiene la instancia)")
        paso = tamanos[-1] - tamanos[0]
        eje.set_xlim(tamanos[0] - 0.05 * paso, tamanos[-1] + 0.2 * paso)
    eje.set_xticks(tamanos, [str(n) for n in tamanos])
    eje.grid(axis="y", which="major")
    eje.grid(axis="x", which="major")
    eje.set_axisbelow(True)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncols=2, borderaxespad=0,
               handlelength=2.2, columnspacing=1.4, handletextpad=0.5)
    graficas._etiquetar_finales(figura, eje, series)
    destino = Path(carpeta) / "graficas"
    destino.mkdir(parents=True, exist_ok=True)
    return graficas._guardar(figura, destino / "razon_teorica")[0]


def escribir(carpeta):
    carpeta = Path(carpeta)
    filas = leer_tiempos(carpeta / "tiempos.csv")
    contraste, casillas = contrastar(filas, _maximo_de(carpeta))
    with (carpeta / "contraste.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(contraste)
    (carpeta / "tabla_contraste.tex").write_text(tabla_contraste(contraste) + "\n", encoding="utf-8")
    grafica = graficar_razon(filas, casillas, carpeta, sin_teorico(contraste))
    return [carpeta / "contraste.csv", carpeta / "tabla_contraste.tex", grafica]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Contraste de los tiempos con la complejidad teórica.")
    parser.add_argument("carpeta", help="la carpeta de una familia, p. ej. resultados/dificil")
    args = parser.parse_args(argv)
    for ruta in escribir(args.carpeta):
        print(f"Escrita {ruta}")


if __name__ == "__main__":
    main()
