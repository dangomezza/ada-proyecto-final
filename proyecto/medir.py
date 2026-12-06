"""
Medidor de tiempos: corre cada estrategia sobre cada instancia y guarda un CSV.

Uso (desde la carpeta del proyecto):

    python -m proyecto.medir --tamanos 4 8 12 16 --por-tamano 1000 --semilla 2026
    python -m proyecto.medir --tamanos 8 12 16 --maximo 2^n --tope "fuerza bruta=16"
    python -m proyecto.medir --tamanos 4 8 12 --semilla-orden 7   # orden aleatorio

Para correr el experimento completo del informe, con sus dos familias de
instancias, está proyecto.experimento.

Escribe resultados/a-medida/tiempos.csv (una fila por estrategia e instancia;
se cambia con --salida) y, al lado, tiempos.json con la máquina, las versiones
de Python y de las librerías y los parámetros, para poder comparar dos
máquinas. La carpeta por defecto no es la del experimento del informe, para no
pisar sus datos.

Decisiones de medición:
- El instrumento es la clase Timer de Real Python (proyecto/timer.py), en su forma
  1, start/stop: se guarda CADA medición, no la suma acumulada de Timer.timers.
  Por dentro usa time.perf_counter.
- Tiempos en milisegundos.
- Todas las estrategias corren seguidas sobre la MISMA instancia, así un cambio
  de carga de la máquina afecta a todas por igual y se pueden comparar por
  parejas.
- Con --semilla-orden el orden de medición es aleatorio (y reproducible): las
  instancias de todos los tamaños se barajan juntas y, dentro de cada
  instancia, sus estrategias corren seguidas en un orden barajado. Así una
  pausa del sistema o el calentamiento de la máquina no caen siempre sobre el
  mismo tamaño ni sobre la misma estrategia. El CSV conserva el orden del lote
  y del registro; la columna «orden» dice en qué posición se midió cada fila.
- Ninguna estrategia modifica la instancia (es una tupla), así que no hace
  falta copiarla antes de cada llamado.
- El recolector de basura se apaga mientras corre cada llamado (como hace
  timeit), para que una pausa suya no caiga dentro de un solo algoritmo.
- Con --repeticiones r > 1 se guarda el mínimo de las r corridas, el que menos
  ruido del sistema lleva. El experimento del informe usa r = 1: cada
  instancia es distinta y la variación entre instancias es lo que se estudia.
"""

import argparse
import csv
import dataclasses
import gc
import json
import os
import platform
import random
import subprocess
import sys
from datetime import datetime
from functools import partial
from importlib import metadata
from pathlib import Path

from .instancias import generar_lote
from .timer import Timer

COLUMNAS = ["instancia", "n", "semilla", "estrategia", "tiempo_ms", "valor", "diferencia",
            "orden"]


def medir_llamado(funcion, instancia, repeticiones=1):
    """Mide funcion(instancia) con start y stop del Timer.

    Si hay más de una repetición, devuelve el tiempo mínimo en milisegundos
    y el resultado de esa llamada.
    """
    mejor = None
    resultado = None
    gc_estaba_activo = gc.isenabled()
    try:
        for _ in range(repeticiones):
            reloj = Timer(logger=None)       # Un Timer sin nombre evita acumular los tiempos en Timer.timers.
            gc.disable()
            reloj.start()
            resultado = funcion(instancia)
            segundos = reloj.stop()
            if gc_estaba_activo:
                gc.enable()
            if mejor is None or segundos < mejor:
                mejor = segundos
    finally:
        if gc_estaba_activo:
            gc.enable()
    return mejor * 1000, resultado


def diferencia_de(instancia, solucion):
    """Devuelve |suma del primer lado - suma del segundo| del reparto.

    Devuelve None si falta el reparto o si la instancia no es una tupla
    de números. Permite medir el error de Karmarkar-Karp cuando responde no.
    """
    if solucion is None:
        return None
    try:
        primero = sum(instancia[i] for i in solucion)
        return abs(sum(instancia) - 2 * primero)
    except TypeError:
        return None


