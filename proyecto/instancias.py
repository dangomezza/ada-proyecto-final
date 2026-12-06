"""Generación reproducible de instancias aleatorias.

La semilla maestra asigna una semilla a cada instancia. El CSV de
tiempos la guarda para regenerar esa instancia sin repetir el lote.
"""

import random


def generar_lote(generador, tamanos, por_tamano, semilla):
    """Genera tuplas (id, n, semilla_instancia, instancia) a partir de una semilla maestra.

    generador recibe (rng, n). tamanos y por_tamano fijan la cantidad de
    instancias. El iterador evita guardar el lote completo en memoria
    (17 000 instancias en el informe).
    """
    maestra = random.Random(semilla)
    ident = 0
    for n in tamanos:
        for _ in range(por_tamano):
            semilla_instancia = maestra.getrandbits(32)
            yield ident, n, semilla_instancia, generador(random.Random(semilla_instancia), n)
            ident += 1


def instancia_desde_semilla(generador, n, semilla_instancia):
    """Regenera una instancia a partir de la semilla guardada en el CSV."""
    return generador(random.Random(semilla_instancia), n)
