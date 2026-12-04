"""
Experimento complementario: memoria y operaciones básicas de cada estrategia.

    python -m proyecto.recursos                  # las dos familias
    python -m proyecto.recursos --familia facil  # una sola
    python -m proyecto.recursos --analizar       # solo el resumen y la tabla

No vuelve a medir tiempos ni toca tiempos.csv. Corre las estrategias sobre las
MISMAS instancias del experimento principal (las regenera con la semilla de
cada una y comprueba que coincida con la de tiempos.csv), con los mismos topes
de n, y deja en resultados/<familia>/:

- recursos.csv: una fila por estrategia e instancia, con
  · operaciones: la operación básica de cada estrategia, contada:
      fuerza bruta           subconjuntos revisados (cada uno se suma entero)
      programación dinámica  casillas de la tabla llenadas
      backtracking           llamadas a explorar, es decir, nodos del árbol
      Karmarkar-Karp         diferencias calculadas (n - 1)
  · memoria_bytes: el pico de memoria que la llamada reservó por encima de lo
    que ya estaba reservado antes (la instancia no cuenta), según tracemalloc.
- recursos.json: la máquina, las versiones y las definiciones de arriba.
- recursos_resumen.csv y tabla_recursos.tex: medianas y máximos por tamaño, y
  el tiempo por operación, que se obtiene uniendo cada fila con su tiempo de
  tiempos.csv (misma instancia, misma estrategia).
- graficas/operaciones.pdf (y .png): la mediana de operaciones de las exactas
  contra n, junto a los 2^n - 1 nodos del árbol completo.

Cómo se cuenta, sin cambiar el código de las estrategias:
- Fuerza bruta: se cambia por un momento el combinations que usa el módulo por
  uno que cuenta cada subconjunto que entrega.
- Backtracking: sys.setprofile avisa cada vez que Python entra a una función;
  se cuentan las entradas a explorar.
- Programación dinámica y Karmarkar-Karp: su número de operaciones no depende de los
  datos, así que se calcula: n·(S/2 + 1) casillas (0 si S es impar, porque
  retorna antes de crear la tabla) y n - 1 diferencias. Una prueba confirma la fórmula
  de la tabla contando con sys.settrace cuántas veces corre su línea interna.

Memoria y conteo van en pasadas separadas: el contador reserva memoria y
ensuciaría el pico. Ninguna de las dos se cronometra, así que se reparten las
instancias entre varios procesos sin afectar ninguna cifra.

Además, en la familia difícil la programación dinámica se corre sobre las 20
primeras instancias de n = 18 y n = 20 (fuera de su tope de tiempo), para
medir la memoria de la tabla que el informe estimaba en 0,9 GB con n = 20.
"""

import argparse
import csv
import gc
import json
import math
import statistics
import sys
import tracemalloc
import types
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from itertools import combinations
from pathlib import Path

import numpy as np

from . import tablas
from .estrategias import ESTRATEGIAS, backtracking, fuerza_bruta
from .experimento import CARPETA, FAMILIAS
from .instancias import generar_lote, instancia_desde_semilla
from .medir import con_topes, datos_maquina, generador_con_maximo

COLUMNAS = ["instancia", "n", "semilla", "estrategia", "operaciones", "memoria_bytes"]

OPERACION = {
    "fuerza bruta": "subconjuntos revisados",
    "programación dinámica": "casillas de la tabla llenadas",
    "backtracking": "llamadas a explorar (nodos del árbol)",
    "Karmarkar-Karp": "diferencias calculadas",
}

# Instancias extra (fuera del tope de tiempo), solo para memoria y operaciones:
# familia -> estrategia -> {n: cuántas de las primeras instancias de ese tamaño}.
EXTRA = {"dificil": {"programación dinámica": {18: 20, 20: 20}}}
PROCESOS_EXTRA = 3        # la tabla de n = 20 ocupa cerca de 1 GB por proceso

# El código de la función interna explorar, para reconocerla en sys.setprofile.
_EXPLORAR = next(c for c in backtracking.resolver.__code__.co_consts
                 if isinstance(c, types.CodeType) and c.co_name == "explorar")


# ---------------------------------------------------------------------------
# Contar operaciones
# ---------------------------------------------------------------------------

