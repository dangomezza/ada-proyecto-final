"""
Pruebas de las estrategias, con la estructura del notebook de la subasta:

1. Pruebas diseñadas: casos escogidos a mano (bordes, trampas, el ejemplo del
   enunciado), corridos con TODAS las estrategias gracias a parametrize.
2. Verificación cruzada: todas las exactas dan el mismo valor en un caso mediano.
3. Pruebas aleatorias: instancias pequeñas al azar; la primera estrategia exacta
   (la exhaustiva) da la referencia.

Mientras el problema no esté elegido, todo se salta (skip) en vez de fallar.
Las pruebas no demuestran que una implementación sea correcta, pero bajan la
probabilidad de que tenga errores.
"""

import random

import pytest

from proyecto import problema
from proyecto.estrategias import ESTRATEGIAS
from proyecto.instancias import generar_lote

# Casos diseñados: (nombre, instancia, valor esperado).
# Al elegir el problema, llenar como los 13 de la subasta: instancia vacía,
# tamaño mínimo, nada cabe, todo cabe, un elemento que no cabe, trampa para el
# voraz, el ejemplo del enunciado, empates…
CASOS_PRUEBA = []

# Caso mediano para la verificación cruzada: (instancia, valor esperado).
CASO_CRUZADO = None

# Pruebas aleatorias: cuántas, de qué tamaños y con qué semilla. Tamaños
# pequeños, para que la exhaustiva y dividir y conquistar terminen rápido.
ALEATORIAS = {"tamanos": [0, 1, 2, 3, 4, 5], "por_tamano": 5, "semilla": 2026}


def resolver_o_saltar(estrategia, instancia):
    """Corre la estrategia; si aún no está implementada, salta la prueba."""
    try:
        return estrategia.resolver(instancia)
    except NotImplementedError as error:
        pytest.skip(str(error))


def verificar_o_saltar(instancia, resultado, esperado):
    try:
        problema.verificar(instancia, resultado, esperado)
    except NotImplementedError as error:
        pytest.skip(str(error))


def _parametros_casos():
    if not CASOS_PRUEBA:
        return [pytest.param(None, None, id="sin-casos",
                             marks=pytest.mark.skip(reason="aún no hay casos diseñados"))]
    return [pytest.param(instancia, esperado, id=nombre)
            for nombre, instancia, esperado in CASOS_PRUEBA]


@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("instancia, esperado", _parametros_casos())
def test_casos_disenados(estrategia, instancia, esperado):
    """Cada caso diseñado con cada estrategia."""
    resultado = resolver_o_saltar(estrategia, instancia)
    verificar_o_saltar(instancia, resultado, esperado if estrategia.exacta else None)


def test_verificacion_cruzada():
    """Todas las estrategias exactas dan el mismo valor."""
    if CASO_CRUZADO is None:
        pytest.skip("aún no hay caso para la verificación cruzada")
    instancia, esperado = CASO_CRUZADO
    valores = {}
    for estrategia in ESTRATEGIAS:
        if not estrategia.exacta:
            continue
        resultado = resolver_o_saltar(estrategia, instancia)
        verificar_o_saltar(instancia, resultado, esperado)
        valores[estrategia.nombre] = resultado[0]
    assert len(set(valores.values())) == 1, valores


def test_instancias_aleatorias():
    """Todas las estrategias contra la referencia, en instancias al azar."""
    referencia = next(e for e in ESTRATEGIAS if e.exacta)
    try:
        lote = list(generar_lote(problema.generar_instancia, **ALEATORIAS))
    except NotImplementedError as error:
        pytest.skip(str(error))
    for _, n, semilla, instancia in lote:
        esperado, _ = resolver_o_saltar(referencia, instancia)
        for estrategia in ESTRATEGIAS:
            resultado = resolver_o_saltar(estrategia, instancia)
            try:
                problema.verificar(instancia, resultado,
                                   esperado if estrategia.exacta else None)
            except AssertionError as error:
                raise AssertionError(
                    f"«{estrategia.nombre}» falla con n={n}, semilla={semilla}") from error


def test_registro_sin_nombres_repetidos():
    """Cada estrategia del registro tiene un nombre distinto (lo usan el CSV y las gráficas)."""
    nombres = [e.nombre for e in ESTRATEGIAS]
    assert len(nombres) == len(set(nombres))
    assert any(e.exacta for e in ESTRATEGIAS), "hace falta al menos una exacta de referencia"


def test_semilla_reproducible():
    """La misma semilla genera exactamente las mismas instancias."""
    try:
        a = list(generar_lote(problema.generar_instancia, [3], 5, 7))
        b = list(generar_lote(problema.generar_instancia, [3], 5, 7))
    except NotImplementedError as error:
        pytest.skip(str(error))
    assert a == b
    assert all(problema.tamano(inst) == n for _, n, _, inst in a)
    random.seed(0)  # el módulo random global no debe influir
    c = list(generar_lote(problema.generar_instancia, [3], 5, 7))
    assert a == c
