"""Búsqueda en profundidad con poda para Partition."""

import sys


def resolver(instancia):
    """Devuelve la decisión y las posiciones del primer lado en orden creciente, o None si no hay partición."""
    total = sum(instancia)
    if total % 2 == 1:
        return False, None
    objetivo = total // 2
    n = len(instancia)
    if n == 0:
        return True, ()

    orden = sorted(range(n), key=lambda i: instancia[i], reverse=True)
    valores = [instancia[i] for i in orden]

    # Las sumas de sufijos acotan en O(1) lo que aún puede aportar la rama.
    restante = [0] * (n + 1)
    for k in range(n - 1, -1, -1):
        restante[k] = restante[k + 1] + valores[k]

    lado_a = []

    def explorar(k, suma):
        if suma == objetivo:
            return True
        if k == n or suma + restante[k] < objetivo:
            return False
        # Como todos los números son positivos, la suma solo puede subir.
        if suma + valores[k] <= objetivo:
            lado_a.append(k)
            if explorar(k + 1, suma + valores[k]):
                return True
            lado_a.pop()
        return explorar(k + 1, suma)

    if valores[0] > objetivo:
        return False, None
    # Fijar el mayor en el lado A elimina la rama simétrica.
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
