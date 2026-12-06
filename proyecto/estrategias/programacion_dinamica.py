"""Programación dinámica por tabulación para Partition."""


def resolver(instancia):
    """Devuelve la decisión y las posiciones del primer lado en orden creciente, o None si no hay partición.

    La tabla ocupa (n + 1)(S/2 + 1) casillas. Si agota la memoria, Python
    lanza MemoryError. Si S/2 supera sys.maxsize, lanza OverflowError.
    """
    total = sum(instancia)
    if total % 2 == 1:
        return False, None
    objetivo = total // 2
    n = len(instancia)

    alcanza = [[False] * (objetivo + 1) for _ in range(n + 1)]
    alcanza[0][0] = True

    for i in range(1, n + 1):
        a = instancia[i - 1]
        anterior, actual = alcanza[i - 1], alcanza[i]
        for s in range(objetivo + 1):
            actual[s] = anterior[s] or (a <= s and anterior[s - a])

    if not alcanza[n][objetivo]:
        return False, None

    primer_lado = []
    s = objetivo
    for i in range(n, 0, -1):
        # La solución usa este número si la fila anterior no alcanza s.
        if not alcanza[i - 1][s]:
            primer_lado.append(i - 1)
            s -= instancia[i - 1]
    return True, tuple(reversed(primer_lado))
