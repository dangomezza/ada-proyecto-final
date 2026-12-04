"""
Resumen estadístico del CSV de tiempos: lo que pidió Aponte (16-oct, min 1:40):
medianas, máximos, mínimos y desviación estándar, por estrategia y tamaño. Y
lo que pidió en el minuto 1:41: ver si la diferencia entre dos estrategias «es
estadísticamente significativa».

Uso:

    python -m proyecto.estadisticas resultados/dificil/tiempos.csv

Escribe junto al CSV:
- resumen.csv: por estrategia y n, cantidad, media, mediana, cuartiles,
  mínimo, máximo, desviación (todo en ms) y el porcentaje de respuestas «sí».
- significancia.csv: por cada pareja de estrategias y cada n en que corrieron
  las dos, la prueba de rangos con signo de Wilcoxon sobre las mismas
  instancias (pareadas) y, al lado, la prueba de signos, que solo cuenta
  cuántas veces fue más lenta cada una.
- aciertos.csv: qué tanto acierta Karmarkar-Karp (la única no exacta).

También avisa si dos estrategias exactas dieron valores distintos en la misma
instancia: eso es un error de implementación y hay que revisarlo antes de
creerle a los tiempos.
"""

import argparse
import csv
import math
import statistics
from collections import defaultdict
from itertools import combinations
from pathlib import Path

COLUMNAS_RESUMEN = ["estrategia", "n", "cantidad", "media_ms", "mediana_ms",
                    "q1_ms", "q3_ms", "minimo_ms", "maximo_ms", "desviacion_ms", "porcentaje_si",
                    "rango_ms", "rango_intercuartil_ms", "varianza_ms2", "coeficiente_variacion"]
COLUMNAS_SIGNIFICANCIA = ["n", "a", "b", "pares", "mediana_razon_a_b", "porcentaje_a_mas_lenta",
                          "w_mas", "z", "p", "p_signos"]
COLUMNAS_ACIERTOS = ["n", "instancias", "con_particion", "la_encontro", "porcentaje_aciertos",
                     "mediana_diferencia_al_fallar", "maxima_diferencia_al_fallar"]


