"""
El problema del proyecto: PARTITION, versión de decisión.

Enunciado: «Determinar si un multiconjunto de enteros positivos
A = {a1, …, an} se puede dividir en dos subconjuntos con sumas exactas e
iguales».

Ejemplos del enunciado:
- {1, 2, 3, 4} -> sí: {1, 4} y {2, 3} suman 5 cada uno.
- {1, 2, 5}    -> no: cada lado tendría que sumar 4, y el 5 solo ya se pasa.

Representación que comparten todas las estrategias:
- Instancia: una tupla de enteros positivos, p. ej. (1, 2, 3, 4). Puede tener
  repetidos (es un multiconjunto). Tupla y no lista para que ninguna estrategia
  la modifique por accidente.
- Resultado: la tupla (valor, solucion).
  - valor (bool): la respuesta, sí (True) o no (False).
  - solucion: las posiciones del primer lado en orden creciente. En (3, 3)
    las posiciones distinguen cuál de los dos 3 va a cada lado. Un «sí»
    siempre trae su partición. Si la respuesta es no, las exactas devuelven
    None y Karmarkar-Karp devuelve las posiciones de su reparto.

La instancia vacía () da sí. Los dos lados están vacíos y suman 0.
"""

import random

NOMBRE = "Partition"

# Valor máximo por defecto de cada número: el de la familia «fácil» del
# experimento. La «difícil» usa 2^n (ver medir.generador_con_maximo): según
# Mertens (1998) y Hayes (2002), las instancias difíciles aparecen cuando los
# números tienen casi tantos bits como elementos hay.
MAXIMO_POR_DEFECTO = 1000


def tamano(instancia):
    """Devuelve la cantidad de números, incluidos los repetidos."""
    return len(instancia)


def generar_instancia(rng: random.Random, n: int, maximo: int = MAXIMO_POR_DEFECTO,
                      suma_par: bool = True):
    """
    Genera una instancia aleatoria de tamaño n.

    Parámetros:
    rng (random.Random): generador de números aleatorios. Se usa SOLO este,
                         nunca el módulo random global: así la misma semilla
                         produce siempre la misma instancia.
    n (int): cuántos números.
    maximo (int): cada número sale al azar entre 1 y maximo.
    suma_par (bool): si es True, se garantiza que la suma total sea par.
                     Con suma impar la respuesta es «no» sin hacer nada, y la
                     mitad del experimento mediría eso; las pruebas usan False
                     para incluir también esos casos.

    Precondiciones:
    - n >= 0 y maximo >= 1.
    - Si suma_par es True y n > 0, maximo >= 2 (con solo unos no se puede
      corregir la paridad).

    Retorna:
    tuple[int]: n enteros entre 1 y maximo.
    """
    if suma_par and n > 0 and maximo < 2:
        raise ValueError("con maximo = 1 no se puede garantizar una suma par")
    numeros = [rng.randint(1, maximo) for _ in range(n)]
    if suma_par and sum(numeros) % 2 == 1:
        i = rng.randrange(n)
        numeros[i] += 1 if numeros[i] < maximo else -1
    return tuple(numeros)


def sumas(instancia, solucion):
    """Devuelve las sumas de los dos lados del reparto en el orden dado por solucion."""
    primero = sum(instancia[i] for i in solucion)
    return primero, sum(instancia) - primero


def verificar(instancia, resultado, esperado=None):
    """Verifica la respuesta y el reparto mediante AssertionError.

    Si esperado se conoce, lo compara con valor. Si hay reparto, comprueba
    que las posiciones estén en orden creciente, sin repetir y dentro del rango,
    y que las sumas coincidan con la respuesta. Un sí exige un certificado.
    """
    valor, solucion = resultado
    assert isinstance(valor, bool), f"valor debe ser True o False, no {valor!r}"
    if esperado is not None:
        assert valor == esperado, f"respondió {valor} y la respuesta es {esperado}"

    if solucion is None:
        assert not valor, "dijo «sí» sin dar la partición"
        return

    posiciones = list(solucion)
    assert posiciones == sorted(posiciones), f"posiciones desordenadas: {solucion}"
    assert all(isinstance(i, int) and 0 <= i < len(instancia) for i in posiciones), \
        f"posiciones fuera de rango: {solucion}"
    assert len(set(posiciones)) == len(posiciones), f"posiciones repetidas: {solucion}"
    izquierda, derecha = sumas(instancia, posiciones)
    if valor:
        assert izquierda == derecha, f"dijo sí, pero los lados suman {izquierda} y {derecha}"
    else:
        assert izquierda != derecha, "dijo no, pero la partición que dio es perfecta"
