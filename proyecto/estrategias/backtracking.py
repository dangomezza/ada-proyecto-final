"""Búsqueda en profundidad con poda para Partition."""

import sys


def resolver(instancia):
    """Devuelve la decisión y un certificado por posiciones.

    Parámetro: instancia, tupla de enteros positivos.
    Retorna (valor, solucion): posiciones del primer lado o None.
    """
    total = sum(instancia)
    if total % 2 == 1:
        return False, None
    objetivo = total // 2
    n = len(instancia)
    if n == 0:
        return True, ()

    orden = sorted(range(n), key=lambda i: instancia[i], reverse=True)
    valores = [instancia[i] for i in orden]

    # Las sumas de sufijos permiten acotar en O(1) cuánto más puede sumar la rama.
    restante = [0] * (n + 1)
    for k in range(n - 1, -1, -1):
        restante[k] = restante[k + 1] + valores[k]

    lado_a = []

    def explorar(k, suma):
        if suma == objetivo:
            return True
        if k == n or suma + restante[k] < objetivo:
            return False
        # Con números positivos, una suma que se pasa no puede bajar.
        if suma + valores[k] <= objetivo:
            lado_a.append(k)
            if explorar(k + 1, suma + valores[k]):
                return True
            lado_a.pop()
        return explorar(k + 1, suma)

    if valores[0] > objetivo:
        return False, None
    # Si hay partición, se pueden nombrar los lados de modo que el mayor quede en A.
    lado_a.append(0)
    limite = sys.getrecursionlimit()
    if n + 50 > limite:
        sys.setrecursionlimit(n + 50)
    try:
        encontrado = explorar(1, valores[0])
    finally:
        sys.setrecursionlimit(limite)

    if not encontrado:
        return False, None
    return True, tuple(sorted(orden[k] for k in lado_a))
