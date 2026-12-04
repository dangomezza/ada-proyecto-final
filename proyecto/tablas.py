r"""
Tablas en LaTeX para el informe, escritas desde los CSV del experimento: así
ninguna cifra del informe se copia a mano.

Uso:

    python -m proyecto.tablas resultados/dificil

Lee resumen.csv, significancia.csv y aciertos.csv de esa carpeta (los escribe
proyecto.estadisticas) y deja allí tabla_resumen.tex, tabla_dispersion.tex,
tabla_significancia.tex y tabla_aciertos.tex. Decimales con coma. La tabla de
crecimiento frente a la teoría la escribe proyecto.contraste.

Tipografía: cifras tabulares, todas
del mismo ancho, y cada columna numérica alineada por la coma decimal. No se
usa siunitx ni dcolumn, que el informe no carga: cada celda se rellena con
\phantom hasta tener tantos decimales como la que más tiene en su columna, y
la columna, alineada a la derecha, deja las comas una bajo otra. Los enteros
de cinco cifras o más llevan un espacio fino entre millares (412\,396), como
en el texto del informe. Sin reglas verticales: solo las de booktabs, que el
preámbulo del informe redefine para dar la cabecera de color y la cebra.
"""

import argparse
import csv
import math
import re
from pathlib import Path

ABREVIADA = {"fuerza bruta": "FB", "programación dinámica": "PD",
             "backtracking": "BT", "Karmarkar-Karp": "KK"}


# Las columnas de los bordes conservan su \tabcolsep (sin @{}): el preámbulo
# colorea las filas con colortbl, que extiende el color \tabcolsep hacia cada
# lado; con @{} y el \tabcolsep ancho que pone \ancho, la cebra y la cabecera
# se salían del ancho del texto. Así color, reglas y texto miden lo mismo.

# Al empezar cada tabla: cifras de ancho fijo y altura de mayúscula (tnum, lnum).
# Queda dentro de la caja de la tabla, así que no toca el resto del documento.
CIFRAS = r"\addfontfeatures{Numbers={Lining,Monospaced}}"

_CELDA_NUMERICA = re.compile(r"^(?P<antes>[^\d]*?)(?P<entero>\d+)(?:\{,\}(?P<decimales>\d+))?(?P<despues>.*)$")


def _miles(entero):
    """412396 -> 412\\,396. Los de cuatro cifras quedan juntos (1321), como pide la RAE."""
    if len(entero) < 5:
        return entero
    grupos = []
    while entero:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    return r"\,".join(grupos)


def alinear(columna):
    """Alinea por la coma una columna de celdas ya formateadas (con «{,}» decimal).

    Cada celda se completa con \\phantom hasta tener tantos decimales como la
    que más tiene; en una columna «r» las comas quedan una bajo otra. Lo que va
    antes del número ($\\times$) o después (\\,\\%) se conserva, y debe ser
    igual en toda la columna. Las celdas vacías o sin número quedan igual.
    """
    partes = [_CELDA_NUMERICA.match(c) if c else None for c in columna]
    maximo = max((len(m["decimales"] or "") for m in partes if m), default=0)
    alineadas = []
    for celda, m in zip(columna, partes):
        if not m:
            alineadas.append(celda)
            continue
        decimales = m["decimales"] or ""
        texto = m["antes"] + _miles(m["entero"]) + (r"{,}" + decimales if decimales else "")
        # El relleno va al final, después del «\,\%»: así el signo queda pegado
        # al número y las comas siguen alineadas (el sufijo mide lo mismo en todas).
        hueco = ("" if decimales or not maximo else "{,}") + "0" * (maximo - len(decimales))
        alineadas.append(texto + m["despues"] + (r"\phantom{" + hueco + "}" if hueco else ""))
    return alineadas


def _cuerpo(filas, columnas):
    """Une las filas de una tabla. `filas` mezcla listas de celdas y líneas sueltas
    (\\addlinespace); las columnas de `columnas` se alinean por la coma."""
    celdas = [f for f in filas if isinstance(f, list)]
    for j in columnas:
        for fila, valor in zip(celdas, alinear([fila[j] for fila in celdas])):
            fila[j] = valor
    return [" & ".join(f) + r" \\" if isinstance(f, list) else f for f in filas]


