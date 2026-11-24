"""
Estrategia 1: fuerza bruta (búsqueda exhaustiva). Obligatoria según Aponte.

Idea:
Partir los números en dos lados es lo mismo que escoger qué números van al
primer lado; el resto va al otro. Se prueban TODOS los subconjuntos posibles
y se pregunta si alguno suma exactamente la mitad del total.

Complejidad:
- Tiempo: O(n·2^n). Hay 2^n subconjuntos (cada número entra o no entra) y
  sumar uno cuesta hasta n pasos. Es el peor caso, cuando la respuesta es no
  y hay que revisarlos todos; si es sí, se detiene en el primero que sirva.
- Espacio: O(n). Solo vive un subconjunto a la vez: combinations los va
  generando uno por uno, no los guarda todos.

Es la referencia de las pruebas: la más lenta, pero la más fácil de creerle.
"""

from itertools import combinations


def resolver(instancia):
    """
    Decide Partition revisando todos los subconjuntos.

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (True, posiciones del primer lado) si existe la partición;
           (False, None) si no existe.
    """
    total = sum(instancia)
    n = len(instancia)

    # Los subconjuntos se recorren por tamaño: primero el vacío, luego los de
    # un elemento, los de dos... combinations(range(n), k) da las posiciones
    # de cada grupo de k números, sin repetir grupos y en orden creciente.
    for k in range(n + 1):
        for subconjunto in combinations(range(n), k):

            # ¿Este lado suma la mitad? Se compara 2·suma con el total en vez
            # de suma con total/2: así no hay divisiones ni decimales, y con
            # total impar ningún subconjunto cumple (la respuesta sale «no»).
            if 2 * sum(instancia[i] for i in subconjunto) == total:
                return True, subconjunto

    # Se revisaron los 2^n subconjuntos y ninguno sirvió.
    return False, None
