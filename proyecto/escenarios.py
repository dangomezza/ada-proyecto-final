r"""
El mismo experimento medido en otras condiciones, comparado con la medición del informe.

    python -m proyecto.escenarios                  # cada escenario de resultados/escenarios/
    python -m proyecto.escenarios --repeticiones   # cada repetición de resultados/repeticiones/

Un escenario es una carpeta resultados/escenarios/<nombre>/ con la misma
estructura que resultados/: <familia>/tiempos.csv y tiempos.json. La dejan

    ./correr_experimento.sh --escenario con-carga                    # este Mac, con carga
    ./correr_experimento.sh --repeticion segunda                     # este Mac, libre otra vez
    python -m proyecto.experimento --carpeta resultados/escenarios/colab   # colab/medir_en_colab.ipynb

No se vuelve a medir nada: se leen los CSV. Como las instancias salen de
semillas fijas, cada fila del escenario tiene su pareja en la corrida oficial
(misma instancia, misma estrategia), y el tiempo se compara instancia por
instancia, como en estadisticas.significancia. Antes de comparar se comprueba
que de verdad sean las mismas mediciones: las mismas instancias con la misma
semilla y las mismas respuestas (valor y diferencia). Las estrategias son
deterministas, así que una respuesta distinta quiere decir que se midió con
otro código o con otras instancias, y entonces los tiempos no son comparables.

Una repetición (--repeticiones) es lo mismo con otro propósito: la misma
medición en las mismas condiciones, para ver cuánto cambian los tiempos de una
corrida a otra. Se compara igual; solo cambian los rótulos («repetición», «primera
corrida») y la carpeta, resultados/repeticiones/.

Escribe en resultados/escenarios/ (o resultados/repeticiones/):
- comparacion.csv: por escenario, familia, n y estrategia (COLUMNAS):
  · mediana_oficial_ms y mediana_escenario_ms: la mediana de cada corrida;
  · diferencia_relativa: mediana_escenario / mediana_oficial - 1. 0,05 quiere
    decir que la mediana del escenario fue un 5 % más alta;
  · mediana_cociente, q1_cociente, q3_cociente: la mediana y los cuartiles de
    t_escenario / t_oficial, instancia por instancia. 2 quiere decir que en el
    escenario la instancia típica tardó el doble;
  · ic_bajo_cociente, ic_alto_cociente: un intervalo de confianza del 95 % para
    esa mediana de los cocientes, con estadísticos de orden (intervalo_mediana):
    no supone ninguna distribución y no usa azar, así que sale siempre igual;
  · porcentaje_mas_lenta: en qué porcentaje de las instancias el escenario
    tardó más que la corrida oficial;
  · p_signos: la prueba de signos sobre esas diferencias
    (estadisticas.prueba_de_signos): ¿es más lento más veces de lo que daría
    el azar?;
  · cv_oficial y cv_escenario: el coeficiente de variación (desviación / media)
    de los tiempos de cada corrida, para ver si la carga aumenta la dispersión.
- tabla_escenarios.tex: el cociente mediano por familia, n, escenario y estrategia.
- tabla_intervalos_<escenario>.tex: el cociente mediano con su intervalo del 95 %.
- tabla_maquinas.tex: la máquina de cada corrida y cuánto duró cada familia.
- graficas/escenarios.pdf (y .png): el cociente mediano contra n.
"""

import argparse
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo archivos
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

from . import graficas, tablas  # noqa: E402
from .estadisticas import escribir_csv, leer_tiempos, prueba_de_signos  # noqa: E402
from .experimento import CARPETA, FAMILIAS  # noqa: E402

ESCENARIOS = CARPETA / "escenarios"
REPETICIONES = CARPETA / "repeticiones"
COLUMNAS = ["escenario", "familia", "n", "estrategia", "pares",
            "mediana_oficial_ms", "mediana_escenario_ms", "diferencia_relativa",
            "mediana_cociente", "ic_bajo_cociente", "ic_alto_cociente",
            "q1_cociente", "q3_cociente",
            "porcentaje_mas_lenta", "p_signos", "cv_oficial", "cv_escenario"]
