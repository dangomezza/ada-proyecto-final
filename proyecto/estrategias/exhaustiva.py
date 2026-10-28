"""
Estrategia 1: búsqueda exhaustiva (fuerza bruta).

Idea:
Genera todos los candidatos (con itertools.product, permutations o combinations),
descarta los que no cumplen las restricciones y se queda con el mejor.
Es la referencia de las pruebas: la más lenta, pero la más fácil de creerle.

Complejidad (por calcular cuando se elija el problema, con su justificación):
- Tiempo: O(?)
- Espacio: O(?)
"""


def resolver(instancia):
    """
    Resuelve el problema revisando todos los candidatos.

    Parámetros:
    instancia: una instancia del problema (ver proyecto/problema.py).

    Precondiciones:
    - las del problema (ver proyecto/problema.py).

    Retorna:
    tuple: (valor, solucion), como todas las estrategias.
    """
    raise NotImplementedError("exhaustiva: falta elegir el problema")
