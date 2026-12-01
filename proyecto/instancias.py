"""
Generación reproducible de instancias aleatorias.

Una semilla maestra produce una semilla distinta para cada instancia, y esa
semilla queda en el CSV de tiempos. Así, si una instancia da un tiempo raro,
se regenera sola con instancia_desde_semilla(), sin repetir todo el lote.
"""

import random


def generar_lote(generador, tamanos, por_tamano, semilla):
    """
    Genera, una por una, las instancias del experimento.

    Parámetros:
    generador (callable): función (rng, n) -> instancia, como
                          problema.generar_instancia.
    tamanos (list[int]): los valores de n del experimento.
    por_tamano (int): cuántas instancias se generan de cada tamaño.
    semilla (int): semilla maestra.

    Retorna:
    iterador de tuplas (id, n, semilla_instancia, instancia). Es un iterador
    para no tener en memoria a la vez las miles de instancias de un
    experimento (17 000 en el del informe).
    """
    maestra = random.Random(semilla)
    ident = 0
    for n in tamanos:
        for _ in range(por_tamano):
            semilla_instancia = maestra.getrandbits(32)
            yield ident, n, semilla_instancia, generador(random.Random(semilla_instancia), n)
            ident += 1


def instancia_desde_semilla(generador, n, semilla_instancia):
    """Regenera exactamente la instancia que tiene esa semilla en el CSV."""
    return generador(random.Random(semilla_instancia), n)