NOMBRE_FAMILIA = {"dificil": "difícil", "facil": "fácil"}
DESCRIPCION = {"dificil": r"números de hasta $n$ bits", "facil": "números de 1 a 1000"}
# Un trazo por escenario: el color y el marcador siguen siendo los de la estrategia.
TRAZOS = ["-", "--", ":", "-."]
REFERENCIA = "#9a9a9a"   # la línea en 1: gris, para no confundirla con el trazo de un escenario
EJEMPLOS = 3      # cuántos casos se muestran en un mensaje de error
CONFIANZA = 0.95
# Los rótulos de la tabla de máquinas y de la figura: escenario (otras condiciones) o
# repetición (las mismas condiciones, otra vez).
ROTULOS = {
    False: {"oficial": "del informe", "corrida": "escenario «{}»",
            "eje": "tiempo del escenario / del informe",
            "referencia": "1 = igual que la medición del informe"},
    True: {"oficial": "primera", "corrida": "repetición «{}»",
           "eje": "tiempo de la repetición / primera",
           "referencia": "1 = igual que la primera corrida"},
}


def descubrir(carpeta=ESCENARIOS):
    """
    Los escenarios medidos: las subcarpetas de `carpeta` con al menos una
    <familia>/tiempos.csv. Retorna sus nombres en orden alfabético. La carpeta
    graficas/ que escribe este módulo no cuenta, porque no tiene ese CSV.
    """
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return []
    return sorted(c.name for c in carpeta.iterdir()
                  if c.is_dir() and any((c / f / "tiempos.csv").is_file() for f in FAMILIAS))


def _por_clave(filas, quien):
    """Las filas indexadas por (instancia, estrategia); una repetida es un error."""
    indice = {}
    for fila in filas:
        clave = (fila["instancia"], fila["estrategia"])
        if clave in indice:
            raise ValueError(f"{quien}: la instancia {clave[0]} tiene dos filas de «{clave[1]}»")
        indice[clave] = fila
    return indice


def _ejemplos(casos):
    return "; ".join(casos[:EJEMPLOS]) + ("; …" if len(casos) > EJEMPLOS else "")


def _cuantas(k, singular, plural):
    return f"{k} {singular if k == 1 else plural}"


def emparejar(oficial, escenario, quien="el escenario"):
    """
    Junta cada medición del escenario con la oficial de la misma instancia y estrategia.

    Parámetros:
    oficial (list[dict]): las filas de tiempos.csv de la corrida oficial (leer_tiempos).
    escenario (list[dict]): las del escenario, en cualquier orden.
    quien (str): cómo nombrar al escenario en los mensajes de error.

    Retorna:
    list[tuple]: (n, estrategia, t_oficial, t_escenario), una por medición, en el
    orden de las filas oficiales.

    Lanza ValueError si no son las mismas mediciones: una instancia con otro n o
    con otra semilla, una medición que falta o sobra, o una respuesta (valor,
    diferencia) distinta.
    """
    a = _por_clave(oficial, "la corrida oficial")
    b = _por_clave(escenario, quien)

    semillas_a = {f["instancia"]: (f["n"], f.get("semilla")) for f in oficial}
    semillas_b = {f["instancia"]: (f["n"], f.get("semilla")) for f in escenario}
    otras = [f"instancia {i}: oficial n = {semillas_a[i][0]}, semilla {semillas_a[i][1]}; "
             f"escenario n = {semillas_b[i][0]}, semilla {semillas_b[i][1]}"
             for i in semillas_a if i in semillas_b and semillas_a[i] != semillas_b[i]]
    if otras:
        raise ValueError(
            f"{quien}: {_cuantas(len(otras), 'instancia tiene', 'instancias tienen')} "
            f"otra semilla u otro n que en la corrida oficial "
            f"({_ejemplos(otras)}). ¿Cambiaron las semillas o los tamaños de FAMILIAS?")

    faltan = [f"instancia {i}, {e}" for i, e in a if (i, e) not in b]
    sobran = [f"instancia {i}, {e}" for i, e in b if (i, e) not in a]
    if faltan or sobran:
        partes = []
        if faltan:
            partes.append(f"le faltan {_cuantas(len(faltan), 'medición', 'mediciones')} "
                          f"({_ejemplos(faltan)})")
        if sobran:
            partes.append(f"tiene {_cuantas(len(sobran), 'medición', 'mediciones')} que la "
                          f"oficial no tiene ({_ejemplos(sobran)})")
        raise ValueError(f"{quien}: {' y '.join(partes)}. ¿Quedó a medias la medición o "
                         "cambiaron los topes de n?")

    distintas = []
    for clave, fa in a.items():
        fb = b[clave]
        if (fa.get("valor"), fa.get("diferencia")) != (fb.get("valor"), fb.get("diferencia")):
            distintas.append(f"instancia {clave[0]}, {clave[1]}: oficial valor {fa.get('valor')} "
                             f"diferencia {fa.get('diferencia') or '—'}; escenario valor "
                             f"{fb.get('valor')} diferencia {fb.get('diferencia') or '—'}")
    if distintas:
        raise ValueError(
            f"{quien}: {_cuantas(len(distintas), 'respuesta distinta', 'respuestas distintas')} "
            f"de las oficiales "
            f"({_ejemplos(distintas)}). Las estrategias son deterministas: se midió con "
            "otro código o con otras instancias, y los tiempos no son comparables.")

    return [(fa["n"], fa["estrategia"], fa["tiempo_ms"], b[clave]["tiempo_ms"])
            for clave, fa in a.items()]


