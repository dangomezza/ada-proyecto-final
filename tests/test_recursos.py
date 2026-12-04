"""
Pruebas del experimento complementario (proyecto/recursos.py): que los
contadores de operaciones y la medición de memoria digan la verdad.

Cada contador se compara con algo que no comparte su código:
- la fuerza bruta revisa los 2^n subconjuntos exactamente cuando la respuesta
  es no (la respuesta la da la programación dinámica);
- el backtracking nunca pasa de los 2^n - 1 nodos del árbol completo, y en la
  trampa de paridad visita los nodos que dice el informe;
- la fórmula de casillas de la tabla coincide con las veces que corre su línea
  interna, contadas con sys.settrace;
- la memoria de la tabla es al menos la de sus casillas (8 bytes cada una) y
  no mucho más.
"""

import random
import sys

import pytest

from proyecto import recursos
from proyecto.estrategias import fuerza_bruta, karmarkar_karp, programacion_dinamica
from proyecto.medir import datos_maquina


def _instancias(semilla, cantidad, n_max, maximo):
    rng = random.Random(semilla)
    for _ in range(cantidad):
        n = rng.randint(1, n_max)
        yield tuple(rng.randint(1, maximo) for _ in range(n))


@pytest.mark.parametrize("semilla", range(3))
def test_fuerza_bruta_revisa_todo_solo_si_la_respuesta_es_no(semilla):
    for instancia in _instancias(semilla, 60, 12, 30):
        existe, _ = programacion_dinamica.resolver(instancia)
        revisados = recursos.contar_operaciones("fuerza bruta", instancia)
        assert (revisados == 2 ** len(instancia)) == (not existe), instancia
        assert 1 <= revisados <= 2 ** len(instancia)


def test_fuerza_bruta_ejemplo_contado_a_mano():
    # (1, 2, 3, 4): el vacío, los 4 de un elemento y (1,2), (1,3), (1,4); este suma 5.
    assert recursos.contar_operaciones("fuerza bruta", (1, 2, 3, 4)) == 8
    assert recursos.contar_operaciones("fuerza bruta", (1, 2, 5)) == 8     # no: los 2^3


@pytest.mark.parametrize("semilla", range(3))
def test_backtracking_no_pasa_del_arbol_completo(semilla):
    for instancia in _instancias(semilla, 60, 14, 2 ** 14):
        nodos = recursos.contar_operaciones("backtracking", instancia)
        assert 0 <= nodos <= 2 ** len(instancia) - 1, instancia


@pytest.mark.parametrize("n, nodos", [(8, 76), (12, 1121), (16, 16_444)])
def test_backtracking_trampa_de_paridad(n, nodos):
    """Las cifras del recuadro «Punto ciego de las podas» del informe."""
    assert recursos.contar_operaciones("backtracking", (2,) * (n - 1) + (4,)) == nodos


def test_backtracking_sin_explorar():
    # (1, 2, 5): el 5 ya pasa de la mitad, 4, y retorna antes de llamar a explorar.
    assert recursos.contar_operaciones("backtracking", (1, 2, 5)) == 0


def _lineas_internas_de_la_tabla(instancia):
    """Cuántas veces corre la línea que llena una casilla, contadas con settrace."""
    codigo = programacion_dinamica.resolver.__code__
    linea = next(numero for numero, texto in enumerate(
        open(codigo.co_filename, encoding="utf-8"), start=1)
        if "actual[s] = anterior[s]" in texto)
    cuenta = 0

    def rastro(marco, evento, _argumento):
        nonlocal cuenta
        if marco.f_code is codigo and evento == "line" and marco.f_lineno == linea:
            cuenta += 1
        return rastro

    sys.settrace(rastro)
    try:
        programacion_dinamica.resolver(instancia)
    finally:
        sys.settrace(None)
    return cuenta


def test_formula_de_casillas_coincide_con_lo_que_corre():
    for instancia in list(_instancias(7, 25, 10, 40)) + [(), (3,), (1, 2, 4)]:
        assert recursos.casillas_tabla(instancia) == _lineas_internas_de_la_tabla(instancia)


def test_contadores_dejan_todo_como_estaba():
    perfil_antes = sys.getprofile()
    recursos.contar_operaciones("backtracking", (3, 1, 1, 2, 2, 1))
    recursos.contar_operaciones("fuerza bruta", (3, 1, 1, 2, 2, 1))
    assert sys.getprofile() is perfil_antes
    from itertools import combinations
    assert fuerza_bruta.combinations is combinations
    with pytest.raises(ValueError):
        recursos.contar_operaciones("otra", (1, 1))


def test_memoria_de_la_tabla():
    instancia = (1,) * 400                 # S = 400: 401 filas de 201 casillas
    casillas = 401 * 201
    memoria = recursos.medir_memoria(programacion_dinamica.resolver, instancia)
    assert 8 * casillas <= memoria <= 1.2 * 8 * casillas


def test_memoria_crece_con_la_pila_y_no_cuenta_la_instancia():
    from proyecto.estrategias import backtracking
    poco = recursos.medir_memoria(backtracking.resolver, (1,) * 100)
    mucho = recursos.medir_memoria(backtracking.resolver, (1,) * 1000)
    assert 0 < poco < mucho
    # Karmarkar-Karp guarda O(n): el montículo y las n - 1 parejas. Diez veces
    # más números deben costar del orden de diez veces más, no cien.
    mil = recursos.medir_memoria(karmarkar_karp.resolver, tuple(range(1, 1_001)))
    diez_mil = recursos.medir_memoria(karmarkar_karp.resolver, tuple(range(1, 10_001)))
    assert 0 < mil < diez_mil < 20 * mil
    assert diez_mil < 400 * 10_000


def test_tabla_de_recursos_formato():
    resumen = [{"estrategia": "programación dinámica", "n": 16, "instancias": 1000,
                "mediana_operaciones": 4_000_000, "maximo_operaciones": 6_000_000,
                "mediana_memoria_bytes": 32_100_000, "maximo_memoria_bytes": 1_050_000_000,
                "mediana_us_por_operacion": 0.0405}]
    texto = recursos.tabla_recursos(resumen)
    assert r"32{,}1\,MB" in texto and r"1{,}05\,GB" in texto and "0{,}041" in texto


def test_datos_maquina_completos():
    datos = datos_maquina()
    for clave in ("procesador", "arquitectura", "nucleos", "python", "librerias"):
        assert datos[clave] is not None
    assert {"matplotlib", "numpy", "pytest"} <= set(datos["librerias"])


def test_spearman():
    assert recursos.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1
    assert recursos.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == -1
    assert recursos.spearman([1, 2, 3], [5, 5, 5]) is None
    assert recursos._rangos([3, 1, 3, 2]) == [3.5, 1, 3.5, 2]


def test_karmarkar_karp_calcula_n_menos_1_diferencias():
    """Cada vuelta saca dos números y mete uno: n - 1 diferencias, sin importar los datos."""
    assert recursos.contar_operaciones("Karmarkar-Karp", (8, 7, 6, 5, 4)) == 4
    assert recursos.contar_operaciones("Karmarkar-Karp", (5,)) == 0
    assert recursos.contar_operaciones("Karmarkar-Karp", ()) == 0
