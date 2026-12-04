r"""
Error relativo de la estrategia aproximada y corroboración de las exactas con
un oráculo independiente. No cronometra nada: trabaja sobre lo ya medido.

    python -m proyecto.aproximacion resultados/dificil

Lee tiempos.csv y tiempos.json de esa carpeta, regenera cada instancia desde
su semilla y calcula con un oráculo exacto la menor diferencia posible entre
los dos lados. Escribe allí:

- error_relativo.csv: una fila por instancia y estrategia aproximada, con la
  suma S, la diferencia que dejó la aproximada, la óptima y el error relativo.
- error_relativo_resumen.csv y tabla_error_relativo.tex: por n, mínimo,
  cuartiles, mediana, media, máximo y cuántas veces halló el óptimo.
- corroboracion.csv: por n, cuántas instancias tuvieron 3, 2, 1 o 0 exactas
  medidas y si su respuesta coincide con el oráculo (hallazgo M1 de la
  auditoría: en n = 20, 22 y 24 de la familia difícil solo corre el
  backtracking, y nada más lo confirmaba).
- graficas/error_relativo.pdf (y .png).

Qué estrategias son exactas y cuáles aproximadas se lee de tiempos.json (el
registro con que se midió); si no está, del registro actual (ESTRATEGIAS).
Así el módulo no nombra ninguna estrategia.

El error relativo se mide sobre el lado más pesado, que es lo que se optimiza
en la versión de optimización de Partition. Si d es la diferencia de un
reparto, su lado mayor suma (S + d)/2, y

    error = (mayor_aprox - mayor_opt) / mayor_opt = (d_aprox - d_opt) / (S + d_opt).

Vale 0 cuando la aproximada halla el óptimo y nunca es negativo: si lo fuera,
la aproximada habría superado al óptimo, y eso es un error (del oráculo o de
la regeneración de la instancia).
"""

import argparse
import csv
import json
import math
import statistics
import time
from collections import defaultdict
from pathlib import Path

from . import tablas
from .estadisticas import escribir_csv
from .instancias import instancia_desde_semilla
from .medir import generador_con_maximo

# El encuentro a mitad guarda 2^(n/2) sumas por mitad: con n = 40, un millón.
N_MAX_MITADES = 40
# La programación dinámica guarda un bit por suma alcanzable hasta S/2: 2^28
# bits son 32 MB.
BITS_MAX = 2 ** 28

COLUMNAS_ERROR = ["instancia", "n", "semilla", "estrategia", "S", "d_aprox", "d_opt",
                  "error_relativo"]
COLUMNAS_RESUMEN = ["n", "estrategia", "instancias", "minimo", "q1", "mediana", "media", "q3",
                    "maximo", "optimas", "proporcion_optimo",
                    "q1_no_optimas", "mediana_no_optimas", "q3_no_optimas"]


# ---------------------------------------------------------------- el oráculo

def _sumas_de_subconjuntos(numeros):
    """Las sumas de todos los subconjuntos (sin repetir), ordenadas."""
    sumas = {0}
    for a in numeros:
        sumas |= {s + a for s in sumas}
    return sorted(sumas)


def _por_mitades(numeros, total):
    """
    Encuentro a mitad (Horowitz y Sahni, 1974).

    Se parten los números en dos mitades, se listan las sumas de los
    subconjuntos de cada una y se ordenan. El mejor lado es la mayor suma
    a + b <= S/2 con a de la izquierda y b de la derecha: se recorre la
    izquierda de menor a mayor mientras un puntero baja por la derecha, que
    nunca necesita volver a subir. Tiempo Θ(2^(n/2)·n) por el ordenamiento;
    espacio Θ(2^(n/2)).
    """
    mitad = total // 2
    k = len(numeros) // 2
    izquierda = _sumas_de_subconjuntos(numeros[:k])
    derecha = _sumas_de_subconjuntos(numeros[k:])
    mejor = 0
    j = len(derecha) - 1
    for a in izquierda:
        if a > mitad:
            break
        while a + derecha[j] > mitad:    # derecha[0] = 0, así que j no baja de 0
            j -= 1
        if a + derecha[j] > mejor:
            mejor = a + derecha[j]
            if mejor == mitad:
                break
    return total - 2 * mejor


