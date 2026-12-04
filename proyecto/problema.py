"""
El problema del proyecto: PARTITION, versión de decisión.

Enunciado (Aponte, correo del 15-nov-2026): «Determinar si un multiconjunto de
enteros positivos A = {a1, …, an} se puede dividir en dos subconjuntos con sumas
exactas e iguales».

Sus ejemplos:
- {1, 2, 3, 4} -> sí: {1, 4} y {2, 3} suman 5 cada uno.
- {1, 2, 5}    -> no: cada lado tendría que sumar 4, y el 5 solo ya se pasa.

Representación que comparten todas las estrategias:
- Instancia: una tupla de enteros positivos, p. ej. (1, 2, 3, 4). Puede tener
  repetidos (es un multiconjunto). Tupla y no lista para que ninguna estrategia
  la modifique por accidente.
- Resultado: la tupla (valor, solucion).
  - valor (bool): la respuesta, sí (True) o no (False).
  - solucion: las POSICIONES de los números que van al primer subconjunto, en
    orden creciente; el resto va al segundo. Posiciones y no valores porque hay
    repetidos: en (3, 3) hay que decir cuál de los dos 3 va a cada lado.
    Es None cuando la respuesta es no; un «sí» siempre trae su partición, que
    es lo que permite comprobarlo. Aponte (20-nov) dijo que es bueno
    devolverla además del sí/no.

Caso vacío: () da sí (dos subconjuntos vacíos, los dos suman 0).
"""

import random

NOMBRE = "Partition"

# Valor máximo por defecto de cada número: el de la familia «fácil» del
# experimento. La «difícil» usa 2^n (ver medir.generador_con_maximo): según
# Mertens (1998) y Hayes (2002), las instancias difíciles aparecen cuando los
# números tienen casi tantos bits como elementos hay.
MAXIMO_POR_DEFECTO = 1000


def tamano(instancia):
    """
    Tamaño de una instancia: la variable n de los análisis de complejidad.

    Parámetros:
    instancia (tuple[int]): los números.

    Retorna:
    int: cuántos números tiene (con repetidos).
    """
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
        # Un número cambia en 1 (sube, o baja si ya está en el máximo): la
        # suma pasa a ser par y todos siguen entre 1 y maximo.
        i = rng.randrange(n)
        numeros[i] += 1 if numeros[i] < maximo else -1
    return tuple(numeros)


def sumas(instancia, solucion):
    """
    Las sumas de los dos lados de una partición.

    Parámetros:
    instancia (tuple[int]): los números.
    solucion (tuple[int]): posiciones de los que van al primer lado.

    Retorna:
    tuple: (suma del primer lado, suma del segundo lado).
    """
    primero = sum(instancia[i] for i in solucion)
    return primero, sum(instancia) - primero


def verificar(instancia, resultado, esperado=None):
    """
    Verifica que una estrategia haya respondido bien.

    Parámetros:
    instancia (tuple[int]): la instancia que se resolvió.
    resultado (tuple): (valor, solucion) que retornó la estrategia.
    esperado (bool | None): la respuesta correcta, si se conoce. Si es None
                            (Karmarkar-Karp, aproximada), solo se revisa que lo que la
                            estrategia afirma sea cierto.

    Retorna:
    None. Falla con AssertionError si algo no cuadra.

    Qué revisa:
    1. valor es un bool y, si se conoce la respuesta, coincide con ella.
    2. Si hay solucion: son posiciones válidas y sin repetir, y las sumas
       cuadran con valor (lados iguales si dijo sí, distintos si dijo no).
    3. Un «sí» siempre trae su partición, con las posiciones en orden creciente:
       sin ella no habría con qué comprobarlo.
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
