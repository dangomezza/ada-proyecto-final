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
    assert math.isclose(contraste.formula("Karmarkar-Karp", 8, {}), 24)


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


def _lote_y_csv(tmp_path, maximo, tamanos, por_tamano, semilla):
    """Un lote real (semillas de getrandbits(32)) y su tiempos.csv escrito con medir."""
    from proyecto.estrategias import ESTRATEGIAS
    from proyecto.instancias import generar_lote
    from proyecto.medir import generador_con_maximo, medir
    generador = generador_con_maximo(maximo)
    lote = list(generar_lote(generador, tamanos, por_tamano, semilla))
    pd = [e for e in ESTRATEGIAS if e.nombre == "programación dinámica"]
    ruta = medir(pd, lote, tmp_path / "tiempos.csv", avisar=lambda _: None)
    return lote, ruta


def test_casillas_desde_el_csv_son_las_de_las_instancias_originales(tmp_path):
    """
    El recorrido completo lote -> tiempos.csv -> leer_tiempos -> casillas_por_tamano
    debe regenerar las MISMAS instancias del lote. Si la semilla llegara como
    texto, random.Random("123") daría otras.
    """
    import statistics
    from proyecto.estadisticas import leer_tiempos
    lote, ruta = _lote_y_csv(tmp_path, "1000", [6, 9], 15, 2026)
    filas = leer_tiempos(ruta)
    assert all(isinstance(f["semilla"], int) for f in filas)
    esperadas = {n: statistics.median(n * (sum(inst) // 2 + 1)
                                      for _, m, _, inst in lote if m == n)
                 for n in (6, 9)}
    assert contraste.casillas_por_tamano(filas, "1000") == esperadas


def test_casillas_aceptan_la_semilla_como_texto(tmp_path):
    """Defensa en la frontera: aunque alguien lea el CSV a mano, la semilla se pasa a int."""
    import csv
    lote, ruta = _lote_y_csv(tmp_path, "2^n", [8], 9, 7)
    with ruta.open(newline="", encoding="utf-8") as archivo:
        filas = [dict(f, n=int(f["n"])) for f in csv.DictReader(archivo)]
    assert all(isinstance(f["semilla"], str) for f in filas)
    import statistics
    esperada = statistics.median(8 * (sum(inst) // 2 + 1) for *_, inst in lote)
    assert contraste.casillas_por_tamano(filas, "2^n") == {8: esperada}


def test_casillas_de_recursos_coinciden_con_las_del_contraste(tmp_path):
    """
    Para cada instancia de suma par, las casillas que cuenta recursos.py sobre la
    instancia original son las que el contraste reconstruye desde el CSV (con
    suma impar recursos cuenta 0: la tabla no se llena).
    """
    from proyecto.estadisticas import leer_tiempos
    from proyecto.recursos import contar_operaciones
    lote, ruta = _lote_y_csv(tmp_path, "1000", [5, 7, 10], 10, 99)
    filas = leer_tiempos(ruta)
    originales = {str(ident): inst for ident, _, _, inst in lote}
    pares = 0
    for f in filas:
        de_recursos = contar_operaciones("programación dinámica", originales[f["instancia"]])
        de_contraste = contraste.casillas_por_tamano([f], "1000")[f["n"]]
        if sum(originales[f["instancia"]]) % 2 == 0:
            assert de_recursos == de_contraste
            pares += 1
        else:
            assert de_recursos == 0
    assert pares > 0


def test_tabla_omite_cotas_que_no_describen_nada():
    filas = [{"estrategia": "backtracking", "de_n": 25, "a_n": 50, "razon_medida": 1.2,
              "ic_bajo": 1.1, "ic_alto": 1.3, "razon_teorica": 2.0 ** 25},
             {"estrategia": "Karmarkar-Karp", "de_n": 25, "a_n": 50, "razon_medida": 2.04,
              "ic_bajo": 2.03, "ic_alto": 2.04, "razon_teorica": 2.43}]
    assert contraste.sin_teorico(filas) == {"backtracking"}
    texto = contraste.tabla_contraste(filas)
    assert r"\multicolumn{2}{c}{backtracking}" in texto
    assert r"\multicolumn{3}{c}{Karmarkar-Karp}" in texto and "2{,}43" in texto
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
             [0, 18, 1, "fuerza bruta", 1, 1, "100"], [0, 18, 1, "Karmarkar-Karp", 1, 2, "0.010"],
             [0, 18, 1, "Karmarkar-Karp", 2, 1, "0.004"], [0, 18, 1, "fuerza bruta", 2, 2, "101"]]
    with (tmp_path / "ruido.csv").open("w", newline="", encoding="utf-8") as archivo:
        csv.writer(archivo).writerows(filas)
    salida = {(f["estrategia"], f["anterior"]): f["mediana_ms"] for f in ruido.por_anterior(tmp_path)}
    assert salida[("Karmarkar-Karp", "fuerza bruta")] == 0.010
    assert salida[("Karmarkar-Karp", "primera de la ronda")] == 0.004
    assert salida[("fuerza bruta", "Karmarkar-Karp")] == 101