def _cuartiles(datos):
    if len(datos) < 2:
        return datos[0], datos[0]
    q1, _, q3 = statistics.quantiles(datos, n=4)
    return q1, q3


def _cv(datos):
    """Coeficiente de variación: desviación muestral / media (0 con un solo dato)."""
    media = statistics.fmean(datos)
    if len(datos) < 2 or media == 0:
        return 0.0
    return statistics.stdev(datos) / media


def intervalo_mediana(datos, confianza=CONFIANZA):
    """
    Intervalo de confianza para la mediana con estadísticos de orden.

    Con m datos ordenados x(1) ≤ … ≤ x(m), cuántos quedan por debajo de la
    mediana verdadera sigue una binomial (m, 1/2), sea cual sea la distribución.
    Se toma el r más grande con P(B ≤ r - 1) ≤ (1 - confianza) / 2 y el
    intervalo es [x(r), x(m - r + 1)], que cubre la mediana con probabilidad
    1 - 2 P(B ≤ r - 1) ≥ confianza. Con muy pocos datos (r = 0) no hay intervalo
    con esa confianza y se devuelven el mínimo y el máximo.

    Retorna:
    tuple: (bajo, alto).
    """
    x = sorted(datos)
    m = len(x)
    if m == 0:
        raise ValueError("intervalo_mediana: no hay datos")
    limite = (1 - confianza) / 2 * 2 ** m      # en enteros, para que m grande no pierda precisión
    acumulado, r = 0, 0
    while r < m and acumulado + math.comb(m, r) <= limite:
        acumulado += math.comb(m, r)
        r += 1
    if r == 0:
        return x[0], x[-1]
    return x[r - 1], x[m - r]


def comparar(pares, escenario="", familia=""):
    """
    Resume las parejas de emparejar() por n y estrategia.

    Retorna:
    list[dict]: una fila por (n, estrategia) con las columnas de COLUMNAS, por n
    y, dentro de cada n, en el orden de tablas.ABREVIADA. El cociente solo usa
    las parejas con t_oficial > 0.
    """
    grupos = defaultdict(list)
    for n, estrategia, t_oficial, t_escenario in pares:
        grupos[(n, estrategia)].append((t_oficial, t_escenario))
    orden = list(tablas.ABREVIADA)
    salida = []
    for (n, estrategia), tiempos in sorted(
            grupos.items(), key=lambda g: (g[0][0], orden.index(g[0][1])
                                           if g[0][1] in orden else len(orden))):
        oficiales = [t for t, _ in tiempos]
        nuevos = [t for _, t in tiempos]
        cocientes = [e / o for o, e in tiempos if o > 0]
        q1, q3 = _cuartiles(cocientes)
        bajo, alto = intervalo_mediana(cocientes)
        mediana_oficial = statistics.median(oficiales)
        mediana_nueva = statistics.median(nuevos)
        salida.append({
            "escenario": escenario, "familia": familia, "n": n, "estrategia": estrategia,
            "pares": len(tiempos),
            "mediana_oficial_ms": mediana_oficial,
            "mediana_escenario_ms": mediana_nueva,
            "diferencia_relativa": (mediana_nueva / mediana_oficial - 1
                                    if mediana_oficial > 0 else float("nan")),
            "mediana_cociente": statistics.median(cocientes),
            "ic_bajo_cociente": bajo, "ic_alto_cociente": alto,
            "q1_cociente": q1, "q3_cociente": q3,
            "porcentaje_mas_lenta": 100 * sum(e > o for o, e in tiempos) / len(tiempos),
            "p_signos": prueba_de_signos([e - o for o, e in tiempos]),
            "cv_oficial": _cv(oficiales), "cv_escenario": _cv(nuevos),
        })
    return salida


