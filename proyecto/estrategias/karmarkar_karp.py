"""Método de diferencias de Karmarkar y Karp para Partition."""

import heapq


def resolver(instancia):
    """Indica si el reparto hallado tiene sumas iguales.

    Parámetro: instancia, tupla de enteros positivos.
    Retorna (valor, solucion): posiciones del primer lado incluso si los lados difieren.
    """
    n = len(instancia)
    if n == 0:
        return True, ()
    # heapq es de mínimos: se guarda el valor negado. Ante empates sale la posición menor.
    monticulo = [(-a, i) for i, a in enumerate(instancia)]
    heapq.heapify(monticulo)
    pares = []

    while len(monticulo) > 1:
        mayor, i = heapq.heappop(monticulo)
        segundo, j = heapq.heappop(monticulo)
        # j va al lado contrario de i; la diferencia sigue representada por i.
        pares.append((i, j))
        heapq.heappush(monticulo, (mayor - segundo, i))
    diferencia = -monticulo[0][0]

    # Se deshacen las diferencias de la última a la primera: el lado de i ya se conoce.
    lado = [0] * n
    for i, j in reversed(pares):
        lado[j] = 1 - lado[i]
    return diferencia == 0, tuple(i for i in range(n) if lado[i] == 0)
