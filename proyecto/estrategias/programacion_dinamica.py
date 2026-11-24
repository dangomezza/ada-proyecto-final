"""
Estrategia 2: programación dinámica (suma de subconjuntos con objetivo S/2).

LA ESCRIBE DANI. Lo de abajo es solo el contrato que tiene que cumplir.

Idea (por escribir):

Complejidad (por calcular, con su justificación):
- Tiempo: O(?)
- Espacio: O(?)
"""


def resolver(instancia):
    """
    Decide Partition con programación dinámica.

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (valor, solucion).
    - valor: True si existe la partición, False si no.
    - solucion: las posiciones del primer lado, en orden creciente, o None.
      Con valor False va None. Con valor True se puede dejar en None al
      principio; reconstruir la partición desde la tabla es un paso aparte.
    """
    raise NotImplementedError("programación dinámica: la escribe Dani")
