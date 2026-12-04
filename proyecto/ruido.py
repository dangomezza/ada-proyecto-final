"""
Experimento complementario de ruido: cuánto varía el tiempo al repetir la
MISMA medición, cuánto cuesta el propio Timer y si el orden de las
estrategias cambia algo.

    python -m proyecto.ruido                  # las dos familias
    python -m proyecto.ruido --analizar       # solo el resumen y la tabla

El experimento principal mide cada instancia una vez, en un orden barajado
con semilla fija (medir.medir). Este no lo repite ni toca sus archivos: toma las
primeras INSTANCIAS instancias de cada tamaño (las mismas semillas de
tiempos.csv, con los mismos topes) y las mide RONDAS veces cada una. En cada
ronda las estrategias corren en un orden al azar (semilla fija), con el mismo
medidor del experimento (medir.medir_llamado: Timer start/stop y recolector de
basura apagado). Debe correr con la máquina sin otra carga: es una medición de
tiempo, en un solo proceso.

Escribe en resultados/<familia>/:
- ruido.csv: instancia, n, semilla, estrategia, ronda, posicion (1 = corrió
  primera en su ronda), tiempo_ms.
- ruido.json: la máquina, el costo del Timer (TIMER_VACIOS llamadas vacías) y
  los parámetros.
- ruido_resumen.csv y tabla_ruido.tex, por estrategia y tamaño:
  · cv_repeticiones: mediana, entre instancias, del coeficiente de variación
    (desviación / media) de las RONDAS mediciones de una misma instancia;
  · cv_instancias: coeficiente de variación de las medianas por instancia,
    es decir, cuánto cambia el tiempo de una instancia a otra;
  · razon_principal: mediana, entre instancias, de (mediana de las rondas /
    la única medición de tiempos.csv); cerca de 1, la medición única no está
    sesgada;
  · mediana_ms: la mediana de todas las mediciones de ese tamaño.
- ruido_orden.csv: por tamaño, estrategia y estrategia que corrió justo antes
  en la misma ronda («primera de la ronda» si no hubo otra antes en esa ronda,
  aunque la ronda anterior acabe de terminar), cuántas mediciones hay y su
  mediana. Muestra si una estrategia tarda distinto según lo que corrió antes;
  no dice por qué.
"""

import argparse
import csv
import json
import random
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import tablas
from .estrategias import ESTRATEGIAS
from .experimento import CARPETA, FAMILIAS
from .instancias import generar_lote
from .medir import con_topes, datos_maquina, generador_con_maximo, medir_llamado

INSTANCIAS = 30
RONDAS = 10
TIMER_VACIOS = 10_000
SEMILLA_ORDEN = 1209
COLUMNAS = ["instancia", "n", "semilla", "estrategia", "ronda", "posicion", "tiempo_ms"]


def _vacia(_instancia):
    return False, None


def costo_del_timer(veces=TIMER_VACIOS):
    """Tiempos (ms) de medir_llamado sobre una función que no hace nada."""
    return [medir_llamado(_vacia, ())[0] for _ in range(veces)]