def comparar_escenario(nombre, carpeta=ESCENARIOS, oficial=CARPETA):
    """Compara todas las familias medidas de un escenario. Retorna las filas de COLUMNAS."""
    filas = []
    for familia in FAMILIAS:
        ruta = Path(carpeta) / nombre / familia / "tiempos.csv"
        if not ruta.is_file():
            continue
        pares = emparejar(leer_tiempos(Path(oficial) / familia / "tiempos.csv"),
                          leer_tiempos(ruta), quien=f"escenario «{nombre}», familia «{familia}»")
        filas += comparar(pares, nombre, familia)
    return filas


# ---------------------------------------------------------------- tablas


def _tex(texto):
    """Escapa lo que LaTeX no acepta tal cual en un nombre de escenario o de procesador."""
    for crudo, escapado in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                            ("#", r"\#"), ("_", r"\_"), ("$", r"\$")):
        texto = texto.replace(crudo, escapado)
    return texto


def tabla_escenarios(filas):
    """
    El cociente mediano t_escenario / t_oficial: una fila por familia y n, y un
    bloque de cuatro columnas (FB, PD, BT, KK) por escenario. Vacío donde la
    estrategia no corrió (topes de n) o el escenario no midió esa familia.
    """
    escenarios = sorted({f["escenario"] for f in filas})
    estrategias = list(tablas.ABREVIADA)
    k = len(estrategias)
    valor = {(f["escenario"], f["familia"], int(f["n"]), f["estrategia"]): f["mediana_cociente"]
             for f in filas}
    total = 1 + k * len(escenarios)
    lineas = [tablas.CIFRAS, r"\begin{tabular}{r" + " rrrr" * len(escenarios) + "}", r"\toprule",
              " & " + " & ".join(rf"\multicolumn{{{k}}}{{c}}{{{_tex(e)}}}" for e in escenarios)
              + r" \\",
              "".join(rf"\cmidrule(lr){{{2 + k * i}-{1 + k * (i + 1)}}}"
                      for i in range(len(escenarios))),
              "$n$ & " + " & ".join(tablas.ABREVIADA[e] for e in estrategias * len(escenarios))
              + r" \\", r"\midrule"]
    cuerpo = []
    for familia in FAMILIAS:
        tamanos = sorted({int(f["n"]) for f in filas if f["familia"] == familia})
        if not tamanos:
            continue
        if cuerpo:
            cuerpo.append(r"\addlinespace[4pt]")
        titulo = f"familia {NOMBRE_FAMILIA.get(familia, familia)}"
        if familia in DESCRIPCION:
            titulo += f" ({DESCRIPCION[familia]})"
        cuerpo.append(rf"\multicolumn{{{total}}}{{l}}{{{titulo}}} \\")
        for n in tamanos:
            fila = [str(n)]
            for escenario in escenarios:
                for estrategia in estrategias:
                    x = valor.get((escenario, familia, n, estrategia))
                    fila.append("" if x is None else tablas.numero(x))
            cuerpo.append(fila)
    lineas += tablas._cuerpo(cuerpo, range(1, total))
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_intervalos(filas, escenario):
    """
    El cociente mediano de un escenario con su intervalo del 95 %: una fila por
    familia y n, una columna por estrategia, «1,02 [1,01; 1,03]». Vacío donde la
    estrategia no corrió.
    """
    estrategias = list(tablas.ABREVIADA)
    celdas = {(f["familia"], int(f["n"]), f["estrategia"]): f
              for f in filas if f["escenario"] == escenario}
    total = 1 + len(estrategias)
    lineas = [tablas.CIFRAS, r"\begin{tabular}{r" + " c" * len(estrategias) + "}", r"\toprule",
              "$n$ & " + " & ".join(tablas.ABREVIADA[e] for e in estrategias) + r" \\",
              r"\midrule"]
    cuerpo = []
    for familia in FAMILIAS:
        tamanos = sorted({n for (fam, n, _) in celdas if fam == familia})
        if not tamanos:
            continue
        if cuerpo:
            cuerpo.append(r"\addlinespace[4pt]")
        titulo = f"familia {NOMBRE_FAMILIA.get(familia, familia)}"
        if familia in DESCRIPCION:
            titulo += f" ({DESCRIPCION[familia]})"
        cuerpo.append(rf"\multicolumn{{{total}}}{{l}}{{{titulo}}} \\")
        for n in tamanos:
            fila = [str(n)]
            for estrategia in estrategias:
                f = celdas.get((familia, n, estrategia))
                fila.append("" if f is None else
                            f"{tablas.numero(f['mediana_cociente'], 4)} "
                            f"[{tablas.numero(f['ic_bajo_cociente'], 4)}; "
                            f"{tablas.numero(f['ic_alto_cociente'], 4)}]")
            cuerpo.append(fila)
    lineas += tablas._cuerpo(cuerpo, [])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def leer_maquina(carpeta):
    """
    La máquina y la duración de cada familia de una corrida, desde sus tiempos.json.

    Retorna:
    dict: {"maquina": dict | None, "duracion": {familia: segundos}}. La máquina
    es la de la primera familia que tenga tiempos.json.
    """
    maquina, duracion = None, {}
    for familia in FAMILIAS:
        ruta = Path(carpeta) / familia / "tiempos.json"
        if not ruta.is_file():
            continue
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        maquina = maquina or datos.get("maquina")
        try:
            duracion[familia] = (datetime.fromisoformat(datos["fin"])
                                 - datetime.fromisoformat(datos["inicio"])).total_seconds()
        except (KeyError, ValueError):
            pass
    return {"maquina": maquina, "duracion": duracion}


