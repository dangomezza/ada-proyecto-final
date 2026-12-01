"""
Estrategia 3: backtracking con poda.

Idea:
Como en la programación dinámica, basta encontrar un subconjunto que sume
S/2 (el lado A); el resto es el lado B. Se recorre en profundidad el árbol de
decisiones: en el nivel k se decide si el k-ésimo número (de mayor a menor) va
al lado A o no. Se explora una opción hasta el fondo y, si no sirve, se
deshace (se saca de A) y se prueba la otra.

Qué se decide en cada paso: el número k entra en A o no entra.
Cuándo se acepta: en cuanto A suma exactamente S/2 (el resto va a B).
Podas (ramas que se cortan sin explorarlas):
1. No meter un número si con él A se pasa de S/2: todos son positivos, así
   que una suma que se pasa nunca vuelve a bajar.
2. Cortar la rama si A, aun metiendo TODOS los números que quedan, no llega a
   S/2 (para eso se precalcula restante[k], la suma de los números desde k).
3. Simetría: el mayor número va fijo en A. Si existe una partición, existe
   una con el mayor en A (basta intercambiar los nombres de los lados). Esto
   parte el árbol por la mitad.
Ordenar de mayor a menor hace que las podas 1 y 2 actúen pronto: los números
grandes son los que más rápido hacen pasarse a A.

Por qué es correcto: el árbol completo contiene los 2^n subconjuntos, como la
fuerza bruta. Las podas solo quitan ramas que no pueden llegar a S/2 (o que
son el espejo de otra que sí se explora), así que si existe un subconjunto
que sume S/2, se encuentra.

Complejidad del código de abajo:
- Tiempo: O(2^n) en el peor caso, más O(n log n) del ordenamiento. Cada nodo
  del árbol cuesta O(1) (la suma de A se lleva acumulada, no se recalcula), y
  el árbol tiene a lo sumo 2^(n-1) hojas por la poda de simetría. Frente al
  O(n·2^n) de la fuerza bruta se ahorra el factor n de sumar cada subconjunto
  desde cero (la comparación que puso Aponte el 16-oct). En la práctica las
  podas cortan mucho más, y cuando la respuesta es sí suele encontrarla pronto.
- Espacio: O(n): la pila de llamadas recursivas tiene a lo sumo n niveles,
  más las listas del orden, de las sumas restantes y del lado A.

Límite de recursión: si n + 50 pasa del límite de Python, se sube a n + 50
mientras dura la búsqueda. Basta cuando resolver se llama desde una pila poco
profunda, como en las pruebas y el experimento (n ≤ 100 con backtracking). Si
se llamara desde una pila ya profunda con n cerca del límite, podría faltar;
lo seguro sería sumar n al límite actual. No se cambió para no alterar el
código que se midió.
"""

import sys


def resolver(instancia):
    """
    Decide Partition con backtracking y poda.

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (True, posiciones del primer lado, en orden creciente) si existe
           la partición; (False, None) si no existe.
    """
    total = sum(instancia)
    if total % 2 == 1:
        return False, None
    objetivo = total // 2
    n = len(instancia)
    if n == 0:
        return True, ()             # dos lados vacíos

    # Posiciones de los números de mayor a menor.
    orden = sorted(range(n), key=lambda i: instancia[i], reverse=True)
    valores = [instancia[i] for i in orden]

    # restante[k] = suma de valores[k:], para la poda 2.
    restante = [0] * (n + 1)
    for k in range(n - 1, -1, -1):
        restante[k] = restante[k + 1] + valores[k]

    lado_a = []                      # posiciones (en «orden») metidas en A

    def explorar(k, suma):
        """¿Se puede completar A hasta S/2 decidiendo los números k, k+1, …?"""
        if suma == objetivo:
            return True
        if k == n or suma + restante[k] < objetivo:     # poda 2
            return False
        # Opción 1: el número k entra en A (poda 1: si no se pasa).
        if suma + valores[k] <= objetivo:
            lado_a.append(k)
            if explorar(k + 1, suma + valores[k]):
                return True
            lado_a.pop()                                 # deshacer
        # Opción 2: el número k no entra en A.
        return explorar(k + 1, suma)

    # Poda 3 (simetría): el mayor va fijo en A.
    if valores[0] > objetivo:
        return False, None
    lado_a.append(0)
    limite = sys.getrecursionlimit()
    if n + 50 > limite:              # la pila llega a n niveles
        sys.setrecursionlimit(n + 50)
    try:
        encontrado = explorar(1, valores[0])
    finally:
        sys.setrecursionlimit(limite)

    if not encontrado:
        return False, None
    return True, tuple(sorted(orden[k] for k in lado_a))