def correr(nombre_familia, avisar=print):
    """Mide la familia con repeticiones y escribe ruido.csv y ruido.json."""
    familia = FAMILIAS[nombre_familia]
    carpeta = CARPETA / nombre_familia
    estrategias = con_topes(ESTRATEGIAS, familia["topes"])
    lote = generar_lote(generador_con_maximo(familia["maximo"]), familia["tamanos"],
                        familia["por_tamano"], familia["semilla"])
    rng = random.Random(SEMILLA_ORDEN)
    inicio = datetime.now()
    vacios = costo_del_timer()
    vistas = defaultdict(int)
    filas = []
    n_anterior = None
    for ident, n, semilla, instancia in lote:
        vistas[n] += 1
        if vistas[n] > INSTANCIAS:
            continue
        if n != n_anterior:
            avisar(f"{datetime.now():%H:%M:%S}  n = {n}")
            n_anterior = n
        activas = [e for e in estrategias if e.n_max is None or n <= e.n_max]
        for ronda in range(1, RONDAS + 1):
            orden = rng.sample(activas, len(activas))
            for posicion, estrategia in enumerate(orden, start=1):
                tiempo, _ = medir_llamado(estrategia.resolver, instancia)
                filas.append([ident, n, semilla, estrategia.nombre, ronda, posicion, f"{tiempo:.6f}"])
    with (carpeta / "ruido.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        escritor.writerows(filas)
    metadatos = {
        "inicio": inicio.isoformat(timespec="seconds"),
        "fin": datetime.now().isoformat(timespec="seconds"),
        "maquina": datos_maquina(),
        "instrumento": "proyecto.medir.medir_llamado (Timer start/stop, gc apagado), en ms",
        "instancias_por_tamano": INSTANCIAS, "rondas": RONDAS, "semilla_orden": SEMILLA_ORDEN,
        "timer_vacio_ms": {
            "llamadas": len(vacios), "mediana": statistics.median(vacios),
            "minimo": min(vacios), "maximo": max(vacios),
            "percentil_95": sorted(vacios)[int(0.95 * len(vacios)) - 1],
        },
        "filas": len(filas),
    }
    (carpeta / "ruido.json").write_text(json.dumps(metadatos, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    return carpeta / "ruido.csv"


COLUMNAS_RESUMEN = ["estrategia", "n", "instancias", "mediana_ms", "cv_repeticiones",
                    "cv_instancias", "razon_principal"]


def _cv(valores):
    media = statistics.fmean(valores)
    return statistics.stdev(valores) / media if len(valores) > 1 and media > 0 else 0.0


def resumir(carpeta):
    carpeta = Path(carpeta)
    with (carpeta / "tiempos.csv").open(newline="", encoding="utf-8") as archivo:
        principal = {(f["instancia"], f["estrategia"]): float(f["tiempo_ms"])
                     for f in csv.DictReader(archivo)}
    rondas = defaultdict(list)
    with (carpeta / "ruido.csv").open(newline="", encoding="utf-8") as archivo:
        for f in csv.DictReader(archivo):
            rondas[(f["estrategia"], int(f["n"]), f["instancia"])].append(float(f["tiempo_ms"]))
    por_grupo = defaultdict(dict)
    for (estrategia, n, instancia), tiempos in rondas.items():
        por_grupo[(estrategia, n)][instancia] = tiempos
    orden = [e.nombre for e in ESTRATEGIAS]
    resumen = []
    for (estrategia, n), instancias in sorted(por_grupo.items(),
                                              key=lambda g: (orden.index(g[0][0]), g[0][1])):
        medianas = [statistics.median(t) for t in instancias.values()]
        resumen.append({
            "estrategia": estrategia, "n": n, "instancias": len(instancias),
            "mediana_ms": statistics.median([x for t in instancias.values() for x in t]),
            "cv_repeticiones": statistics.median(_cv(t) for t in instancias.values()),
            "cv_instancias": _cv(medianas),
            "razon_principal": statistics.median(
                statistics.median(t) / principal[(i, estrategia)] for i, t in instancias.items()),
        })
    with (carpeta / "ruido_resumen.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_RESUMEN)
        escritor.writeheader()
        escritor.writerows(resumen)
    return resumen


COLUMNAS_ORDEN = ["n", "estrategia", "anterior", "mediciones", "mediana_ms"]


def por_anterior(carpeta):
    """Mediana del tiempo de cada estrategia según la que corrió justo antes en su ronda."""
    carpeta = Path(carpeta)
    rondas = defaultdict(list)
    with (carpeta / "ruido.csv").open(newline="", encoding="utf-8") as archivo:
        for f in csv.DictReader(archivo):
            rondas[(f["instancia"], f["ronda"])].append(f)
    tiempos = defaultdict(list)
    for filas in rondas.values():
        filas.sort(key=lambda f: int(f["posicion"]))
        for k, f in enumerate(filas):
            anterior = filas[k - 1]["estrategia"] if k > 0 else "primera de la ronda"
            tiempos[(int(f["n"]), f["estrategia"], anterior)].append(float(f["tiempo_ms"]))
    salida = [{"n": n, "estrategia": e, "anterior": a, "mediciones": len(t),
               "mediana_ms": statistics.median(t)}
              for (n, e, a), t in sorted(tiempos.items())]
    with (carpeta / "ruido_orden.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_ORDEN)
        escritor.writeheader()
        escritor.writerows(salida)
    return salida


def tabla_ruido(resumen):
    """Por tamaño y estrategia: variación entre repeticiones, entre instancias y sesgo."""
    lineas = [tablas.CIFRAS, r"\begin{tabular}{rl rrrr}", r"\toprule",
              r" & & mediana & \multicolumn{2}{c}{\makebox[0pt]{coeficiente de variación}} & rondas / \\",
              r"\cmidrule(lr){4-5}",
              r"$n$ & estrategia & (ms) & repeticiones & instancias & medición única \\", r"\midrule"]
    orden = [e.nombre for e in ESTRATEGIAS]
    cuerpo = []
    anterior = None
    for f in sorted(resumen, key=lambda f: (int(f["n"]), orden.index(f["estrategia"]))):
        n = int(f["n"])
        if anterior is not None and n != anterior:
            cuerpo.append(r"\addlinespace[2pt]")
        cuerpo.append([str(n) if n != anterior else "", f["estrategia"],
                       tablas.numero(f["mediana_ms"]),
                       tablas.porcentaje(100 * float(f["cv_repeticiones"])) + r"\,\%",
                       tablas.porcentaje(100 * float(f["cv_instancias"])) + r"\,\%",
                       tablas.numero(f["razon_principal"], 3)])
        anterior = n
    lineas += tablas._cuerpo(cuerpo, [2, 3, 4, 5])
    lineas += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lineas)


def analizar(nombre_familia):
    carpeta = CARPETA / nombre_familia
    resumen = resumir(carpeta)
    (carpeta / "tabla_ruido.tex").write_text(tabla_ruido(resumen) + "\n", encoding="utf-8")
    por_anterior(carpeta)
    print(f"Escritos {carpeta / 'ruido_resumen.csv'}, {carpeta / 'ruido_orden.csv'} y "
          f"{carpeta / 'tabla_ruido.tex'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Repeticiones, costo del Timer y efecto del orden.")
    parser.add_argument("--analizar", action="store_true",
                        help="no mide: solo resume ruido.csv y escribe la tabla")
    parser.add_argument("--familia", choices=sorted(FAMILIAS), action="append",
                        help="solo esa familia (se puede repetir); por defecto, todas")
    args = parser.parse_args(argv)
    for nombre in args.familia or FAMILIAS:
        if not args.analizar:
            print(f"== Familia «{nombre}» ==", flush=True)
            correr(nombre, avisar=lambda m: print(m, flush=True))
        analizar(nombre)


if __name__ == "__main__":
    main()
