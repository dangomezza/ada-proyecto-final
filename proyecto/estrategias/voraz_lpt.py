"""
Estrategia 4: voraz LPT (aproximación). Aponte la permitió el 20-nov.

LPT viene de «Longest Processing Time first»: es la regla de Graham (1969)
para repartir trabajos entre máquinas, aquí con dos máquinas (los dos lados).

Idea:
Ordena los números de mayor a menor y pone cada uno en el lado que en ese
momento lleve menos suma. Nunca se arrepiente de una decisión.

Qué se decide en cada paso: a qué lado va el número más grande que queda.
Criterio voraz: al más liviano, para emparejar las sumas lo antes posible.
Los grandes van primero porque son los que más desequilibran; los pequeños,
al final, sirven para ajustar.

Qué garantiza:
- Si los dos lados quedan iguales, la partición es real: dice sí y acierta.
- Si quedan distintos, dice no y PUEDE EQUIVOCARSE. Ejemplo: (3, 3, 2, 2, 2).
  LPT arma 3+2+2 = 7 contra 3+2 = 5 y dice no, pero 3+3 contra 2+2+2 sirve.
  Por eso va con exacta=False: las pruebas solo le exigen que no mienta.
- Como aproximación: el lado más pesado nunca pasa de 7/6 del mejor posible
  (cota de Graham para dos máquinas). Ver la sección de LPT de las notas de clase.

Complejidad del código de abajo:
- Tiempo: O(n log n). Ordenar cuesta O(n log n); después cada número se
  coloca en O(1), porque solo se comparan dos sumas acumuladas.
- Espacio: O(n): la lista de posiciones ordenadas y la del primer lado.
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
    primer lado que armó, en orden creciente, y valor dice si los dos lados
    quedaron iguales.
    """
    orden = sorted(range(len(instancia)), key=lambda i: instancia[i], reverse=True)
    primer_lado = []
    suma_primero = suma_segundo = 0
    for i in orden:
        if suma_primero <= suma_segundo:        # al lado más liviano
            primer_lado.append(i)
            suma_primero += instancia[i]
        else:
            suma_segundo += instancia[i]
    return suma_primero == suma_segundo, tuple(sorted(primer_lado))
