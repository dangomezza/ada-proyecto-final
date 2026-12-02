"""
El mismo experimento en otro lenguaje: las cuatro estrategias en C (c/partition.c).

    python -m proyecto.lenguaje_c             # compila, mide y compara con Python
    python -m proyecto.lenguaje_c --analizar  # solo compara lo ya medido

Usa las instancias de tiempos.csv, regeneradas desde su semilla, con los mismos
topes de n. Escribe tiempos_c.csv, tiempos_c.json, lenguajes.csv y
tabla_lenguajes.tex en la carpeta de cada familia.
"""

import argparse
import csv
import json
import statistics
import subprocess
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import tablas
from .estadisticas import escribir_csv, leer_tiempos
from .estrategias import ESTRATEGIAS
from .experimento import CARPETA, FAMILIAS
from .instancias import instancia_desde_semilla
from .medir import datos_maquina, generador_con_maximo

FUENTE = Path(__file__).resolve().parent.parent / "c" / "partition.c"
BANDERAS = ["-O2", "-std=c11"]
COLUMNAS_C = ["instancia", "n", "semilla", "estrategia", "tiempo_ms", "valor", "repeticiones"]
COLUMNAS_LENGUAJES = ["n", "estrategia", "pares", "mediana_python_ms", "mediana_c_ms",
                      "q1_c_ms", "q3_c_ms", "desviacion_c_ms", "mediana_razon"]
NUMERO = {e.nombre: i for i, e in enumerate(ESTRATEGIAS)}


def compilar(carpeta):
    """Compila c/partition.c en esa carpeta y retorna la ruta del programa."""
    programa = Path(carpeta) / "partition"
    subprocess.run(["cc", *BANDERAS, "-o", str(programa), str(FUENTE)], check=True)
    return programa


def ejecutar(programa, casos):
    """Corre los casos (estrategia, números); retorna (tiempo_ms, valor, repeticiones) de cada uno."""
    entrada = "".join(f"{NUMERO[e]} {len(a)} {' '.join(map(str, a))}\n" for e, a in casos)
    salida = subprocess.run([str(programa)], input=entrada, text=True, check=True,
                            capture_output=True).stdout
    resultados = []
    for linea in salida.splitlines():
        tiempo, valor, repeticiones = linea.split()
        resultados.append((float(tiempo), valor == "1", int(repeticiones)))
    if len(resultados) != len(casos):
        raise RuntimeError(f"C devolvió {len(resultados)} resultados de {len(casos)}")
    return resultados


def correr(nombre, avisar=print):
    """Mide la familia en C y comprueba que cada respuesta sea la de Python."""
    carpeta = CARPETA / nombre
    generador = generador_con_maximo(FAMILIAS[nombre]["maximo"])
    filas = leer_tiempos(carpeta / "tiempos.csv")
    casos, vistas = [], {}
    for f in filas:
        if f["instancia"] not in vistas:
            vistas[f["instancia"]] = instancia_desde_semilla(generador, f["n"], int(f["semilla"]))
        casos.append((f["estrategia"], vistas[f["instancia"]]))
    inicio = datetime.now()
    with tempfile.TemporaryDirectory() as temporal:
        resultados = ejecutar(compilar(temporal), casos)
    fin = datetime.now()

    nuevas = []
    for f, (tiempo, valor, repeticiones) in zip(filas, resultados):
        if str(valor) != f["valor"]:
            raise RuntimeError(f"C y Python difieren en la instancia {f['instancia']}, {f['estrategia']}")
        nuevas.append({"instancia": f["instancia"], "n": f["n"], "semilla": f["semilla"],
                       "estrategia": f["estrategia"], "tiempo_ms": f"{tiempo:.9f}", "valor": valor,
                       "repeticiones": repeticiones})
    escribir_csv(nuevas, COLUMNAS_C, carpeta / "tiempos_c.csv")
    version = subprocess.run(["cc", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    (carpeta / "tiempos_c.json").write_text(json.dumps({
        "inicio": inicio.isoformat(timespec="seconds"), "fin": fin.isoformat(timespec="seconds"),
        "maquina": datos_maquina(), "compilador": version, "banderas": BANDERAS,
        "instrumento": "clock_gettime_nsec_np(CLOCK_UPTIME_RAW), promedio de repeticiones",
        "filas": len(nuevas),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    avisar(f"{nombre}: {len(nuevas)} mediciones en C; todas las respuestas coinciden con Python")


def comparar(filas_python, filas_c):
    """Por tamaño y estrategia: medianas de los dos lenguajes y razón Python/C por instancia."""
    python = {(f["instancia"], f["estrategia"]): f["tiempo_ms"] for f in filas_python}
    grupos = defaultdict(list)
    for f in filas_c:
        grupos[(f["n"], f["estrategia"])].append((python[(f["instancia"], f["estrategia"])], f["tiempo_ms"]))
    salida = []
    for (n, estrategia), pares in grupos.items():
        en_c = [c for _, c in pares]
        q1, _, q3 = statistics.quantiles(en_c, n=4)
        salida.append({
            "n": n, "estrategia": estrategia, "pares": len(pares),
            "mediana_python_ms": statistics.median(p for p, _ in pares),
            "mediana_c_ms": statistics.median(en_c), "q1_c_ms": q1, "q3_c_ms": q3,
            "desviacion_c_ms": statistics.stdev(en_c),
            "mediana_razon": statistics.median(p / c for p, c in pares),
        })
    return salida


def tabla_lenguajes(filas):
    lineas = [tablas.CIFRAS, r"\begin{tabular}{rl rr r}", r"\toprule",
              r"$n$ & estrategia & Python (ms) & C (ms) & Python / C \\", r"\midrule"]
    cuerpo, anterior = [], None
    for f in filas:
        if anterior is not None and f["n"] != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([str(f["n"]) if f["n"] != anterior else "", f["estrategia"],
                       tablas.numero(f["mediana_python_ms"]), tablas.numero(f["mediana_c_ms"]),
                       tablas.numero(f["mediana_razon"])])
        anterior = f["n"]
    lineas += tablas._cuerpo(cuerpo, [2, 3, 4])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def analizar(nombre):
    carpeta = CARPETA / nombre
    filas = comparar(leer_tiempos(carpeta / "tiempos.csv"), leer_tiempos(carpeta / "tiempos_c.csv"))
    escribir_csv(filas, COLUMNAS_LENGUAJES, carpeta / "lenguajes.csv")
    (carpeta / "tabla_lenguajes.tex").write_text(tabla_lenguajes(filas) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Las cuatro estrategias en C, frente a Python.")
    parser.add_argument("--analizar", action="store_true", help="no mide: solo compara")
    parser.add_argument("--familia", choices=sorted(FAMILIAS), action="append")
    args = parser.parse_args(argv)
    for nombre in args.familia or FAMILIAS:
        if not args.analizar:
            correr(nombre)
        analizar(nombre)


if __name__ == "__main__":
    main()
