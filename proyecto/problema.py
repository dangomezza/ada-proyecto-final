"""
El problema del proyecto: lo que comparten todas las estrategias.

El problema todavía NO está acordado con el profesor Aponte. Cuando lo esté:

1. Escribir el enunciado completo en este docstring (y un resumen en el README).
2. Decidir cómo es una instancia: una tupla, un diccionario o una dataclass.
   Todas las estrategias reciben exactamente ese objeto.
3. Implementar las tres funciones de abajo.

Convención para todo el proyecto (la misma del notebook de la subasta):
cada estrategia retorna una tupla ``(valor, solucion)``, donde ``valor`` es lo
que se optimiza y ``solucion`` es lo que permite comprobarlo.
"""

import random

NOMBRE = "por definir"


def tamano(instancia):
    """
    Tamaño de una instancia: la variable n de los análisis de complejidad.

    Parámetros:
    instancia: una instancia del problema.

    Retorna:
    int: el tamaño n. Si el problema tiene dos variables de tamaño (por
         ejemplo, N oferentes y A acciones), se elige la que se va a hacer
         crecer en el experimento y la otra se fija en el generador.
    """
    raise NotImplementedError("problema.tamano: falta elegir el problema")


def generar_instancia(rng: random.Random, n: int):
    """
    Genera una instancia aleatoria de tamaño n.

    Parámetros:
    rng (random.Random): generador de números aleatorios. Se usa SOLO este,
                         nunca el módulo random global: así la misma semilla
                         produce siempre la misma instancia.
    n (int): tamaño de la instancia.

    Precondiciones:
    - n es un entero mayor o igual que 0.

    Retorna:
    una instancia válida del problema, con tamano(instancia) == n.
    """
    raise NotImplementedError("problema.generar_instancia: falta elegir el problema")


def verificar(instancia, resultado, esperado=None):
    """
    Verifica que una estrategia retorne una solución válida con el valor esperado.

    Es el equivalente de verificar_subasta en el notebook de la subasta: revisa
    el valor y además que la solución cumpla todas las restricciones y que su
    valor sea el que la estrategia dice.

    Parámetros:
    instancia: la instancia que se resolvió.
    resultado (tuple): (valor, solucion) que retornó la estrategia.
    esperado: el valor óptimo conocido. Si es None, solo se revisa que la
              solución sea válida (para voraces, aproximados o probabilísticos,
              que no siempre dan el óptimo).

    Retorna:
    None. Falla con AssertionError si algo no cuadra.
    """
    raise NotImplementedError("problema.verificar: falta elegir el problema")
