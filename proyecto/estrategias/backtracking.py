"""
Estrategia 3: backtracking con poda.

Idea:
Recorre en profundidad el árbol de decisiones: en el nivel i decide si el
número i va al primer lado o no, explora esa rama y deshace la decisión antes
de probar la otra. La poda corta una rama en cuanto ya no puede llegar a S/2.

Complejidad (por calcular, con su justificación):
- Tiempo: O(?)
- Espacio: O(?)
"""


def resolver(instancia):
    """
    Decide Partition con backtracking.

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (True, posiciones del primer lado) o (False, None).
    """
    raise NotImplementedError("backtracking: falta implementarlo")
