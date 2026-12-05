"""Tabulación de sumas alcanzables para Partition."""


def resolver(instancia):
    """Devuelve la decisión y un certificado por posiciones.

    Parámetro: instancia, tupla de enteros positivos.
    Retorna (valor, solucion): posiciones del primer lado o None.

    Límite: la tabla tiene (n + 1)(S/2 + 1) casillas. Si no cabe en memoria, Python
    lanza MemoryError, y con S/2 mayor que sys.maxsize, OverflowError: no es un «no».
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
        # Si la fila anterior no alcanza s, esta solución tuvo que usar el número i.
        if not alcanza[i - 1][s]:
            primer_lado.append(i - 1)
            s -= instancia[i - 1]
    return True, tuple(reversed(primer_lado))
