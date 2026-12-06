"""Karmarkar-Karp, el método de diferencias para Partition."""

import heapq


def resolver(instancia):
    """Devuelve si los lados suman lo mismo y las posiciones del primer lado, incluso si las sumas difieren."""
    n = len(instancia)
    if n == 0:
        return True, ()
    # El signo negativo convierte heapq en un montículo de máximos. Los empates se resuelven por posición.
    monticulo = [(-a, i) for i, a in enumerate(instancia)]
    heapq.heapify(monticulo)
    pares = []

    while len(monticulo) > 1:
        mayor, i = heapq.heappop(monticulo)
        segundo, j = heapq.heappop(monticulo)
        # j va al lado contrario de i, que representa la diferencia.
        pares.append((i, j))
        heapq.heappush(monticulo, (mayor - segundo, i))
    diferencia = -monticulo[0][0]

    # Al recorrer las parejas al revés, el lado de i ya se conoce.
    lado = [0] * n
    for i, j in reversed(pares):
        lado[j] = 1 - lado[i]
    return diferencia == 0, tuple(i for i in range(n) if lado[i] == 0)
