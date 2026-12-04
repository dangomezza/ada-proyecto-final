"""
El experimento del informe, completo y reproducible con un solo comando:

    python -m proyecto.experimento            # mide, resume y grafica las dos familias
    python -m proyecto.experimento --analizar # solo resume y grafica lo ya medido

Analizar es: estadística (proyecto.estadisticas), gráficas (proyecto.graficas),
tablas (proyecto.tablas), contraste con la teoría (proyecto.contraste) y error
relativo de la aproximada frente a un oráculo exacto (proyecto.aproximacion).

Dos familias de instancias, porque la dificultad de Partition no depende solo
de n sino también del tamaño de los números (Mertens, 1998; Hayes, 2002):

- «difícil»: cada número entre 1 y 2^n (tantos bits como números). Es la zona
  de la transición de fase: en la mayoría de las instancias (entre el 76 y el
  88 %) no hay partición, y hay que buscar mucho para saberlo. Aquí se separan
  las cuatro estrategias.
- «fácil»: cada número entre 1 y 1000, unos 10 bits fijos. Con n = 5 y 10
  está cerca de la transición (el 1,2 y el 17,6 % tienen partición); desde
  n = 15 casi siempre la hay, y la tabla crece solo con n·S.

Cada familia tiene sus topes de n: una estrategia exponencial se deja de correr
cuando una sola instancia ya tarda del orden de un segundo (con 1000 instancias
por tamaño, un tamaño más costaría decenas de minutos). Los topes salen de una medición
previa con 5 instancias por tamaño (1-dic).
"""

import argparse
from pathlib import Path

from . import aproximacion, contraste, estadisticas, graficas, tablas
from .estrategias import ESTRATEGIAS
from .instancias import generar_lote
from .medir import con_topes, generador_con_maximo, medir

CARPETA = Path("resultados")

FAMILIAS = {
    "dificil": {
        "titulo": "números de hasta n bits (de 1 a 2ⁿ)",
        "maximo": "2^n",
        "tamanos": [6, 8, 10, 12, 14, 16, 18, 20, 22, 24],
        "por_tamano": 1000,
        "semilla": 2026,
        "semilla_orden": 20261204,   # baraja el orden de medición (ver medir.medir)
        "topes": {"fuerza bruta": 18, "programación dinámica": 16, "backtracking": 24},
    },
    "facil": {
        "titulo": "números de 1 a 1000",
        "maximo": "1000",
        "tamanos": [5, 10, 15, 20, 25, 50, 100],
        "por_tamano": 1000,
        "semilla": 2027,
        "semilla_orden": 20261205,
        "topes": {"fuerza bruta": 20},
    },
}


def correr(nombre, familia, avisar=print):
    """Mide una familia y deja su CSV en resultados/<nombre>/tiempos.csv."""
    lote = generar_lote(generador_con_maximo(familia["maximo"]), familia["tamanos"],
                        familia["por_tamano"], familia["semilla"])
    parametros = {k: v for k, v in familia.items()}
    parametros["familia"] = nombre
    return medir(con_topes(ESTRATEGIAS, familia["topes"]), lote,
                 CARPETA / nombre / "tiempos.csv", parametros=parametros, avisar=avisar,
                 semilla_orden=familia["semilla_orden"])


def analizar(nombre, familia):
    """Resumen, significancia y gráficas de una familia ya medida."""
    ruta = CARPETA / nombre / "tiempos.csv"
    estadisticas.main([str(ruta)])
    graficas.main([str(ruta), "--titulo", familia["titulo"]])
    tablas.main([str(ruta.parent)])
    contraste.main([str(ruta.parent)])
    aproximacion.main([str(ruta.parent)])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Corre el experimento completo del informe.")
    parser.add_argument("--analizar", action="store_true",
                        help="no mide: solo resume y grafica lo que ya está en resultados/")
    parser.add_argument("--familia", choices=sorted(FAMILIAS), action="append",
                        help="solo esa familia (se puede repetir); por defecto, todas")
    args = parser.parse_args(argv)

    for nombre in args.familia or FAMILIAS:
        familia = FAMILIAS[nombre]
        if not args.analizar:
            print(f"== Familia «{nombre}»: {familia['titulo']} ==", flush=True)
            correr(nombre, familia, avisar=lambda m: print(m, flush=True))
        analizar(nombre, familia)


if __name__ == "__main__":
    main()
