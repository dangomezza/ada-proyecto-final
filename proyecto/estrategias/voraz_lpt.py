"""Reparto voraz por mayor valor primero (LPT)."""


def resolver(instancia):
    """Indica si el reparto hallado tiene sumas iguales.

    Parámetro: instancia, tupla de enteros positivos.
    Retorna (valor, solucion): posiciones del primer lado incluso si los lados difieren.
    """
    orden = sorted(range(len(instancia)), key=lambda i: instancia[i], reverse=True)
    primer_lado = []
    suma_primero = suma_segundo = 0
    for i in orden:
        if suma_primero <= suma_segundo:
            primer_lado.append(i)
            suma_primero += instancia[i]
        else:
            suma_segundo += instancia[i]
    return suma_primero == suma_segundo, tuple(sorted(primer_lado))