def _procesador_corto(nombre):
    """«Intel(R) Xeon(R) CPU @ 2.20GHz» -> «Intel Xeon @ 2.20GHz»."""
    for ruido in ("(R)", "(TM)", "(tm)", " CPU"):
        nombre = nombre.replace(ruido, "")
    return " ".join(nombre.split())


def duracion(segundos):
    """Una duración legible, con coma decimal: «45 s», «3,5 min»."""
    if segundos < 120:
        return f"{round(segundos)} s"
    return f"{segundos / 60:.1f}".replace(".", "{,}") + " min"


def tabla_maquinas(corridas):
    """
    Una fila por corrida.

    Parámetros:
    corridas (list[tuple]): (nombre, leer_maquina(carpeta)), la oficial primero.
    """
    lineas = [tablas.CIFRAS, r"\begin{tabular}{l l l r r l " + "r" * len(FAMILIAS) + "}",
              r"\toprule",
              r" & & & & & & \multicolumn{" + str(len(FAMILIAS)) + r"}{c}{duración} \\",
              rf"\cmidrule(lr){{7-{6 + len(FAMILIAS)}}}",
              r"corrida & sistema & procesador & núcleos & memoria (GB) & Python & "
              + " & ".join(NOMBRE_FAMILIA.get(f, f) for f in FAMILIAS) + r" \\", r"\midrule"]
    cuerpo = []
    for nombre, datos in corridas:
        m = datos["maquina"] or {}
        memoria = m.get("memoria_gb")
        cuerpo.append([
            _tex(nombre),
            _tex(m.get("plataforma", "—").split("-")[0]),
            _tex(_procesador_corto(m.get("procesador") or "—")),
            str(m.get("nucleos") or "—"),
            tablas.numero(memoria) if memoria else "—",
            _tex(str(m.get("python") or "—")),
            *[duracion(datos["duracion"][f]) if f in datos["duracion"] else "—" for f in FAMILIAS],
        ])
    lineas += tablas._cuerpo(cuerpo, [4])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