def _por_bits(numeros, total):
    """
    Programación dinámica de sumas alcanzables, con un entero como conjunto.

    El bit s de `alcanzables` vale 1 si algún subconjunto suma s. Agregar un
    número a desplaza el conjunto a posiciones y lo une con el anterior. Solo
    interesan las sumas hasta S/2: la máscara corta el resto. Tiempo
    Θ(n·S/w) operaciones de palabra (w = 64 bits); espacio Θ(S) bits.
    """
    mitad = total // 2
    mascara = (1 << (mitad + 1)) - 1
    alcanzables = 1
    for a in numeros:
        alcanzables |= (alcanzables << a) & mascara
        if alcanzables >> mitad:
            break
    return total - 2 * (alcanzables.bit_length() - 1)


def diferencia_optima(instancia, metodo=None):
    """
    La menor |S1 - S2| que se puede lograr repartiendo la instancia en dos lados.

    Parámetros:
    instancia (sequence[int]): enteros no negativos.
    metodo (str | None): «mitades» o «bits» para forzar uno (lo usan las
                         pruebas); por defecto, el más barato de los que caben.

    Retorna:
    int: la diferencia óptima; 0 si y solo si la instancia tiene partición.

    Lanza ValueError si hay un número negativo o si ningún método cabe
    (n > N_MAX_MITADES y S/2 > BITS_MAX).

    Los dos métodos son independientes de las estrategias del experimento:
    ninguno comparte código con ellas. Cuando caben los dos, se elige por el
    costo estimado: 2^(n/2)·n sumas contra n·S/128 palabras. En la familia
    difícil (S cerca de n·2^(n-1)) gana siempre el encuentro a mitad; en la
    fácil (S hasta 100 000), la programación dinámica.
    """
    numeros = tuple(instancia)
    if any(a < 0 for a in numeros):
        raise ValueError("el oráculo solo acepta enteros no negativos")
    n, total = len(numeros), sum(numeros)
    if n <= 1:
        return total
    caben = {}
    if n <= N_MAX_MITADES:
        caben["mitades"] = 2 ** math.ceil(n / 2) * n
    if total // 2 <= BITS_MAX:
        caben["bits"] = n * (total // 2 + 1) / 64
    if metodo is None:
        if not caben:
            raise ValueError(f"instancia demasiado grande para el oráculo: n = {n} > "
                             f"{N_MAX_MITADES} y S/2 = {total // 2} > {BITS_MAX}")
        metodo = min(caben, key=caben.get)
    elif metodo not in ("mitades", "bits"):
        raise ValueError(f"método desconocido: «{metodo}»")
    return _por_mitades(numeros, total) if metodo == "mitades" else _por_bits(numeros, total)


def error_relativo(total, d_aprox, d_opt):
    """
    (mayor_aprox - mayor_opt) / mayor_opt, con mayor = (S + d)/2.

    Lanza ValueError si d_aprox < d_opt (la aproximada no puede superar al
    óptimo). Con S = 0 (instancia vacía) el error es 0.
    """
    if d_aprox < d_opt:
        raise ValueError(f"la aproximada dejó {d_aprox} y el óptimo es {d_opt}: "
                         "error relativo negativo")
    if total + d_opt == 0:
        return 0.0
    return (d_aprox - d_opt) / (total + d_opt)


# ------------------------------------------------------------ lectura de datos

def leer_carpeta(carpeta):
    """
    Filas de tiempos.csv y los parámetros de tiempos.json de una familia.

    Retorna:
    tuple: (filas, maximo, exactas) con filas como list[dict] (n y semilla
    como int: una semilla leída como texto regenera OTRA instancia), maximo
    tal como lo guardó tiempos.json y exactas un dict nombre -> bool.
    """
    carpeta = Path(carpeta)
    datos = json.loads((carpeta / "tiempos.json").read_text(encoding="utf-8"))
    exactas = {e["nombre"]: bool(e.get("exacta", True)) for e in datos.get("estrategias", [])}
    with (carpeta / "tiempos.csv").open(newline="", encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    for fila in filas:
        fila["n"] = int(fila["n"])
        fila["semilla"] = int(fila["semilla"])
    faltan = {f["estrategia"] for f in filas} - set(exactas)
    if faltan:
        from .estrategias import ESTRATEGIAS
        registro = {e.nombre: e.exacta for e in ESTRATEGIAS}
        desconocidas = faltan - set(registro)
        if desconocidas:
            raise ValueError(f"no se sabe si son exactas: {sorted(desconocidas)}")
        exactas.update({nombre: registro[nombre] for nombre in faltan})
    return filas, datos["parametros"]["maximo"], exactas


def _por_instancia(filas):
    """Agrupa las filas por instancia: id -> (n, semilla, {estrategia: fila})."""
    grupos = {}
    for fila in filas:
        n, semilla, filas_suyas = grupos.setdefault(fila["instancia"],
                                                    (fila["n"], fila["semilla"], {}))
        if (n, semilla) != (fila["n"], fila["semilla"]):
            raise ValueError(f"la instancia {fila['instancia']} aparece con dos semillas o dos n")
        filas_suyas[fila["estrategia"]] = fila
    return grupos


def optimos(filas, maximo):
    """
    Regenera cada instancia y calcula su S y su diferencia óptima.

    Retorna:
    dict: id de instancia -> (S, d_opt). Una llamada al oráculo por instancia,
    no por estrategia.
    """
    generador = generador_con_maximo(maximo)
    resultado = {}
    for ident, (n, semilla, _) in _por_instancia(filas).items():
        instancia = instancia_desde_semilla(generador, n, semilla)
        resultado[ident] = (sum(instancia), diferencia_optima(instancia))
    return resultado


# ------------------------------------------------------------- los cálculos

def errores(filas, exactas, opt):
    """
    Una fila por instancia y estrategia aproximada, con las columnas de COLUMNAS_ERROR.

    Comprueba además que lo que dejó la aproximada sea posible en la instancia
    regenerada: 0 <= d <= S y de la misma paridad que S. Si no, la instancia
    regenerada no es la que se midió (como pasa si la semilla se lee como texto).
    """
    salida = []
    for ident, (n, semilla, por_estrategia) in _por_instancia(filas).items():
        total, d_opt = opt[ident]
        for nombre, fila in por_estrategia.items():
            if exactas[nombre]:
                continue
            if fila.get("diferencia", "") == "":
                raise ValueError(f"«{nombre}» no dejó su diferencia en la instancia {ident}")
            d_aprox = int(fila["diferencia"])
            if not 0 <= d_aprox <= total or (total - d_aprox) % 2:
                raise ValueError(
                    f"instancia {ident} (n = {n}, semilla {semilla}): «{nombre}» dejó "
                    f"{d_aprox}, imposible con S = {total}; la instancia regenerada no es "
                    "la que se midió")
            salida.append({"instancia": ident, "n": n, "semilla": semilla, "estrategia": nombre,
                           "S": total, "d_aprox": d_aprox, "d_opt": d_opt,
                           "error_relativo": error_relativo(total, d_aprox, d_opt)})
    return salida


def _cuartiles(valores):
    """Q1, mediana y Q3 por el método «inclusive»: nunca salen del rango de los datos.

    (El «exclusive», el de estadisticas.py, extrapola con pocas muestras y
    podría dar un cuartil negativo de un error que nunca lo es.)
    """
    if len(valores) == 1:
        return valores[0], valores[0], valores[0]
    return tuple(statistics.quantiles(valores, n=4, method="inclusive"))


def resumir(filas_error):
    """Por (n, estrategia), las columnas de COLUMNAS_RESUMEN."""
    grupos = defaultdict(list)
    orden = []
    for f in filas_error:
        if f["estrategia"] not in orden:
            orden.append(f["estrategia"])
        grupos[(f["n"], f["estrategia"])].append(f["error_relativo"])
    salida = []
    for n, nombre in sorted(grupos, key=lambda c: (c[0], orden.index(c[1]))):
        valores = grupos[(n, nombre)]
        q1, mediana, q3 = _cuartiles(valores)
        no_optimas = [v for v in valores if v > 0]
        q1_no, mediana_no, q3_no = _cuartiles(no_optimas) if no_optimas else ("", "", "")
        optimas = len(valores) - len(no_optimas)
        salida.append({
            "n": n, "estrategia": nombre, "instancias": len(valores),
            "minimo": min(valores), "q1": q1, "mediana": mediana,
            "media": statistics.fmean(valores), "q3": q3, "maximo": max(valores),
            "optimas": optimas, "proporcion_optimo": optimas / len(valores),
            "q1_no_optimas": q1_no, "mediana_no_optimas": mediana_no, "q3_no_optimas": q3_no,
        })
    return salida


def corroborar(filas, exactas, opt):
    """
    Contrasta la respuesta de cada exacta medida con el oráculo.

    Retorna:
    tuple: (por_n, desacuerdos). por_n es una lista de dict por n con cuántas
    instancias tuvieron k exactas medidas (k de todas a 0), cuántas tienen
    partición según el oráculo, en cuántas con al menos una exacta todas
    coinciden y cuántos desacuerdos hubo. desacuerdos es una lista de dict
    (instancia, n, semilla, estrategia, valor, d_opt), una por exacta que
    contradice al oráculo.
    """
    total_exactas = sum(exactas.values())
    por_n = defaultdict(lambda: {"instancias": 0, "con_particion": 0, "coinciden": 0,
                                 "desacuerdos": 0, "conteo": defaultdict(int)})
    desacuerdos = []
    for ident, (n, semilla, por_estrategia) in _por_instancia(filas).items():
        d_opt = opt[ident][1]
        g = por_n[n]
        g["instancias"] += 1
        g["con_particion"] += d_opt == 0
        medidas = {e: f for e, f in por_estrategia.items() if exactas[e]}
        g["conteo"][len(medidas)] += 1
        malas = [(e, f["valor"]) for e, f in medidas.items() if (f["valor"] == "True") != (d_opt == 0)]
        if medidas and not malas:
            g["coinciden"] += 1
        g["desacuerdos"] += len(malas)
        desacuerdos += [{"instancia": ident, "n": n, "semilla": semilla, "estrategia": e,
                         "valor": v, "d_opt": d_opt} for e, v in malas]
    salida = []
    for n in sorted(por_n):
        g = por_n[n]
        fila = {"n": n, "instancias": g["instancias"]}
        fila.update({f"con_{k}_exactas": g["conteo"][k] for k in range(total_exactas, -1, -1)})
        fila.update({"con_particion": g["con_particion"], "coinciden": g["coinciden"],
                     "desacuerdos": g["desacuerdos"]})
        salida.append(fila)
    return salida, desacuerdos


# ------------------------------------------------------------------ la tabla

def _porcentaje(x):
    """Un error relativo en porcentaje para la tabla: 0; 12,7; 0,00120; 9,3×10⁻⁵.

    Tres cifras significativas, como el resto de las tablas; por debajo de
    0,001 % pasa a notación científica, que con decimales sería ilegible.
    """
    x = 100 * float(x)
    if x == 0:
        return "0"
    if x >= 1e-3:
        return tablas.numero(x)
    mantisa, exponente = f"{x:.1e}".split("e")
    return rf"${mantisa.replace('.', '{,}')}\times10^{{{int(exponente)}}}$"


def tabla_error(resumen):
    r"""
    La tabla del informe, con el error en porcentaje.

    Una columna se alinea por la coma solo si no tiene ninguna celda en
    notación científica: alinear() exige el mismo sufijo en toda la columna, y
    $9{,}3\times10^{-5}$ no lo tiene. Esa columna queda a la derecha, como los
    valores p de la tabla de significancia.
    """
    varias = len({f["estrategia"] for f in resumen}) > 1
    fijas = 1 + varias
    cabeza = ["$n$"] + (["estrategia"] if varias else []) + [
        "mínimo", "$Q_1$", "mediana", "media", "$Q_3$", "máximo", "halló el óptimo"]
    columnas = "r" + ("l" if varias else "") + " rrrrrr r"
    lineas = [tablas.CIFRAS, rf"\begin{{tabular}}{{{columnas}}}", r"\toprule",
              # \makebox[0pt]: el título que abarca seis columnas no les impone su ancho.
              " & " * fijas + r"\multicolumn{6}{c}{\makebox[0pt]{error relativo (\%)}} & \\",
              rf"\cmidrule(lr){{{fijas + 1}-{fijas + 6}}}",
              " & ".join(cabeza) + r" \\", r"\midrule"]
    cuerpo, anterior = [], None
    for f in resumen:
        n = int(f["n"])
        if varias and anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([str(n) if n != anterior else ""] + ([f["estrategia"]] if varias else []) + [
            _porcentaje(f[c]) for c in ("minimo", "q1", "mediana", "media", "q3", "maximo")] + [
            tablas.porcentaje(100 * float(f["proporcion_optimo"])) + r"\,\%"])
        anterior = n
    celdas = [c for c in cuerpo if isinstance(c, list)]
    alineables = [j for j in range(fijas, len(cabeza))
                  if not any("$" in fila[j] for fila in celdas)]
    lineas += tablas._cuerpo(cuerpo, alineables)
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


# ------------------------------------------------------------------ la figura

def graficar(resumen, carpeta):
    """
    El error relativo según n, en dos paneles que comparten el eje x.

    Cómo se muestran los ceros. El error vale exactamente 0 cada vez que la
    aproximada halla el óptimo, y eso pasa en una parte grande de las
    instancias; una escala logarítmica no puede dibujar el 0, y sin ella los
    errores pequeños de n grande (del orden de 10⁻⁶) quedarían todos pegados
    al eje. Por eso la distribución se parte en sus dos piezas:

    - arriba, en escala log y en porcentaje, el error de las instancias en que NO halló el
      óptimo: mediana (línea con marcador), franja de Q1 a Q3 y máximo
      (marcador hueco con línea punteada). Si en un n halló siempre el
      óptimo, ese n queda sin punto: la línea se corta.
    - abajo, en escala lineal, el porcentaje de instancias en que halló el
      óptimo (error 0).

    Las dos piezas juntas son toda la distribución, sin inventarle un valor
    al 0. Ojo: la mediana de arriba es la de las instancias no óptimas, no la
    de todas; la de todas está en la tabla, y las dos en el CSV de resumen.

    Retorna la ruta del PDF (escribe también el PNG).
    """
    from . import graficas
    import numpy as np
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    plt = graficas.plt
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    nombres = []
    for f in resumen:
        if f["estrategia"] not in nombres:
            nombres.append(f["estrategia"])
    tamanos = sorted({int(f["n"]) for f in resumen})

    figura, (arriba, abajo) = plt.subplots(
        2, 1, sharex=True, figsize=(graficas.ANCHO, 3.9), layout="constrained",
        gridspec_kw={"height_ratios": [2.6, 1]})
    for nombre in nombres:
        e = graficas.estilo(nombre, nombres)
        puntos = sorted((int(f["n"]), f) for f in resumen if f["estrategia"] == nombre)
        ns = [p[0] for p in puntos]

        def columna(c, escala=100):      # el error, en porcentaje
            return np.array([np.nan if p[1][c] == "" else escala * float(p[1][c])
                             for p in puntos])
        maximo = columna("maximo")
        maximo[maximo == 0] = np.nan
        arriba.fill_between(ns, columna("q1_no_optimas"), columna("q3_no_optimas"),
                            color=e["color"], alpha=0.16, linewidth=0, zorder=1)
        arriba.plot(ns, maximo, color=e["color"], linestyle=(0, (1.2, 1.6)), linewidth=1,
                    marker=e["marcador"], markersize=4, markerfacecolor=graficas.FONDO,
                    markeredgecolor=e["color"], markeredgewidth=0.9, zorder=2)
        arriba.plot(ns, columna("mediana_no_optimas"), color=e["color"], marker=e["marcador"],
                    markersize=5, markeredgecolor=graficas.FONDO, markeredgewidth=0.9,
                    linewidth=1.6, solid_joinstyle="round", solid_capstyle="round", zorder=3)
        abajo.plot(ns, columna("proporcion_optimo"), color=e["color"],
                   marker=e["marcador"], markersize=4, markeredgecolor=graficas.FONDO,
                   markeredgewidth=0.8, linewidth=1.4, zorder=3)

    # Marcas en porcentaje escritas como número, una por potencia de 10: 0,01 · 0,1 · 1 · 10.
    arriba.set_yscale("log")
    arriba.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
    arriba.yaxis.set_major_formatter(FuncFormatter(graficas._ms))
    arriba.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
    arriba.yaxis.set_minor_formatter(NullFormatter())
    arriba.set_ylabel("error relativo cuando no\nhalló el óptimo (%, escala log)")
    arriba.grid(axis="y", which="major")
    arriba.set_axisbelow(True)

    abajo.set_ylim(-4, 104)
    abajo.set_yticks([0, 50, 100], ["0 %", "50 %", "100 %"])
    abajo.set_ylabel("halló el\nóptimo")
    abajo.grid(axis="y", which="major")
    abajo.set_axisbelow(True)

    if tamanos[-1] / max(tamanos[0], 1) > 8:      # el mismo criterio que graficas.py
        abajo.set_xscale("log")
        abajo.minorticks_off()
        abajo.set_xlabel("n (cuántos números tiene la instancia, escala log)")
        abajo.set_xlim(tamanos[0] / 1.15, tamanos[-1] * 1.15)
    else:
        abajo.set_xlabel("n (cuántos números tiene la instancia)")
        paso = tamanos[-1] - tamanos[0]
        abajo.set_xlim(tamanos[0] - 0.04 * paso, tamanos[-1] + 0.04 * paso)
    abajo.set_xticks(tamanos, [str(n) for n in tamanos])
    for eje in (arriba, abajo):
        eje.grid(axis="x", which="major")

    # La leyenda explica las tres marcas; con más de una aproximada, también los colores.
    tinta = graficas.estilo(nombres[0], nombres)["color"] if len(nombres) == 1 else graficas.TINTA
    marcador = graficas.estilo(nombres[0], nombres)["marcador"] if len(nombres) == 1 else "o"
    muestras = [
        Line2D([], [], color=tinta, marker=marcador, markersize=5,
               markeredgecolor=graficas.FONDO, linewidth=1.6, label="mediana"),
        Patch(facecolor=tinta, alpha=0.16, linewidth=0, label="de $Q_1$ a $Q_3$"),
        Line2D([], [], color=tinta, linestyle=(0, (1.2, 1.6)), linewidth=1, marker=marcador,
               markersize=4, markerfacecolor=graficas.FONDO, markeredgecolor=tinta,
               label="máximo"),
    ]
    figura.align_ylabels([arriba, abajo])
    if len(nombres) > 1:
        muestras += [Patch(color=graficas.estilo(e, nombres)["color"], label=e) for e in nombres]
    arriba.legend(handles=muestras, loc="lower left", bbox_to_anchor=(0, 1.02),
                  ncols=len(muestras), borderaxespad=0, handlelength=2.2, columnspacing=1.6,
                  handletextpad=0.5)
    return graficas._guardar(figura, carpeta / "error_relativo")[0]


# ------------------------------------------------------------------- todo junto

def analizar(carpeta, avisar=print):
    """Calcula y escribe todo lo de una familia. Retorna la lista de desacuerdos."""
    carpeta = Path(carpeta)
    filas, maximo, exactas = leer_carpeta(carpeta)
    inicio = time.perf_counter()
    opt = optimos(filas, maximo)
    segundos = time.perf_counter() - inicio
    avisar(f"Oráculo: {len(opt)} instancias en {segundos:.1f} s")

    filas_error = errores(filas, exactas, opt)
    resumen = resumir(filas_error)
    por_n, desacuerdos = corroborar(filas, exactas, opt)
    escritos = [
        escribir_csv(filas_error, COLUMNAS_ERROR, carpeta / "error_relativo.csv"),
        escribir_csv(resumen, COLUMNAS_RESUMEN, carpeta / "error_relativo_resumen.csv"),
        escribir_csv(por_n, list(por_n[0]) if por_n else ["n"], carpeta / "corroboracion.csv"),
    ]
    if resumen:
        ruta = carpeta / "tabla_error_relativo.tex"
        ruta.write_text(tabla_error(resumen) + "\n", encoding="utf-8")
        pdf = graficar(resumen, carpeta / "graficas")
        escritos += [ruta, pdf, pdf.with_suffix(".png")]
    for ruta in escritos:
        avisar(f"Escrita {ruta}")
    for d in desacuerdos:
        avisar(f"AVISO: en la instancia {d['instancia']} (n = {d['n']}, semilla {d['semilla']}) "
               f"«{d['estrategia']}» respondió {d['valor']} y el oráculo dice "
               f"{'que sí' if d['d_opt'] == 0 else 'que no'} hay partición "
               f"(diferencia óptima {d['d_opt']})")
    medidas = sum(f["instancias"] - f["con_0_exactas"] for f in por_n)
    if not desacuerdos:
        avisar(f"Corroboración: las exactas coinciden con el oráculo en las {medidas} "
               "instancias en que corrió alguna")
    return desacuerdos


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Error relativo de la aproximada y corroboración de las exactas.")
    parser.add_argument("carpeta", help="la carpeta de una familia, p. ej. resultados/dificil")
    args = parser.parse_args(argv)
    analizar(args.carpeta)


if __name__ == "__main__":
    main()
