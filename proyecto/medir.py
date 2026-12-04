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
de Python y de las librerías y los parámetros, para poder comparar dos máquinas
como sugirió Aponte. La carpeta por defecto no es la del experimento del
informe, para no pisar sus datos.

Decisiones de medición (contrastadas con la clase del 20-nov):
- El instrumento es la clase Timer de Aponte (proyecto/timer.py), en su forma
  1, start/stop: se guarda CADA medición, no la suma acumulada de Timer.timers,
  y sirve también para el backtracking, que es recursivo (con el decorador
  saltaría TimerError). Por dentro usa time.perf_counter.
- Tiempos en milisegundos, como pidió Aponte en el correo del 15-nov.
- Todas las estrategias corren seguidas sobre la MISMA instancia (en la clase:
  «las mismas listas para los dos algoritmos»), así un cambio de carga de la
  máquina afecta a todas por igual y se pueden comparar por parejas.
- Con --semilla-orden el orden de medición es aleatorio (y reproducible): las
  instancias de todos los tamaños se barajan juntas y, dentro de cada
  instancia, sus estrategias corren seguidas en un orden barajado. Así una
  pausa del sistema o el calentamiento de la máquina no caen siempre sobre el
  mismo tamaño ni sobre la misma estrategia. El CSV conserva el orden del lote
  y del registro; la columna «orden» dice en qué posición se midió cada fila.
- Ninguna estrategia modifica la instancia (es una tupla), así que no hace
  falta la copia que exigían los ordenamientos en el sitio del taller.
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
    """
    Mide cuánto tarda funcion(instancia), con el Timer en su forma start/stop.

    Parámetros:
    funcion (callable): la estrategia.
    instancia: la instancia que recibe.
    repeticiones (int): cuántas veces se corre; se guarda la más rápida.

    Retorna:
    tuple: (tiempo_ms, resultado) con el menor tiempo en milisegundos y el
    resultado del llamado.
    """
    mejor = None
    resultado = None
    gc_estaba_activo = gc.isenabled()
    try:
        for _ in range(repeticiones):
            reloj = Timer(logger=None)       # sin nombre: no acumula en Timer.timers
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
    """
    |suma del primer lado - suma del segundo| de la partición que se devolvió,
    o None si la estrategia no devolvió partición. Sirve para ver qué tan cerca
    quedó Karmarkar-Karp cuando falla. Si la instancia no es una tupla de números
    (las pruebas de la tubería usan un problema de juguete), también None.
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
    """
    Corre todas las estrategias sobre todas las instancias y escribe el CSV.

    Parámetros:
    estrategias (list[Estrategia]): las del registro (proyecto/estrategias).
    lote (iterable): tuplas (id, n, semilla, instancia), como las de generar_lote.
    salida (str | Path): ruta del CSV. Se crea su carpeta si no existe.
    repeticiones (int): corridas por medición (ver medir_llamado).
    parametros (dict): lo que se quiera dejar en el .json de metadatos.
    avisar (callable): a dónde van los mensajes de progreso.
    semilla_orden (int | None): si es un entero, el orden de medición se
        baraja con random.Random(semilla_orden), un generador aparte del de
        las instancias: primero el orden de las instancias de todo el lote
        (así los tamaños quedan intercalados) y luego, instancia por
        instancia, el orden de sus estrategias, que siguen corriendo una tras
        otra sobre la misma instancia. Con None se mide en el orden del lote
        y del registro.

    Retorna:
    Path: la ruta del CSV escrito.

    El CSV queda siempre en el orden del lote y, dentro de cada instancia, en
    el del registro, aunque se haya medido en otro: así los programas que lo
    leen (estadísticas, gráficas, tablas, C) ven las filas como siempre. La
    columna «orden» (0, 1, 2…) es la posición de cada llamado en la secuencia
    real de medición; los llamados de una misma instancia tienen posiciones
    consecutivas. Mientras se mide, el CSV se va escribiendo en el orden de
    medición (para no perder lo medido si algo falla) y al final se reescribe.

    Una estrategia que lanza NotImplementedError se quita del experimento y se
    avisa (ese llamado no recibe posición); una con n_max no se corre en
    instancias más grandes que ese tope.
    """
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    estrategias = list(estrategias)
    posicion_registro = {e.nombre: i for i, e in enumerate(estrategias)}
    activas = list(estrategias)
    omitidas = {}
    inicio = datetime.now()

    # Con orden aleatorio hace falta el lote entero en memoria para barajarlo
    # (unas decenas de miles de tuplas pequeñas: unos pocos MB).
    lote = list(enumerate(lote))           # (posición en el lote, (id, n, semilla, instancia))
    rng = None
    if semilla_orden is not None:
        rng = random.Random(semilla_orden)
        rng.shuffle(lote)
    total = len(lote)
    decimo_avisado = 0
    como = f"aleatorio (semilla {semilla_orden})" if rng is not None else "del lote"
    avisar(f"{datetime.now():%H:%M:%S}  {total} instancias, orden {como}")

    filas = []                             # (posición en el lote, posición en el registro, fila)
    with salida.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for hechas, (lugar, (ident, n, semilla, instancia)) in enumerate(lote, start=1):
            # El orden se sortea entre todas las que corren con este n, aunque
            # alguna se haya omitido: así el sorteo no depende de las omisiones.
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
    """
    Copia de las estrategias con otros n_max.

    Parámetros:
    estrategias (list[Estrategia]): las del registro.
    topes (dict[str, int | None]): nombre -> nuevo n_max. Las que no aparecen
                                    quedan como estaban.
    """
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
