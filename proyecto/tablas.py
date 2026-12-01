"""
Tablas en LaTeX para el informe, escritas desde los CSV del experimento: así
ninguna cifra del informe se copia a mano.

Uso:

    python -m proyecto.tablas resultados/dificil

Lee resumen.csv, significancia.csv y aciertos.csv de esa carpeta (los escribe
proyecto.estadisticas) y deja allí tabla_resumen.tex, tabla_crecimiento.tex,
tabla_significancia.tex y tabla_aciertos.tex. Decimales con coma.
"""

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

ABREVIADA = {"fuerza bruta": "FB", "programación dinámica": "PD",
             "backtracking": "BT", "voraz LPT": "LPT"}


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


def valor_p(p):
    p = float(p)
    if p < 1e-16:
        return r"$<10^{-16}$"
    if p >= 0.001:
        return numero(p, 2)
    mantisa, exponente = f"{p:.1e}".split("e")
    return rf"${mantisa.replace('.', '{,}')}\times10^{{{int(exponente)}}}$"


def tabla_resumen(filas):
    lineas = [r"\begin{tabular}{@{}rl rrrrr r@{}}", r"\toprule",
              r"$n$ & estrategia & mediana & mínimo & máximo & desviación & media & \% sí \\",
              r"\midrule"]
    anterior = None
    for f in sorted(filas, key=lambda f: (int(f["n"]), list(ABREVIADA).index(f["estrategia"])
                                          if f["estrategia"] in ABREVIADA else 9)):
        n = int(f["n"])
        if anterior is not None and n != anterior:
            lineas.append(r"\addlinespace[2pt]")
        lineas.append(" & ".join([
            str(n) if n != anterior else "", f["estrategia"],
            numero(f["mediana_ms"]), numero(f["minimo_ms"]), numero(f["maximo_ms"]),
            numero(f["desviacion_ms"]), numero(f["media_ms"]),
            numero(f["porcentaje_si"], 3) if f["porcentaje_si"] != "" else "",
        ]) + r" \\")
        anterior = n
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_crecimiento(filas):
    """Cuántas veces crece la mediana cuando n sube un paso, por estrategia."""
    medianas = defaultdict(dict)
    for f in filas:
        medianas[f["estrategia"]][int(f["n"])] = float(f["mediana_ms"])
    estrategias = [e for e in ABREVIADA if e in medianas]
    tamanos = sorted({n for m in medianas.values() for n in m})
    lineas = [r"\begin{tabular}{@{}l" + "r" * len(estrategias) + "@{}}", r"\toprule",
              "de $n$ a $n'$ & " + " & ".join(estrategias) + r" \\", r"\midrule"]
    for a, b in zip(tamanos, tamanos[1:]):
        celdas = []
        for e in estrategias:
            m = medianas[e]
            celdas.append(rf"$\times${numero(m[b] / m[a], 2)}" if a in m and b in m and m[a] > 0 else "")
        lineas.append(f"{a} $\\to$ {b} & " + " & ".join(celdas) + r" \\")
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_significancia(filas, parejas):
    lineas = [r"\begin{tabular}{@{}rl rrrl@{}}", r"\toprule",
              r"$n$ & A frente a B & pares & mediana de $t_A/t_B$ & A más lenta & valor $p$ \\",
              r"\midrule"]
    anterior = None
    for f in sorted(filas, key=lambda f: int(f["n"])):
        if (f["a"], f["b"]) not in parejas:
            continue
        n = int(f["n"])
        if anterior is not None and n != anterior:
            lineas.append(r"\addlinespace[2pt]")
        lineas.append(" & ".join([
            str(n) if n != anterior else "",
            f"{ABREVIADA.get(f['a'], f['a'])} frente a {ABREVIADA.get(f['b'], f['b'])}",
            f["pares"], numero(f["mediana_razon_a_b"]),
            numero(f["porcentaje_a_mas_lenta"], 3) + r"\,\%", valor_p(f["p"]),
        ]) + r" \\")
        anterior = n
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def tabla_aciertos(filas):
    lineas = [r"\begin{tabular}{@{}r rrr rr@{}}", r"\toprule",
              r"$n$ & con partición & LPT la encontró & aciertos & "
              r"\multicolumn{2}{c}{diferencia al fallar} \\",
              r"\cmidrule(l){5-6}", r" & & & & mediana & máxima \\", r"\midrule"]
    for f in filas:
        lineas.append(" & ".join([
            f["n"], f["con_particion"], f["la_encontro"],
            numero(f["porcentaje_aciertos"], 3) + r"\,\%" if f["porcentaje_aciertos"] else "",
            numero(f["mediana_diferencia_al_fallar"]) if f["mediana_diferencia_al_fallar"] else "",
            f["maxima_diferencia_al_fallar"],
        ]) + r" \\")
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


PAREJAS = {("fuerza bruta", "backtracking"), ("fuerza bruta", "programación dinámica"),
           ("programación dinámica", "backtracking")}


def escribir(carpeta):
    carpeta = Path(carpeta)
    resumen = _leer(carpeta / "resumen.csv")
    escritos = {
        "tabla_resumen.tex": tabla_resumen(resumen),
        "tabla_crecimiento.tex": tabla_crecimiento(resumen),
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