def _contar_subconjuntos(instancia):
    """Subconjuntos que revisa la fuerza bruta antes de responder."""
    cuenta = 0

    def combinations_contando(posiciones, k):
        nonlocal cuenta
        for subconjunto in combinations(posiciones, k):
            cuenta += 1
            yield subconjunto

    original = fuerza_bruta.combinations
    fuerza_bruta.combinations = combinations_contando
    try:
        fuerza_bruta.resolver(instancia)
    finally:
        fuerza_bruta.combinations = original
    return cuenta


def _contar_nodos(instancia):
    """Llamadas a explorar (nodos del árbol) que hace el backtracking."""
    cuenta = 0

    def perfil(marco, evento, _argumento):
        nonlocal cuenta
        if evento == "call" and marco.f_code is _EXPLORAR:
            cuenta += 1

    anterior = sys.getprofile()
    sys.setprofile(perfil)
    try:
        backtracking.resolver(instancia)
    finally:
        sys.setprofile(anterior)
    return cuenta


def casillas_tabla(instancia):
    """Casillas que llena la programación dinámica: n·(S/2 + 1), o 0 si S es impar."""
    total = sum(instancia)
    return 0 if total % 2 else len(instancia) * (total // 2 + 1)


def contar_operaciones(nombre, instancia):
    """
    Cuántas operaciones básicas hace una estrategia sobre una instancia.

    Parámetros:
    nombre (str): el nombre de la estrategia en el registro.
    instancia (tuple[int]): los números.

    Retorna:
    int: la cuenta (ver OPERACION para qué se cuenta en cada una).
    """
    if nombre == "fuerza bruta":
        return _contar_subconjuntos(instancia)
    if nombre == "backtracking":
        return _contar_nodos(instancia)
    if nombre == "programación dinámica":
        return casillas_tabla(instancia)
    if nombre == "Karmarkar-Karp":
        return max(len(instancia) - 1, 0)
    raise ValueError(f"no se sabe contar las operaciones de «{nombre}»")


# ---------------------------------------------------------------------------
# Medir memoria
# ---------------------------------------------------------------------------

def medir_memoria(resolver, instancia):
    """
    Pico de memoria, en bytes, que reserva resolver(instancia).

    Se cuenta lo reservado por encima de lo que ya existía al llamar (la
    instancia no entra), con el recolector de basura apagado, como en la
    medición de tiempos. tracemalloc ve toda reserva hecha por el intérprete,
    incluidos los marcos de la recursión.
    """
    gc.collect()
    gc_estaba_activo = gc.isenabled()
    tracemalloc.start()
    try:
        antes = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        gc.disable()
        resolver(instancia)
        pico = tracemalloc.get_traced_memory()[1]
    finally:
        if gc_estaba_activo:
            gc.enable()
        tracemalloc.stop()
    return pico - antes


# ---------------------------------------------------------------------------
# Correr una familia
# ---------------------------------------------------------------------------

def _una_instancia(trabajo):
    """Memoria y operaciones de las estrategias pedidas sobre una instancia."""
    maximo, ident, n, semilla, nombres = trabajo
    instancia = instancia_desde_semilla(generador_con_maximo(maximo), n, semilla)
    por_nombre = {e.nombre: e for e in ESTRATEGIAS}
    filas = []
    for nombre in nombres:
        memoria = medir_memoria(por_nombre[nombre].resolver, instancia)
        operaciones = contar_operaciones(nombre, instancia)
        filas.append([ident, n, semilla, nombre, operaciones, memoria])
    return filas


def _semillas_medidas(carpeta):
    """instancia -> semilla, tal como quedó en tiempos.csv."""
    with (carpeta / "tiempos.csv").open(newline="", encoding="utf-8") as archivo:
        return {int(f["instancia"]): int(f["semilla"]) for f in csv.DictReader(archivo)}


def trabajos(nombre_familia):
    """
    Lo que hay que correr en una familia: (maximo, id, n, semilla, estrategias).

    Regenera el lote del experimento principal y falla si alguna semilla no
    coincide con la de tiempos.csv: así se sabe que son las mismas instancias.
    """
    familia = FAMILIAS[nombre_familia]
    carpeta = CARPETA / nombre_familia
    medidas = _semillas_medidas(carpeta)
    estrategias = con_topes(ESTRATEGIAS, familia["topes"])
    extra = EXTRA.get(nombre_familia, {})
    vistas = defaultdict(int)
    normales, adicionales = [], []
    lote = generar_lote(generador_con_maximo(familia["maximo"]), familia["tamanos"],
                        familia["por_tamano"], familia["semilla"])
    for ident, n, semilla, _instancia in lote:
        if medidas.get(ident) != semilla:
            raise RuntimeError(f"la instancia {ident} no coincide con la de tiempos.csv")
        nombres = [e.nombre for e in estrategias if e.n_max is None or n <= e.n_max]
        normales.append((familia["maximo"], ident, n, semilla, nombres))
        vistas[n] += 1
        de_mas = [nombre for nombre, tamanos in extra.items()
                  if nombre not in nombres and vistas[n] <= tamanos.get(n, 0)]
        if de_mas:
            adicionales.append((familia["maximo"], ident, n, semilla, de_mas))
    return normales, adicionales


def correr(nombre_familia, procesos=None, avisar=print):
    """Mide memoria y operaciones de una familia y escribe recursos.csv y .json."""
    carpeta = CARPETA / nombre_familia
    normales, adicionales = trabajos(nombre_familia)
    inicio = datetime.now()
    filas = []
    with ProcessPoolExecutor(max_workers=procesos) as grupo:
        for i, resultado in enumerate(grupo.map(_una_instancia, normales, chunksize=8)):
            filas += resultado
            if (i + 1) % 1000 == 0:
                avisar(f"{datetime.now():%H:%M:%S}  {i + 1} instancias")
    if adicionales:
        avisar(f"{datetime.now():%H:%M:%S}  {len(adicionales)} instancias extra")
        with ProcessPoolExecutor(max_workers=PROCESOS_EXTRA) as grupo:
            for resultado in grupo.map(_una_instancia, adicionales):
                filas += resultado

    orden = [e.nombre for e in ESTRATEGIAS]
    filas.sort(key=lambda f: (f[0], orden.index(f[3])))
    with (carpeta / "recursos.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        escritor.writerows(filas)

    metadatos = {
        "inicio": inicio.isoformat(timespec="seconds"),
        "fin": datetime.now().isoformat(timespec="seconds"),
        "maquina": datos_maquina(),
        "instrumentos": {
            "memoria": "tracemalloc: pico reservado durante la llamada menos lo reservado "
                       "al empezarla, con el recolector de basura apagado",
            "operaciones": OPERACION,
        },
        "instancias": "las del experimento principal (mismas semillas y topes que tiempos.csv)",
        "extra": {e: {str(n): k for n, k in t.items()}
                  for e, t in EXTRA.get(nombre_familia, {}).items()},
        "filas": len(filas),
    }
    (carpeta / "recursos.json").write_text(
        json.dumps(metadatos, ensure_ascii=False, indent=2), encoding="utf-8")
    return carpeta / "recursos.csv"


# ---------------------------------------------------------------------------
# Resumen y tabla
# ---------------------------------------------------------------------------

COLUMNAS_RESUMEN = ["estrategia", "n", "instancias", "mediana_operaciones", "maximo_operaciones",
                    "mediana_memoria_bytes", "maximo_memoria_bytes", "mediana_us_por_operacion",
                    "spearman_tiempo_operaciones"]


def _rangos(valores):
    """Rangos 1..m, con el promedio para los empates."""
    orden = sorted(range(len(valores)), key=lambda i: valores[i])
    rangos = [0.0] * len(valores)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and valores[orden[j + 1]] == valores[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            rangos[orden[k]] = (i + j) / 2 + 1
        i = j + 1
    return rangos


def spearman(x, y):
    """Correlación de Spearman: la de Pearson sobre los rangos. None si alguna no varía."""
    rx, ry = _rangos(x), _rangos(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def resumir(carpeta):
    """
    Medianas y máximos por estrategia y tamaño, y el tiempo por operación.

    El tiempo por operación es la mediana, entre las instancias, de
    tiempo_ms · 1000 / operaciones, con el tiempo de tiempos.csv de esa misma
    instancia y estrategia. Queda vacío donde no hay tiempo medido (las
    instancias extra) o donde alguna instancia tiene 0 operaciones. La
    correlación de Spearman entre tiempo y operaciones dice cuánto del orden de
    los tiempos explican las operaciones contadas (vacía si no varían).
    """
    carpeta = Path(carpeta)
    with (carpeta / "tiempos.csv").open(newline="", encoding="utf-8") as archivo:
        tiempos = {(f["instancia"], f["estrategia"]): float(f["tiempo_ms"])
                   for f in csv.DictReader(archivo)}
    grupos = defaultdict(list)
    with (carpeta / "recursos.csv").open(newline="", encoding="utf-8") as archivo:
        for f in csv.DictReader(archivo):
            grupos[(f["estrategia"], int(f["n"]))].append(f)

    orden = [e.nombre for e in ESTRATEGIAS]
    resumen = []
    for (estrategia, n), filas in sorted(grupos.items(), key=lambda g: (orden.index(g[0][0]), g[0][1])):
        operaciones = [int(f["operaciones"]) for f in filas]
        memoria = [int(f["memoria_bytes"]) for f in filas]
        por_operacion = [tiempos[(f["instancia"], estrategia)] * 1000 / int(f["operaciones"])
                         for f in filas
                         if (f["instancia"], estrategia) in tiempos and int(f["operaciones"]) > 0]
        pares = [(tiempos[(f["instancia"], estrategia)], int(f["operaciones"])) for f in filas
                 if (f["instancia"], estrategia) in tiempos]
        rho = spearman([t for t, _ in pares], [o for _, o in pares]) if len(pares) > 2 else None
        resumen.append({
            "estrategia": estrategia, "n": n, "instancias": len(filas),
            "mediana_operaciones": statistics.median(operaciones),
            "maximo_operaciones": max(operaciones),
            "mediana_memoria_bytes": statistics.median(memoria),
            "maximo_memoria_bytes": max(memoria),
            "mediana_us_por_operacion": (statistics.median(por_operacion)
                                         if len(por_operacion) == len(filas) else ""),
            "spearman_tiempo_operaciones": "" if rho is None else rho,
        })
    with (carpeta / "recursos_resumen.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_RESUMEN)
        escritor.writeheader()
        escritor.writerows(resumen)
    return resumen


def _memoria(bytes_):
    """Bytes en la unidad que se lea mejor: 1,23 KB, 45,6 MB, 1,05 GB (potencias de 1000)."""
    bytes_ = float(bytes_)
    for unidad, escala in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if bytes_ >= escala:
            return f"{tablas.numero(bytes_ / escala, 3)}\\,{unidad}"
    return f"{tablas.numero(bytes_, 3)}\\,B"


def tabla_recursos(resumen):
    """La tabla del informe: operaciones, memoria y tiempo por operación."""
    lineas = [tablas.CIFRAS, r"\begin{tabular}{rl r rr rr r}", r"\toprule",
              r"$n$ & estrategia & instancias & \multicolumn{2}{c}{operaciones} & "
              r"\multicolumn{2}{c}{memoria (pico)} & µs por \\",
              r"\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
              r" & & & mediana & máximo & mediana & máximo & operación \\", r"\midrule"]
    orden = [e.nombre for e in ESTRATEGIAS]
    cuerpo = []
    anterior = None
    for f in sorted(resumen, key=lambda f: (int(f["n"]), orden.index(f["estrategia"]))):
        n = int(f["n"])
        if anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([
            str(n) if n != anterior else "", f["estrategia"], str(f["instancias"]),
            tablas.numero(f["mediana_operaciones"]), tablas.numero(f["maximo_operaciones"]),
            _memoria(f["mediana_memoria_bytes"]), _memoria(f["maximo_memoria_bytes"]),
            tablas.numero(f["mediana_us_por_operacion"], 2) if f["mediana_us_por_operacion"] != "" else "",
        ])
        anterior = n
    # La memoria mezcla unidades: va sin alinear por la coma.
    lineas += tablas._cuerpo(cuerpo, [2, 3, 4, 7])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def _potencia_de_diez(valor, _posicion=None):
    """Marca del eje de operaciones: 10, 10², 10³… solo en las potencias exactas."""
    if valor <= 0:
        return ""
    k = round(math.log10(valor))
    return f"$10^{{{k}}}$" if math.isclose(valor, 10.0 ** k, rel_tol=1e-6) and k > 1 else (
        "10" if k == 1 and math.isclose(valor, 10) else "")


def graficar_operaciones(resumen, carpeta):
    """
    Mediana de las operaciones de las tres exactas contra n, en escala log, con
    los 2^n - 1 nodos del árbol completo del backtracking como referencia en gris.

    Retorna la ruta del PDF (escribe también el PNG) en <carpeta>/graficas/.
    """
    from . import graficas                      # fija el estilo de matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    exactas = [e.nombre for e in ESTRATEGIAS if e.exacta]
    figura, eje = plt.subplots(figsize=(graficas.ANCHO, 3.3), layout="constrained")
    series = []
    tamanos = sorted({int(f["n"]) for f in resumen})
    # La referencia solo donde no aplasta la escala: hasta 100 veces la mayor cuenta medida
    # (en la familia fácil, 2^100 no describe nada y dejaría las curvas en una franja).
    mayor = max(float(f["mediana_operaciones"]) for f in resumen)
    referencia = [n for n in tamanos if 2.0 ** n - 1 <= 100 * mayor]
    eje.plot(referencia, [2.0 ** n - 1 for n in referencia], color=graficas.EJE, linewidth=1.3,
             linestyle=(0, (4, 3)), zorder=2, label="árbol completo, $2^n - 1$")
    series.append(("$2^n - 1$", referencia, [2.0 ** n - 1 for n in referencia]))
    for nombre in exactas:
        puntos = sorted((int(f["n"]), float(f["mediana_operaciones"]))
                        for f in resumen if f["estrategia"] == nombre)
        if not puntos:
            continue
        e = graficas.estilo(nombre, exactas)
        ns, medianas = [p[0] for p in puntos], [p[1] for p in puntos]
        eje.plot(ns, medianas, color=e["color"], marker=e["marcador"], markersize=5,
                 markeredgecolor=graficas.FONDO, markeredgewidth=0.9, linewidth=1.6,
                 solid_joinstyle="round", label=f"{nombre}: {OPERACION[nombre].split(' (')[0]}",
                 zorder=3)
        series.append((nombre, ns, medianas))
    eje.set_yscale("log")
    eje.yaxis.set_major_locator(LogLocator(base=10, numticks=15))
    eje.yaxis.set_major_formatter(FuncFormatter(_potencia_de_diez))
    eje.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=15))
    eje.yaxis.set_minor_formatter(NullFormatter())
    eje.set_ylabel("mediana de operaciones (escala log)")
    eje.set_xlabel("n (cuántos números tiene la instancia)")
    eje.set_xticks(tamanos, [str(n) for n in tamanos])
    eje.grid(axis="y", which="major")
    eje.grid(axis="x", which="major")
    eje.set_axisbelow(True)
    paso = tamanos[-1] - tamanos[0]
    eje.set_xlim(tamanos[0] - 0.05 * paso, tamanos[-1] + 0.2 * paso)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncols=2, borderaxespad=0,
               handlelength=2.2, columnspacing=1.6, handletextpad=0.5)
    graficas._etiquetar_finales(figura, eje, series)
    destino = Path(carpeta) / "graficas"
    destino.mkdir(parents=True, exist_ok=True)
    return graficas._guardar(figura, destino / "operaciones")[0]


def analizar(nombre_familia):
    carpeta = CARPETA / nombre_familia
    resumen = resumir(carpeta)
    (carpeta / "tabla_recursos.tex").write_text(tabla_recursos(resumen) + "\n", encoding="utf-8")
    grafica = graficar_operaciones(resumen, carpeta)
    print(f"Escritos {carpeta / 'recursos_resumen.csv'}, {carpeta / 'tabla_recursos.tex'} y {grafica}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Memoria y operaciones básicas de cada estrategia.")
    parser.add_argument("--analizar", action="store_true",
                        help="no mide: solo resume recursos.csv y escribe la tabla")
    parser.add_argument("--familia", choices=sorted(FAMILIAS), action="append",
                        help="solo esa familia (se puede repetir); por defecto, todas")
    parser.add_argument("--procesos", type=int, default=None,
                        help="procesos en paralelo (por defecto, uno por núcleo)")
    args = parser.parse_args(argv)
    for nombre in args.familia or FAMILIAS:
        if not args.analizar:
            print(f"== Familia «{nombre}» ==", flush=True)
            correr(nombre, args.procesos, avisar=lambda m: print(m, flush=True))
        analizar(nombre)


if __name__ == "__main__":
    main()
