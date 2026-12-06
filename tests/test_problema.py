"""Pruebas del generador y de los errores que debe detectar el verificador."""

import random

import pytest

from proyecto import problema


def test_generar_instancia():
    rng = random.Random(1)
    for n in range(0, 30):
        instancia = problema.generar_instancia(rng, n, maximo=50)
        assert isinstance(instancia, tuple)
        assert problema.tamano(instancia) == n
        assert all(isinstance(x, int) and 1 <= x <= 50 for x in instancia)
        assert sum(instancia) % 2 == 0


def test_suma_par_tambien_en_el_borde():
    # Con maximo = 2 la corrección a veces tiene que bajar un número en vez de subirlo.
    rng = random.Random(3)
    for _ in range(200):
        instancia = problema.generar_instancia(rng, 5, maximo=2)
        assert sum(instancia) % 2 == 0 and set(instancia) <= {1, 2}


def test_suma_libre_produce_impares():
    rng = random.Random(2)
    sumas = {sum(problema.generar_instancia(rng, 6, maximo=9, suma_par=False)) % 2 for _ in range(50)}
    assert sumas == {0, 1}


def test_maximo_uno_con_suma_par_no_se_puede():
    with pytest.raises(ValueError):
        problema.generar_instancia(random.Random(0), 3, maximo=1)


def test_verificar_acepta_lo_correcto():
    problema.verificar((1, 2, 3, 4), (True, (0, 3)), True)    # {1,4} y {2,3}
    problema.verificar((1, 2, 3, 4), (True, (1, 2)), None)
    problema.verificar((1, 2, 5), (False, None), False)
    problema.verificar((), (True, ()), True)
    problema.verificar((3, 3), (True, (1,)), True)            # repetidos: cualquiera de los dos 3
    problema.verificar((3, 3, 2, 2, 2), (False, (0, 2, 3)), None)  # Karmarkar-Karp entrega un reparto desigual en una instancia con partición.


@pytest.mark.parametrize("instancia, resultado, esperado", [
    ((1, 2, 3, 4), (False, None), True),
    ((1, 2, 5), (True, None), False),
    ((1, 2, 3, 4), (True, (0, 1)), True),       # dijo sí, pero 1+2 no es 3+4
    ((1, 2, 3, 4), (True, (0, 4)), True),       # posición fuera de rango
    ((1, 2, 3, 4), (True, (0, 0, 3)), None),    # posición repetida
    ((1, 2, 3, 4), (True, None), None),         # Falta el certificado de la respuesta afirmativa.
    ((1, 2, 3, 4), (True, None), True),         # Falta el certificado aunque se conoce la respuesta.
    ((1, 2, 3, 4), (True, (3, 0)), True),       # posiciones desordenadas
    ((1, 2, 3, 4), (False, (0, 3)), None),      # El reparto tiene sumas iguales y la respuesta es no.
    ((1, 2, 3, 4), (1, (0, 3)), True),          # valor que no es bool
])
def test_verificar_rechaza_lo_incorrecto(instancia, resultado, esperado):
    with pytest.raises(AssertionError):
        problema.verificar(instancia, resultado, esperado)
