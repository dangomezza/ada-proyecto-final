"""Búsqueda exhaustiva para Partition."""

from itertools import combinations


def resolver(instancia):
    """Devuelve la decisión y las posiciones del primer lado en orden creciente, o None si no hay partición."""
    total = sum(instancia)
    n = len(instancia)

    for k in range(n + 1):
        for subconjunto in combinations(range(n), k):
            # Duplicar la suma evita dividir y cubre los totales impares.
            if 2 * sum(instancia[i] for i in subconjunto) == total:
                return True, subconjunto
    return False, None