def _consultar(*comando):
    """La salida de un comando del sistema, o None si no existe o falla."""
    try:
        return subprocess.run(comando, capture_output=True, text=True, timeout=5,
                              check=True).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _nombre_procesador():
    """El modelo del procesador («Apple M5»). platform.processor() en macOS solo dice «arm»."""
    if sys.platform == "darwin":
        nombre = _consultar("sysctl", "-n", "machdep.cpu.brand_string")
        if nombre:
            return nombre
    if sys.platform.startswith("linux"):
        try:
            for linea in Path("/proc/cpuinfo").read_text().splitlines():
                if linea.startswith("model name"):
                    return linea.split(":", 1)[1].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine()


def _memoria_gb():
    """La memoria RAM total en GB, o None si no se puede saber."""
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        return None


def _versiones(paquetes=("matplotlib", "numpy", "pytest")):
    """La versión instalada de cada librería (None si no está)."""
    versiones = {}
    for paquete in paquetes:
        try:
            versiones[paquete] = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            versiones[paquete] = None
    return versiones


def datos_maquina():
    """Lo que identifica la máquina, el intérprete y las librerías con que se midió."""
    return {
        "plataforma": platform.platform(),
        "procesador": _nombre_procesador(),
        "arquitectura": platform.machine(),
        "nucleos": os.cpu_count(),
        "memoria_gb": _memoria_gb(),
        "python": sys.version.split()[0],
        "implementacion": platform.python_implementation(),
        "compilador": platform.python_compiler(),
        "librerias": _versiones(),
    }


COMO_ALEATORIO = ("instancias barajadas entre todos los tamaños; dentro de cada instancia, "
                  "estrategias seguidas en orden barajado")
COMO_FIJO = ("instancias en el orden del lote (tamaños crecientes); dentro de cada instancia, "
             "estrategias seguidas en el orden del registro")