def _leer(ruta):
    with Path(ruta).open(newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def numero(x, cifras=3):
    """Un número con `cifras` cifras significativas y coma decimal (0,0123; 12,3; 1234)."""
    x = float(x)
    if x == 0:
        return "0"
    if x.is_integer() and abs(x) >= 1:
        return str(int(x))
    decimales = max(0, cifras - 1 - math.floor(math.log10(abs(x))))
    return f"{x:.{decimales}f}".replace(".", "{,}")


def porcentaje(x):
    """Un porcentaje con un decimal fijo y coma (53,3; 0,6; 100,0), sin el signo."""
    return f"{float(x):.1f}".replace(".", "{,}")


def valor_p(p):
    p = float(p)
    if p < 1e-16:
        return r"$<10^{-16}$"
    if p >= 0.001:
        return numero(p, 2)
    mantisa, exponente = f"{p:.1e}".split("e")
    return rf"${mantisa.replace('.', '{,}')}\times10^{{{int(exponente)}}}$"


def _en_orden(filas):
    """Las filas por tamaño y, dentro de cada uno, en el orden de ABREVIADA."""
    orden = list(ABREVIADA)
    return sorted(filas, key=lambda f: (int(f["n"]), orden.index(f["estrategia"])
                                        if f["estrategia"] in orden else len(orden)))


def tabla_resumen(filas):
    lineas = [CIFRAS, r"\begin{tabular}{rl rrrrr r}", r"\toprule",
              r"$n$ & estrategia & mediana & mínimo & máximo & desviación & media & \% sí \\",
              r"\midrule"]
    cuerpo = []
    anterior = None
    for f in _en_orden(filas):
        n = int(f["n"])
        if anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([
            str(n) if n != anterior else "", f["estrategia"],
            numero(f["mediana_ms"]), numero(f["minimo_ms"]), numero(f["maximo_ms"]),
            numero(f["desviacion_ms"]), numero(f["media_ms"]),
            porcentaje(f["porcentaje_si"]) if f["porcentaje_si"] != "" else "",
        ])
        anterior = n
    lineas += _cuerpo(cuerpo, range(2, 8))
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_dispersion(filas):
    """Rango, cuartiles, rango intercuartil, desviación y coeficiente de variación."""
    lineas = [CIFRAS, r"\begin{tabular}{rl rrrrr r}", r"\toprule",
              r"$n$ & estrategia & rango & $Q_1$ & $Q_3$ & $Q_3-Q_1$ & desviación & CV \\",
              r"\midrule"]
    cuerpo = []
    anterior = None
    for f in _en_orden(filas):
        n = int(f["n"])
        if anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([
            str(n) if n != anterior else "", f["estrategia"],
            numero(f["rango_ms"]), numero(f["q1_ms"]), numero(f["q3_ms"]),
            numero(f["rango_intercuartil_ms"]), numero(f["desviacion_ms"]),
            porcentaje(100 * float(f["coeficiente_variacion"])) + r"\,\%",
        ])
        anterior = n
    lineas += _cuerpo(cuerpo, range(2, 8))
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_significancia(filas, parejas):
    lineas = [CIFRAS, r"\begin{tabular}{rl rr ll}", r"\toprule",
              r"$n$ & A frente a B & mediana de $t_A/t_B$ & A más lenta & "
              r"$p$ (Wilcoxon) & $p$ (signos) \\",
              r"\midrule"]
    cuerpo = []
    anterior = None
    for f in sorted(filas, key=lambda f: int(f["n"])):
        if (f["a"], f["b"]) not in parejas:
            continue
        n = int(f["n"])
        if anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([
            str(n) if n != anterior else "",
            f"{ABREVIADA.get(f['a'], f['a'])} frente a {ABREVIADA.get(f['b'], f['b'])}",
            numero(f["mediana_razon_a_b"]),
            porcentaje(f["porcentaje_a_mas_lenta"]) + r"\,\%", valor_p(f["p"]),
            valor_p(f["p_signos"]) if f.get("p_signos", "") != "" else "",
        ])
        anterior = n
    # Los valores p mezclan 0,98 con $<10^{-16}$: van a la izquierda, sin rellenar.
    lineas += _cuerpo(cuerpo, [2, 3])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_aciertos(filas):
    lineas = [CIFRAS, r"\begin{tabular}{r rrr rr}", r"\toprule",
              r"$n$ & con partición & KK la encontró & aciertos & "
              # \makebox[0pt]: el título que abarca dos columnas no les impone su
              # ancho; si lo hiciera, \ancho calcularía mal el espacio y la tabla
              # se saldría del margen. \ancho deja de sobra para que quepa.
              r"\multicolumn{2}{c}{\makebox[0pt]{diferencia al fallar}} \\",
              r"\cmidrule(l){5-6}", r" & & & & mediana & máxima \\", r"\midrule"]
    cuerpo = [[
        f["n"], f["con_particion"], f["la_encontro"],
        porcentaje(f["porcentaje_aciertos"]) + r"\,\%" if f["porcentaje_aciertos"] else "",
        numero(f["mediana_diferencia_al_fallar"]) if f["mediana_diferencia_al_fallar"] else "",
        f["maxima_diferencia_al_fallar"],
    ] for f in filas]
    lineas += _cuerpo(cuerpo, range(1, 6))
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


PAREJAS = {("fuerza bruta", "backtracking"), ("fuerza bruta", "programación dinámica"),
           ("programación dinámica", "backtracking")}


def escribir(carpeta):
    carpeta = Path(carpeta)
    resumen = _leer(carpeta / "resumen.csv")
    escritos = {
        "tabla_resumen.tex": tabla_resumen(resumen),
        "tabla_dispersion.tex": tabla_dispersion(resumen),
        "tabla_significancia.tex": tabla_significancia(_leer(carpeta / "significancia.csv"), PAREJAS),
    }
    if (carpeta / "aciertos.csv").exists():
        escritos["tabla_aciertos.tex"] = tabla_aciertos(_leer(carpeta / "aciertos.csv"))
    for nombre, texto in escritos.items():
        (carpeta / nombre).write_text(texto + "\n", encoding="utf-8")
    return [carpeta / n for n in escritos]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Tablas LaTeX del informe.")
    parser.add_argument("carpeta", help="la carpeta de una familia, p. ej. resultados/dificil")
    args = parser.parse_args(argv)
    for ruta in escribir(args.carpeta):
        print(f"Escrita {ruta}")


if __name__ == "__main__":
    main()