# ---------------------------------------------------------------- figura


def _marcas_cociente(bajo, alto):
    """Marcas del eje y (log) para cocientes: la lista más fina que deje de 3 a 8 marcas."""
    listas = ([0.8, 0.85, 0.9, 0.95, 1, 1.05, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8],
              [0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.25, 1.5, 2, 2.5, 3, 4],
              [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000])
    for lista in listas:
        marcas = [c for c in lista if bajo <= c <= alto]
        if 3 <= len(marcas) <= 8:
            return marcas
    return marcas


def _cociente(valor, _posicion=None):
    return f"{valor:g}".replace(".", ",")


def graficar(filas, carpeta, rotulos=ROTULOS[False]):
    """
    El cociente mediano t_escenario / t_oficial contra n, un panel por familia.

    Cada estrategia conserva su color y su marcador (graficas.estilo); cada
    escenario, su trazo (continuo, discontinuo, punteado…). La línea gris en 1
    es la corrida oficial: por encima, el escenario fue más lento. Retorna la
    ruta del PDF (escribe también el PNG).
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    familias = [f for f in FAMILIAS if any(x["familia"] == f for x in filas)]
    escenarios = sorted({f["escenario"] for f in filas})
    trazo = {e: TRAZOS[i % len(TRAZOS)] for i, e in enumerate(escenarios)}
    estrategias = [e for e in tablas.ABREVIADA if any(f["estrategia"] == e for f in filas)]
    estrategias += sorted({f["estrategia"] for f in filas} - set(estrategias))

    figura, ejes = plt.subplots(1, len(familias), figsize=(graficas.ANCHO, 3.1),
                                layout="constrained", sharey=True, squeeze=False)
    valores = [float(f["mediana_cociente"]) for f in filas] + [1.0]
    bajo, alto = min(valores) / 1.15, max(valores) * 1.15
    for eje, familia in zip(ejes[0], familias):
        eje.axhline(1, color=REFERENCIA, linewidth=0.9, zorder=1)
        tamanos = sorted({int(f["n"]) for f in filas if f["familia"] == familia})
        for escenario in escenarios:
            for nombre in estrategias:
                puntos = sorted((int(f["n"]), float(f["mediana_cociente"])) for f in filas
                                if (f["familia"], f["escenario"], f["estrategia"])
                                == (familia, escenario, nombre))
                if not puntos:
                    continue
                e = graficas.estilo(nombre, estrategias)
                eje.plot([p[0] for p in puntos], [p[1] for p in puntos], color=e["color"],
                         marker=e["marcador"], markersize=4, markeredgecolor=graficas.FONDO,
                         markeredgewidth=0.7, linewidth=1.3, linestyle=trazo[escenario],
                         zorder=3)
        eje.set_yscale("log")
        eje.set_ylim(bajo, alto)
        if tamanos[-1] / max(tamanos[0], 1) > 8:      # como en graficas.graficar_medianas
            eje.set_xscale("log")
            eje.set_xlabel("n (escala log)")
            eje.set_xlim(tamanos[0] / 1.2, tamanos[-1] * 1.2)
        else:
            eje.set_xlabel("n")
            paso = max(tamanos[-1] - tamanos[0], 1)
            eje.set_xlim(tamanos[0] - 0.05 * paso, tamanos[-1] + 0.05 * paso)
        eje.xaxis.set_minor_locator(NullLocator())
        eje.set_xticks(tamanos, [str(n) for n in tamanos])
        eje.grid(axis="y", which="major")
        eje.set_axisbelow(True)
        eje.set_title(f"familia {NOMBRE_FAMILIA.get(familia, familia)}", loc="left")
    eje = ejes[0][0]
    eje.yaxis.set_major_locator(FixedLocator(_marcas_cociente(bajo, alto)))
    eje.yaxis.set_major_formatter(FuncFormatter(_cociente))
    eje.yaxis.set_minor_locator(NullLocator())
    eje.set_ylabel(rotulos["eje"] + "\n(mediana por instancia, escala log)")

    muestras = [Line2D([], [], color=graficas.estilo(e, estrategias)["color"],
                       marker=graficas.estilo(e, estrategias)["marcador"], markersize=4,
                       markeredgecolor=graficas.FONDO, linewidth=1.3, label=e)
                for e in estrategias]
    figura.legend(handles=muestras, loc="outside upper center", ncols=len(muestras),
                  handlelength=2.2, columnspacing=1.4, handletextpad=0.5)
    trazos = [Line2D([], [], color=graficas.TINTA, linewidth=1.2, linestyle=trazo[e],
                     label=rotulos["corrida"].format(e)) for e in escenarios]
    trazos.append(Line2D([], [], color=REFERENCIA, linewidth=0.9,
                         label=rotulos["referencia"]))
    figura.legend(handles=trazos, loc="outside lower center", ncols=len(trazos),
                  handlelength=2.6, columnspacing=1.6, handletextpad=0.5)
    return graficas._guardar(figura, carpeta / "escenarios")[0]


# ---------------------------------------------------------------- todo junto


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compara cada escenario de resultados/escenarios/ con la medición del informe.")
    parser.add_argument("--repeticiones", action="store_true",
                        help="compara las repeticiones de resultados/repeticiones/ (la misma "
                             "medición en las mismas condiciones) en vez de los escenarios")
    parser.add_argument("--carpeta", default=None,
                        help="dónde están los escenarios y dónde se escribe la comparación "
                             "(por defecto resultados/escenarios, o resultados/repeticiones)")
    parser.add_argument("--oficial", default=str(CARPETA),
                        help="la medición del informe, con <familia>/tiempos.csv (por defecto resultados)")
    args = parser.parse_args(argv)
    rotulos = ROTULOS[args.repeticiones]
    carpeta = Path(args.carpeta or (REPETICIONES if args.repeticiones else ESCENARIOS))
    oficial = Path(args.oficial)

    nombres = descubrir(carpeta)
    if not nombres:
        if args.repeticiones:
            print(f"No hay repeticiones en {carpeta}/. Se mide una con "
                  "./correr_experimento.sh --repeticion <etiqueta>.")
        else:
            print(f"No hay escenarios en {carpeta}/. Se mide uno con "
                  "./correr_experimento.sh --escenario <nombre> o con colab/medir_en_colab.ipynb.")
        return 0

    filas = []
    try:
        for nombre in nombres:
            filas += comparar_escenario(nombre, carpeta, oficial)
    except ValueError as error:
        sys.exit(f"No se puede comparar: {error}")

    escritos = [escribir_csv(filas, COLUMNAS, carpeta / "comparacion.csv")]
    ruta = carpeta / "tabla_escenarios.tex"
    ruta.write_text(tabla_escenarios(filas) + "\n", encoding="utf-8")
    escritos.append(ruta)
    for nombre in nombres:
        ruta = carpeta / f"tabla_intervalos_{nombre}.tex"
        ruta.write_text(tabla_intervalos(filas, nombre) + "\n", encoding="utf-8")
        escritos.append(ruta)
    ruta = carpeta / "tabla_maquinas.tex"
    corridas = [(rotulos["oficial"], leer_maquina(oficial))]
    corridas += [(n, leer_maquina(carpeta / n)) for n in nombres]
    ruta.write_text(tabla_maquinas(corridas) + "\n", encoding="utf-8")
    escritos.append(ruta)
    pdf = graficar(filas, carpeta / "graficas", rotulos)
    escritos += [pdf, pdf.with_suffix(".png")]

    print(f"{'escenario':<14}{'familia':<9}{'n':>4}  {'estrategia':<23}{'dif. med.':>10}"
          f"{'cociente':>9}{'IC 95 %':>14}{'% más lenta':>13}{'p signos':>10}")
    for f in filas:
        print(f"{f['escenario']:<14}{f['familia']:<9}{f['n']:>4}  {f['estrategia']:<23}"
              f"{100 * f['diferencia_relativa']:>+9.1f}%"
              f"{f['mediana_cociente']:>9.3f}{f['ic_bajo_cociente']:>8.3f}-{f['ic_alto_cociente']:<5.3f}"
              f"{f['porcentaje_mas_lenta']:>13.1f}{f['p_signos']:>10.2g}")
    for ruta in escritos:
        print(f"Escrita {ruta}")
    return 0


if __name__ == "__main__":
    main()