def medir(estrategias, lote, salida, repeticiones=1, parametros=None, avisar=print,
          semilla_orden=None):
    """Mide las estrategias sobre un lote de (id, n, semilla, instancia) y devuelve la ruta del CSV.

    semilla_orden baraja el lote y, en cada instancia, el orden de las
    estrategias. Con None usa el orden del lote y del registro. Cada
    instancia conserva sus llamadas consecutivas. La columna «orden»
    guarda la posición de cada llamada (0, 1, 2…).

    Durante la medición, el CSV guarda las filas en orden de ejecución
    para conservar resultados parciales. Al terminar, las ordena por lote
    y estrategia. parametros se guarda en los metadatos y avisar recibe
    el progreso. Omite las instancias sobre n_max y retira del experimento
    las estrategias que lancen NotImplementedError.
    """
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    estrategias = list(estrategias)
    posicion_registro = {e.nombre: i for i, e in enumerate(estrategias)}
    activas = list(estrategias)
    omitidas = {}
    inicio = datetime.now()

    # Barajar el lote requiere guardar sus instancias en memoria.
    lote = list(enumerate(lote))
    rng = None
    if semilla_orden is not None:
        rng = random.Random(semilla_orden)
        rng.shuffle(lote)
    total = len(lote)
    decimo_avisado = 0
    como = f"aleatorio (semilla {semilla_orden})" if rng is not None else "del lote"
    avisar(f"{datetime.now():%H:%M:%S}  {total} instancias, orden {como}")

    filas = []
    with salida.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for hechas, (lugar, (ident, n, semilla, instancia)) in enumerate(lote, start=1):
            # Se incluyen las estrategias omitidas para mantener reproducible el sorteo.
            candidatas = [e for e in estrategias if e.n_max is None or n <= e.n_max]
            if rng is not None:
                candidatas = rng.sample(candidatas, len(candidatas))
            for estrategia in candidatas:
                if estrategia not in activas:
                    continue
                try:
                    tiempo, (valor, solucion) = medir_llamado(
                        estrategia.resolver, instancia, repeticiones)
                except NotImplementedError as error:
                    activas.remove(estrategia)
                    omitidas[estrategia.nombre] = str(error)
                    avisar(f"Se omite «{estrategia.nombre}»: {error}")
                    continue
                diferencia = diferencia_de(instancia, solucion)
                fila = [ident, n, semilla, estrategia.nombre, f"{tiempo:.6f}", valor,
                        "" if diferencia is None else diferencia, len(filas)]
                escritor.writerow(fila)
                filas.append((lugar, posicion_registro[estrategia.nombre], fila))
            archivo.flush()
            if hechas * 10 // total > decimo_avisado:
                decimo_avisado = hechas * 10 // total
                avisar(f"{datetime.now():%H:%M:%S}  {10 * decimo_avisado} % "
                       f"({hechas} de {total} instancias)")

    if rng is not None:
        filas.sort(key=lambda f: (f[0], f[1]))
        temporal = salida.with_name(salida.name + ".tmp")
        with temporal.open("w", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(COLUMNAS)
            escritor.writerows(f[2] for f in filas)
        os.replace(temporal, salida)

    metadatos = {
        "inicio": inicio.isoformat(timespec="seconds"),
        "fin": datetime.now().isoformat(timespec="seconds"),
        "maquina": datos_maquina(),
        "instrumento": "proyecto.timer.Timer (forma start/stop, time.perf_counter), en ms",
        "repeticiones": repeticiones,
        "filas": len(filas),
        "orden": {
            "aleatorio": rng is not None,
            "semilla": semilla_orden,
            "como": COMO_ALEATORIO if rng is not None else COMO_FIJO,
            "csv": "filas en el orden del lote y del registro; la columna «orden» da la "
                   "posición de cada llamado en la secuencia real de medición",
        },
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


def con_topes(estrategias, topes):
    """Copia las estrategias con los n_max indicados en topes. Las demás conservan su tope."""
    desconocidas = set(topes) - {e.nombre for e in estrategias}
    if desconocidas:
        raise ValueError(f"estrategias desconocidas en los topes: {sorted(desconocidas)}")
    return [dataclasses.replace(e, n_max=topes[e.nombre]) if e.nombre in topes else e
            for e in estrategias]


def generador_con_maximo(maximo):
    """
    El generador de instancias con el máximo pedido.

    Parámetros:
    maximo (str): un entero («1000») o «2^n» (cada número tiene hasta n bits:
                  las instancias difíciles de Mertens y Hayes).
    """
    from . import problema

    if maximo == "2^n":
        return lambda rng, n: problema.generar_instancia(rng, n, maximo=max(2, 2 ** n))
    return partial(problema.generar_instancia, maximo=int(maximo))


def main(argv=None):
    from .estrategias import ESTRATEGIAS

    parser = argparse.ArgumentParser(description="Mide los tiempos de todas las estrategias.")
    parser.add_argument("--tamanos", type=int, nargs="+", required=True,
                        help="valores de n del experimento")
    parser.add_argument("--por-tamano", type=int, default=1000,
                        help="instancias de cada tamaño (por defecto 1000)")
    parser.add_argument("--maximo", default="1000",
                        help="valor máximo de cada número: un entero o «2^n» (por defecto 1000)")
    parser.add_argument("--tope", action="append", default=[], metavar="ESTRATEGIA=N",
                        help="mayor n con que se corre esa estrategia; se puede repetir")
    parser.add_argument("--semilla", type=int, default=2026)
    parser.add_argument("--repeticiones", type=int, default=1)
    parser.add_argument("--semilla-orden", type=int, default=None,
                        help="baraja el orden de medición con esta semilla (instancias de todos "
                             "los tamaños y, dentro de cada una, sus estrategias); sin ella, se "
                             "mide en el orden del lote")
    parser.add_argument("--salida", default="resultados/a-medida/tiempos.csv",
                        help="ruta del CSV (por defecto resultados/a-medida/tiempos.csv)")
    args = parser.parse_args(argv)

    topes = {}
    for texto in args.tope:
        nombre, _, valor = texto.rpartition("=")
        topes[nombre.strip()] = int(valor)

    generador = generador_con_maximo(args.maximo)
    try:  # antes de abrir el CSV, para no dejar uno vacío
        generador(random.Random(0), args.tamanos[0])
    except NotImplementedError as error:
        sys.exit(f"No se puede medir todavía: {error}")

    lote = generar_lote(generador, args.tamanos, args.por_tamano, args.semilla)
    ruta = medir(con_topes(ESTRATEGIAS, topes), lote, args.salida, args.repeticiones,
                 parametros=vars(args), semilla_orden=args.semilla_orden)
    print(f"Listo: {ruta}")


if __name__ == "__main__":
    main()
