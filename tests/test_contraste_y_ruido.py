"""
Pruebas del contraste con la teoría (proyecto/contraste.py) y del experimento
de ruido (proyecto/ruido.py). No miden tiempos reales salvo el costo del Timer,
que solo se comprueba que sea positivo y pequeño.
"""

import math
import random

from proyecto import contraste, ruido


def test_formulas_de_complejidad():
    assert contraste.formula("fuerza bruta", 10, {}) == 10 * 2 ** 10
    assert contraste.formula("backtracking", 10, {}) == 2 ** 10
    assert contraste.formula("programación dinámica", 10, {10: 1234}) == 1234
    assert math.isclose(contraste.formula("voraz LPT", 8, {}), 24)


def test_intervalo_de_una_razon_constante_es_exacto():
    rng = random.Random(1)
    bajo, alto = contraste.intervalo_razon([2.0] * 50, [8.0] * 50, rng, remuestreos=200)
    assert bajo == alto == 4.0


def test_intervalo_contiene_la_razon_de_medianas():
    rng = random.Random(2)
    a = [rng.uniform(1, 2) for _ in range(300)]
    b = [3 * x for x in a]
    import statistics
    razon = statistics.median(b) / statistics.median(a)
    bajo, alto = contraste.intervalo_razon(a, b, random.Random(3), remuestreos=500)
    assert bajo <= razon <= alto and alto - bajo < 1


def test_casillas_por_tamano_regenera_las_instancias():
    from proyecto.instancias import instancia_desde_semilla
    from proyecto.medir import generador_con_maximo
    filas = [{"instancia": str(i), "n": 6, "semilla": s, "estrategia": e}
             for i, s in enumerate((11, 22, 33)) for e in ("fuerza bruta", "backtracking")]
    casillas = contraste.casillas_por_tamano(filas, "1000")
    generador = generador_con_maximo("1000")
    esperadas = sorted(6 * (sum(instancia_desde_semilla(generador, 6, s)) // 2 + 1)
                       for s in (11, 22, 33))
    assert casillas == {6: esperadas[1]}


def test_tabla_omite_cotas_que_no_describen_nada():
    filas = [{"estrategia": "backtracking", "de_n": 25, "a_n": 50, "razon_medida": 1.2,
              "ic_bajo": 1.1, "ic_alto": 1.3, "razon_teorica": 2.0 ** 25},
             {"estrategia": "voraz LPT", "de_n": 25, "a_n": 50, "razon_medida": 2.04,
              "ic_bajo": 2.03, "ic_alto": 2.04, "razon_teorica": 2.43}]
    assert contraste.sin_teorico(filas) == {"backtracking"}
    texto = contraste.tabla_contraste(filas)
    assert r"\multicolumn{2}{c}{backtracking}" in texto
    assert r"\multicolumn{3}{c}{voraz LPT}" in texto and "2{,}43" in texto
    assert "33554432" not in texto


def test_coeficiente_de_variacion():
    assert ruido._cv([5.0, 5.0, 5.0]) == 0
    assert math.isclose(ruido._cv([1.0, 3.0]), math.sqrt(2) / 2)
    assert ruido._cv([7.0]) == 0


def test_costo_del_timer_es_pequeno():
    vacios = ruido.costo_del_timer(200)
    assert len(vacios) == 200 and all(0 < t < 1 for t in vacios)      # menos de 1 ms


def test_tabla_de_ruido_formato():
    texto = ruido.tabla_ruido([{"estrategia": "backtracking", "n": 24, "instancias": 30,
                                "mediana_ms": 47.9, "cv_repeticiones": 0.0123,
                                "cv_instancias": 0.87, "razon_principal": 1.004}])
    assert r"1{,}2\,\%" in texto and r"87{,}0\,\%" in texto and "1{,}00" in texto


def test_ruido_por_estrategia_anterior(tmp_path):
    import csv
    filas = [["instancia", "n", "semilla", "estrategia", "ronda", "posicion", "tiempo_ms"],
             [0, 18, 1, "fuerza bruta", 1, 1, "100"], [0, 18, 1, "voraz LPT", 1, 2, "0.010"],
             [0, 18, 1, "voraz LPT", 2, 1, "0.004"], [0, 18, 1, "fuerza bruta", 2, 2, "101"]]
    with (tmp_path / "ruido.csv").open("w", newline="", encoding="utf-8") as archivo:
        csv.writer(archivo).writerows(filas)
    salida = {(f["estrategia"], f["anterior"]): f["mediana_ms"] for f in ruido.por_anterior(tmp_path)}
    assert salida[("voraz LPT", "fuerza bruta")] == 0.010
    assert salida[("voraz LPT", "ninguna")] == 0.004
    assert salida[("fuerza bruta", "voraz LPT")] == 101