def leer_tiempos(ruta):
    """
    Lee el CSV de medir.py. Retorna una lista de dict con n (int), tiempo_ms
    (float) y, si la trae, semilla (int).

    La semilla tiene que volver como entero: random.Random("123") y
    random.Random(123) dan secuencias distintas, así que con el texto se
    regenerarían otras instancias.
    """
    with Path(ruta).open(newline="", encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    for fila in filas:
        fila["n"] = int(fila["n"])
        fila["tiempo_ms"] = float(fila["tiempo_ms"])
        if fila.get("semilla") not in (None, ""):
            fila["semilla"] = int(fila["semilla"])
    return filas


def agrupar(filas):
    """Tiempos en milisegundos agrupados por (estrategia, n), en el orden en que aparecen."""
    grupos = defaultdict(list)
    for fila in filas:
        grupos[(fila["estrategia"], fila["n"])].append(fila["tiempo_ms"])
    return grupos


def resumen(filas):
    """
    Estadísticas de cada (estrategia, n).

    Retorna:
    list[dict]: una fila por (estrategia, n) con las columnas de COLUMNAS_RESUMEN.
    La desviación es la muestral (n - 1); con un solo dato queda en 0. Los
    cuartiles son los de statistics.quantiles (método «exclusive»).
    porcentaje_si queda vacío si las filas no traen la columna valor.
    """
    sies = defaultdict(int)
    for fila in filas:
        if fila.get("valor") == "True":
            sies[(fila["estrategia"], fila["n"])] += 1
    salida = []
    for (estrategia, n), tiempos in agrupar(filas).items():
        if len(tiempos) >= 2:
            q1, _, q3 = statistics.quantiles(tiempos, n=4)
            desviacion = statistics.stdev(tiempos)
        else:
            q1 = q3 = tiempos[0]
            desviacion = 0.0
        salida.append({
            "estrategia": estrategia,
            "n": n,
            "cantidad": len(tiempos),
            "media_ms": statistics.fmean(tiempos),
            "mediana_ms": statistics.median(tiempos),
            "q1_ms": q1,
            "q3_ms": q3,
            "minimo_ms": min(tiempos),
            "maximo_ms": max(tiempos),
            "desviacion_ms": desviacion,
            "porcentaje_si": (100 * sies[(estrategia, n)] / len(tiempos)
                              if "valor" in filas[0] else ""),
            "rango_ms": max(tiempos) - min(tiempos),
            "rango_intercuartil_ms": q3 - q1,
            "varianza_ms2": desviacion ** 2,
            "coeficiente_variacion": desviacion / statistics.fmean(tiempos),
        })
    return salida


def wilcoxon(diferencias):
    """
    Prueba de rangos con signo de Wilcoxon, de dos colas, con la aproximación
    normal (buena desde unas 20 parejas; aquí hay cientos).

    Hipótesis nula: las diferencias (tiempo de A - tiempo de B, instancia por
    instancia) son simétricas alrededor de 0, es decir, ninguna de las dos es
    sistemáticamente más rápida. Se usa en vez de la t de Student porque los
    tiempos no son normales: tienen colas largas (por eso Aponte pide medianas).

    Pasos:
    1. Se descartan las diferencias exactamente 0.
    2. Se ordenan por valor absoluto y se les da un rango (1 a la más pequeña);
       los empates reciben el promedio de sus rangos.
    3. W+ = suma de los rangos de las diferencias positivas.
    4. Sin diferencia real, W+ tiene media m(m+1)/4 y varianza
       m(m+1)(2m+1)/24 (menos una corrección por empates), con m parejas.
    5. z = (W+ - media) / desviación, y p = P(|Z| >= |z|) con Z normal estándar.

    Parámetros:
    diferencias (list[float]): una por instancia.

    Retorna:
    tuple: (w_mas, z, p). Con menos de una diferencia distinta de 0, (0, 0, 1).
    """
    d = [x for x in diferencias if x != 0]
    m = len(d)
    if m == 0:
        return 0.0, 0.0, 1.0
    ordenadas = sorted(range(m), key=lambda i: abs(d[i]))
    rangos = [0.0] * m
    correccion = 0.0
    i = 0
    while i < m:
        j = i
        while j + 1 < m and abs(d[ordenadas[j + 1]]) == abs(d[ordenadas[i]]):
            j += 1
        promedio = (i + j) / 2 + 1          # rangos i+1 … j+1
        for k in range(i, j + 1):
            rangos[ordenadas[k]] = promedio
        empatados = j - i + 1
        correccion += empatados ** 3 - empatados
        i = j + 1
    w_mas = sum(r for r, x in zip(rangos, d) if x > 0)
    media = m * (m + 1) / 4
    varianza = m * (m + 1) * (2 * m + 1) / 24 - correccion / 48
    if varianza <= 0:
        return w_mas, 0.0, 1.0
    z = (w_mas - media) / math.sqrt(varianza)
    p = math.erfc(abs(z) / math.sqrt(2))
    return w_mas, z, p


def prueba_de_signos(diferencias):
    """
    Prueba de signos, de dos colas y exacta (binomial con p = 1/2).

    Solo mira el signo de cada diferencia: cuántas veces A fue más lenta que B
    y cuántas más rápida (los empates se descartan). Complementa a Wilcoxon
    cuando las diferencias no son simétricas: si A pierde muchas veces por poco
    y gana pocas por mucho, Wilcoxon puede no ver nada y esta sí.

    Retorna:
    float: el valor p. Con todas las diferencias en 0, 1.
    """
    mas = sum(1 for x in diferencias if x > 0)
    menos = sum(1 for x in diferencias if x < 0)
    total = mas + menos
    if total == 0:
        return 1.0
    cola = sum(math.comb(total, i) for i in range(min(mas, menos) + 1))
    return min(1.0, 2 * cola / 2 ** total)


def significancia(filas):
    """
    Compara cada pareja de estrategias en cada n, instancia por instancia.

    Retorna:
    list[dict] con las columnas de COLUMNAS_SIGNIFICANCIA. mediana_razon_a_b
    es la mediana de tiempo_a / tiempo_b: 10 quiere decir que A suele tardar
    diez veces lo que B.
    """
    tiempos = defaultdict(dict)            # (instancia, n) -> {estrategia: ms}
    orden = []
    for fila in filas:
        tiempos[(fila["instancia"], fila["n"])][fila["estrategia"]] = fila["tiempo_ms"]
        if fila["estrategia"] not in orden:
            orden.append(fila["estrategia"])
    por_n = defaultdict(list)
    for (_, n), por_estrategia in tiempos.items():
        por_n[n].append(por_estrategia)

    salida = []
    for n in sorted(por_n):
        for a, b in combinations(orden, 2):
            pares = [(t[a], t[b]) for t in por_n[n] if a in t and b in t]
            if len(pares) < 2:
                continue
            diferencias = [ta - tb for ta, tb in pares]
            w_mas, z, p = wilcoxon(diferencias)
            salida.append({
                "n": n, "a": a, "b": b, "pares": len(pares),
                "mediana_razon_a_b": statistics.median(ta / tb for ta, tb in pares if tb > 0),
                "porcentaje_a_mas_lenta": 100 * sum(ta > tb for ta, tb in pares) / len(pares),
                "w_mas": w_mas, "z": z, "p": p, "p_signos": prueba_de_signos(diferencias),
            })
    return salida


def aciertos(filas, exactas, aproximada):
    """
    Qué tanto acierta una estrategia no exacta, por n.

    Parámetros:
    filas (list[dict]): las del CSV.
    exactas (set[str]): las que dan la respuesta correcta.
    aproximada (str): el nombre de la que se evalúa (Karmarkar-Karp).

    Retorna:
    list[dict] con las columnas de COLUMNAS_ACIERTOS. Solo cuenta las
    instancias en que corrió al menos una exacta (para saber la respuesta).
    La diferencia al fallar es |lado 1 - lado 2| de lo que armó la aproximada
    en las instancias que sí tenían partición.
    """
    respuesta = {}
    suya = {}
    for fila in filas:
        clave = (fila["instancia"], fila["n"])
        if fila["estrategia"] in exactas:
            respuesta[clave] = fila["valor"] == "True"
        elif fila["estrategia"] == aproximada:
            suya[clave] = (fila["valor"] == "True", fila.get("diferencia", ""))
    por_n = defaultdict(lambda: {"instancias": 0, "con": 0, "encontro": 0, "difs": []})
    for clave, correcta in respuesta.items():
        if clave not in suya:
            continue
        grupo = por_n[clave[1]]
        grupo["instancias"] += 1
        if correcta:
            grupo["con"] += 1
            dijo_si, diferencia = suya[clave]
            if dijo_si:
                grupo["encontro"] += 1
            elif diferencia != "":
                grupo["difs"].append(int(diferencia))
    salida = []
    for n in sorted(por_n):
        g = por_n[n]
        salida.append({
            "n": n, "instancias": g["instancias"], "con_particion": g["con"],
            "la_encontro": g["encontro"],
            "porcentaje_aciertos": 100 * g["encontro"] / g["con"] if g["con"] else "",
            "mediana_diferencia_al_fallar": statistics.median(g["difs"]) if g["difs"] else "",
            "maxima_diferencia_al_fallar": max(g["difs"]) if g["difs"] else "",
        })
    return salida


def discrepancias(filas, exactas):
    """
    Instancias en que las estrategias exactas no dieron el mismo valor.

    Parámetros:
    filas (list[dict]): las del CSV.
    exactas (set[str]): nombres de las estrategias que deben dar el óptimo.

    Retorna:
    dict: {instancia: {estrategia: valor}} solo con las instancias en desacuerdo.
    """
    valores = defaultdict(dict)
    for fila in filas:
        if fila["estrategia"] in exactas:
            valores[fila["instancia"]][fila["estrategia"]] = fila["valor"]
    return {i: v for i, v in valores.items() if len(set(v.values())) > 1}


def escribir_csv(filas, columnas, ruta):
    """Escribe una lista de dict como CSV, con su carpeta."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)
    return ruta


def escribir_resumen(filas_resumen, ruta):
    """Escribe el resumen como CSV."""
    return escribir_csv(filas_resumen, COLUMNAS_RESUMEN, ruta)


def main(argv=None):
    from .estrategias import ESTRATEGIAS

    parser = argparse.ArgumentParser(description="Resumen estadístico de los tiempos.")
    parser.add_argument("csv", help="el CSV que escribió proyecto.medir")
    args = parser.parse_args(argv)

    carpeta = Path(args.csv).parent
    filas = leer_tiempos(args.csv)
    tabla = resumen(filas)
    escribir_resumen(tabla, carpeta / "resumen.csv")
    escribir_csv(significancia(filas), COLUMNAS_SIGNIFICANCIA, carpeta / "significancia.csv")
    exactas = {e.nombre for e in ESTRATEGIAS if e.exacta}
    for e in ESTRATEGIAS:
        if not e.exacta:
            escribir_csv(aciertos(filas, exactas, e.nombre), COLUMNAS_ACIERTOS,
                         carpeta / "aciertos.csv")

    print(f"{'estrategia':<22}{'n':>5}{'cant.':>7}{'mediana ms':>13}{'mín ms':>11}"
          f"{'máx ms':>12}{'desv ms':>11}{'% sí':>7}")
    for f in tabla:
        print(f"{f['estrategia']:<22}{f['n']:>5}{f['cantidad']:>7}{f['mediana_ms']:>13.4f}"
              f"{f['minimo_ms']:>11.4f}{f['maximo_ms']:>12.4f}{f['desviacion_ms']:>11.4f}"
              f"{f['porcentaje_si']:>7.1f}")

    malas = discrepancias(filas, exactas)
    if malas:
        print(f"\nOJO: {len(malas)} instancias con valores distintos entre estrategias exactas. "
              f"Primera: {next(iter(malas.items()))}")
    else:
        print("\nLas estrategias exactas coinciden en todas las instancias.")
    print(f"Resumen, significancia y aciertos escritos en {carpeta}")


if __name__ == "__main__":
    main()
