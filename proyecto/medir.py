"""
Medidor de tiempos: corre cada estrategia sobre cada instancia y guarda un CSV.

Uso (desde la carpeta del proyecto):

    python -m proyecto.medir --tamanos 4 8 12 16 --por-tamano 1000 --semilla 2026

Escribe resultados/tiempos.csv (una fila por estrategia e instancia) y, al
lado, tiempos.json con la máquina, la versión de Python y los parámetros, para
poder comparar dos máquinas como sugirió Aponte.

Decisiones de medición:
- time.perf_counter_ns: el reloj de mayor resolución de Python.
- El recolector de basura se apaga mientras corre cada llamado (como timeit),
  para que una pausa suya no caiga dentro de la medición de un solo algoritmo.
- Todas las estrategias corren seguidas sobre la MISMA instancia, así un
  cambio de carga de la máquina afecta a todas por igual.
- Con --repeticiones r > 1 se guarda el mínimo de las r corridas, que es el
  que menos ruido del sistema lleva.
"""

import argparse
import csv
import gc
import json
import os
import platform
import random
import sys
import time
from datetime import datetime
from pathlib import Path

from .instancias import generar_lote

COLUMNAS = ["instancia", "n", "semilla", "estrategia", "tiempo_ns", "valor"]


def medir_llamado(funcion, instancia, repeticiones=1):
    """
    Mide cuánto tarda funcion(instancia).

    Parámetros:
    funcion (callable): la estrategia.
    instancia: la instancia que recibe.
    repeticiones (int): cuántas veces se corre; se guarda la más rápida.

    Retorna:
    tuple: (tiempo_ns, resultado) con el menor tiempo y el resultado del llamado.
    """
    mejor = None
    resultado = None
    gc_estaba_activo = gc.isenabled()
    try:
        for _ in range(repeticiones):
            gc.disable()
            inicio = time.perf_counter_ns()
            resultado = funcion(instancia)
            fin = time.perf_counter_ns()
            if gc_estaba_activo:
                gc.enable()
            if mejor is None or fin - inicio < mejor:
                mejor = fin - inicio
    finally:
        if gc_estaba_activo:
            gc.enable()
    return mejor, resultado


def datos_maquina():
    """Lo que identifica la máquina y el intérprete en que se midió."""
    return {
        "plataforma": platform.platform(),
        "procesador": platform.processor() or platform.machine(),
        "nucleos": os.cpu_count(),
        "python": sys.version.split()[0],
        "implementacion": platform.python_implementation(),
    }


def medir(estrategias, lote, salida, repeticiones=1, parametros=None, avisar=print):
    """
    Corre todas las estrategias sobre todas las instancias y escribe el CSV.

    Parámetros:
    estrategias (list[Estrategia]): las del registro (proyecto/estrategias).
    lote (iterable): tuplas (id, n, semilla, instancia), como las de generar_lote.
    salida (str | Path): ruta del CSV. Se crea su carpeta si no existe.
    repeticiones (int): corridas por medición (ver medir_llamado).
    parametros (dict): lo que se quiera dejar en el .json de metadatos.
    avisar (callable): a dónde van los mensajes de progreso.

    Retorna:
    Path: la ruta del CSV escrito.

    Una estrategia que lanza NotImplementedError se quita del experimento y se
    avisa; una con n_max no se corre en instancias más grandes que ese tope.
    """
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    activas = list(estrategias)
    omitidas = {}
    filas = 0
    inicio = datetime.now()

    with salida.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for ident, n, semilla, instancia in lote:
            for estrategia in list(activas):
                if estrategia.n_max is not None and n > estrategia.n_max:
                    continue
                try:
                    tiempo, (valor, _solucion) = medir_llamado(
                        estrategia.resolver, instancia, repeticiones)
                except NotImplementedError as error:
                    activas.remove(estrategia)
                    omitidas[estrategia.nombre] = str(error)
                    avisar(f"Se omite «{estrategia.nombre}»: {error}")
                    continue
                escritor.writerow([ident, n, semilla, estrategia.nombre, tiempo, valor])
                filas += 1
            if (ident + 1) % 1000 == 0:
                avisar(f"{ident + 1} instancias medidas")

    metadatos = {
        "inicio": inicio.isoformat(timespec="seconds"),
        "fin": datetime.now().isoformat(timespec="seconds"),
        "maquina": datos_maquina(),
        "repeticiones": repeticiones,
        "filas": filas,
        "estrategias": [
            {"nombre": e.nombre, "tiempo": e.tiempo, "espacio": e.espacio,
             "n_max": e.n_max, "exacta": e.exacta}
            for e in estrategias
        ],
        "omitidas": omitidas,
        "parametros": parametros or {},
    }
    salida.with_suffix(".json").write_text(
        json.dumps(metadatos, ensure_ascii=False, indent=2), encoding="utf-8")
    return salida


def main(argv=None):
    from . import problema
    from .estrategias import ESTRATEGIAS

    parser = argparse.ArgumentParser(description="Mide los tiempos de todas las estrategias.")
    parser.add_argument("--tamanos", type=int, nargs="+", required=True,
                        help="valores de n del experimento")
    parser.add_argument("--por-tamano", type=int, default=1000,
                        help="instancias de cada tamaño (por defecto 1000)")
    parser.add_argument("--semilla", type=int, default=2026)
    parser.add_argument("--repeticiones", type=int, default=1)
    parser.add_argument("--salida", default="resultados/tiempos.csv")
    args = parser.parse_args(argv)

    try:  # antes de abrir el CSV, para no dejar uno vacío
        problema.generar_instancia(random.Random(0), args.tamanos[0])
    except NotImplementedError as error:
        sys.exit(f"No se puede medir todavía: {error}")

    lote = generar_lote(problema.generar_instancia, args.tamanos, args.por_tamano, args.semilla)
    ruta = medir(ESTRATEGIAS, lote, args.salida, args.repeticiones, parametros=vars(args))
    print(f"Listo: {ruta}")


if __name__ == "__main__":
    main()
