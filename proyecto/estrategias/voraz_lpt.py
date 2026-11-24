"""
Estrategia 4: voraz LPT (aproximación). Aponte la permitió el 20-nov.

Idea:
Ordena los números de mayor a menor y pone cada uno en el lado que lleve menos
suma. No siempre acierta: si dice sí, es cierto (tiene la partición en la
mano); si dice no, puede estar equivocado. Por eso va con exacta=False.

Complejidad (por calcular, con su justificación):
- Tiempo: O(?)
- Espacio: O(?)
"""


def resolver(instancia):
    """
    Intenta partir los números con la regla voraz LPT.

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (valor, solucion), donde solucion son SIEMPRE las posiciones del
    primer lado que armó, y valor dice si los dos lados quedaron iguales.
    """
    raise NotImplementedError("voraz LPT: falta implementarlo")
