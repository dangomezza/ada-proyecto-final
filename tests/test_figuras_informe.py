"""
Pruebas de las figuras de datos del informe (proyecto/figuras_informe.py).

Cada figura se dibuja desde los CSV de resultados/ (solo se leen) en una carpeta
temporal, y se comprueba que el PDF y el PNG existan. Las cifras de las dos figuras
didácticas se comparan con lo que ya está en los CSV: el intervalo bootstrap con
contraste.csv y la prueba de signos con significancia.csv. Si resultados/ no está (una
copia sin datos), esas pruebas se saltan; las de datos sintéticos corren siempre.
"""

import csv
import math
import random
from pathlib import Path

import pytest

from proyecto import contraste, figuras_informe
from proyecto.estadisticas import prueba_de_signos

RESULTADOS = Path(__file__).resolve().parent.parent / "resultados"
con_datos = pytest.mark.skipif(not (RESULTADOS / "dificil" / "tiempos.csv").exists(),
                               reason="sin resultados/ medidos")


def _existe(ruta):
    assert ruta is not None
    assert ruta.suffix == ".pdf" and ruta.exists() and ruta.stat().st_size > 0
    assert ruta.with_suffix(".png").exists()


# ------------------------------------------------- cada figura, con los datos reales

@con_datos
@pytest.mark.parametrize("familia", ["dificil", "facil"])
@pytest.mark.parametrize("funcion", [figuras_informe.figura_contraste,
                                     figuras_informe.figura_parejas,
                                     figuras_informe.figura_memoria])
def test_figuras_por_familia(funcion, familia, tmp_path):
    ruta = funcion(RESULTADOS / familia, destino=tmp_path)
    _existe(ruta)
    assert ruta.parent == tmp_path


@con_datos
@pytest.mark.parametrize("funcion", [figuras_informe.figura_lenguajes,
                                     figuras_informe.figura_bootstrap,
                                     figuras_informe.figura_signos])
def test_figuras_de_la_familia_dificil(funcion, tmp_path):
    _existe(funcion(RESULTADOS / "dificil", destino=tmp_path))


@con_datos
def test_figura_distribucion(tmp_path):
    _existe(figuras_informe.figura_distribucion(RESULTADOS / "facil", destino=tmp_path))


@con_datos
@pytest.mark.parametrize("funcion", [figuras_informe.figura_aciertos,
                                     figuras_informe.figura_ruido,
                                     figuras_informe.figura_sumas])
def test_figuras_de_las_dos_familias(funcion, tmp_path):
    ruta = funcion(RESULTADOS, destino=tmp_path)
    _existe(ruta)
    assert ruta.parent == tmp_path


def test_sin_csv_la_figura_se_omite(tmp_path):
    """Una carpeta de escenario no trae recursos ni C: esas figuras no se dibujan."""
    vacia = tmp_path / "dificil"
    vacia.mkdir()
    assert figuras_informe.por_familia(vacia, "dificil") == []
    assert figuras_informe.conjuntas(tmp_path) == []
    assert not (vacia / "graficas").exists() or not any((vacia / "graficas").iterdir())


# ------------------------------- las figuras coinciden con los resúmenes de la misma corrida

@con_datos
def test_bootstrap_da_el_intervalo_de_contraste_csv():
    """La primera razón de FB en la familia difícil y su intervalo, los mismos de contraste.csv."""
    from proyecto.estadisticas import leer_tiempos
    filas = leer_tiempos(RESULTADOS / "dificil" / "tiempos.csv")
    a, b, observada, razones, bajo, alto = figuras_informe.razones_bootstrap(filas,
                                                                             "fuerza bruta")
    with (RESULTADOS / "dificil" / "contraste.csv").open(newline="", encoding="utf-8") as f:
        primera = next(csv.DictReader(f))
    assert (a, b) == (int(primera["de_n"]), int(primera["a_n"]))
    assert len(razones) == contraste.REMUESTREOS
    assert math.isclose(observada, float(primera["razon_medida"]), rel_tol=1e-12)
    assert math.isclose(bajo, float(primera["ic_bajo"]), rel_tol=1e-12)
    assert math.isclose(alto, float(primera["ic_alto"]), rel_tol=1e-12)


@con_datos
@pytest.mark.parametrize("a, b", [
    ("fuerza bruta", "programación dinámica"),
    ("backtracking", "Karmarkar-Karp"),
])
def test_conteos_de_signos_coinciden_con_significancia(a, b):
    from proyecto.estadisticas import leer_tiempos
    filas = leer_tiempos(RESULTADOS / "dificil" / "tiempos.csv")
    mas, menos, empates, p = figuras_informe.conteo_signos(filas, a, b, 6)
    instancias = len({f["instancia"] for f in filas if f["n"] == 6})
    assert mas + menos + empates == instancias
    with (RESULTADOS / "dificil" / "significancia.csv").open(newline="", encoding="utf-8") as f:
        fila = next(r for r in csv.DictReader(f) if (r["n"], r["a"], r["b"]) == ("6", a, b))
    assert math.isclose(p, float(fila["p_signos"]), rel_tol=1e-9)
    assert math.isclose(float(fila["porcentaje_a_mas_lenta"]), 100 * mas / instancias)


# ------------------------------------------------------------ con datos sintéticos

def _filas(rng, estrategias, tamanos, por_tamano):
    filas, ident = [], 0
    for n in tamanos:
        for _ in range(por_tamano):
            for e in estrategias:
                filas.append({"instancia": str(ident), "n": n, "estrategia": e,
                              "tiempo_ms": rng.lognormvariate(n / 4, 0.4)})
            ident += 1
    return filas


def test_bootstrap_reproduce_contrastar_aunque_no_sea_la_primera():
    """Las razones de la segunda estrategia salen del mismo rng, ya avanzado por la primera."""
    rng = random.Random(5)
    filas = _filas(rng, ["fuerza bruta", "backtracking"], [6, 8, 10], 40)
    tiempos = {}
    for f in filas:
        tiempos.setdefault((f["estrategia"], f["n"]), []).append(f["tiempo_ms"])
    generador = random.Random(contraste.SEMILLA)
    esperado = {}
    for e in ("fuerza bruta", "backtracking"):
        for x, y in ((6, 8), (8, 10)):
            intervalo = contraste.intervalo_razon(tiempos[(e, x)], tiempos[(e, y)], generador)
            esperado.setdefault(e, intervalo)
    for e in ("fuerza bruta", "backtracking"):
        *_, bajo, alto = figuras_informe.razones_bootstrap(filas, e)
        assert (bajo, alto) == esperado[e]


def test_conteo_de_signos_sintetico():
    filas = []
    for i, (ta, tb) in enumerate([(2, 1), (2, 1), (1, 2), (3, 3), (5, 1)]):
        filas += [{"instancia": str(i), "n": 6, "estrategia": "A", "tiempo_ms": ta},
                  {"instancia": str(i), "n": 6, "estrategia": "B", "tiempo_ms": tb}]
    mas, menos, empates, p = figuras_informe.conteo_signos(filas, "A", "B", 6)
    assert (mas, menos, empates) == (3, 1, 1)
    assert p == prueba_de_signos([1, 1, -1, 0, 4])
    assert figuras_informe.conteo_signos(filas, "A", "B", 8) is None


@pytest.mark.parametrize("ta, tb", [(2, 1), (1, 2), (1, 1)])
def test_figura_signos_con_unanimidad_o_todo_empatado(tmp_path, ta, tb):
    """A siempre más lenta, siempre más rápida, o todo empatado: la figura se dibuja igual."""
    with (tmp_path / "tiempos.csv").open("w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(["instancia", "n", "semilla", "estrategia", "tiempo_ms", "valor",
                           "diferencia", "orden"])
        for i in range(20):
            escritor.writerow([i, 6, i, "A", ta, "True", "", 2 * i])
            escritor.writerow([i, 6, i, "B", tb, "True", "", 2 * i + 1])
    ruta = figuras_informe.figura_signos(tmp_path, destino=tmp_path / "signos", casos=[("A", "B")])
    assert ruta is not None


def test_binomial_suma_uno_y_es_simetrica():
    p = figuras_informe._binomial(997)
    assert math.isclose(p.sum(), 1, rel_tol=1e-9)
    assert math.isclose(p[452], p[545], rel_tol=1e-9)
    # Las dos colas de la figura son exactamente el valor p de la prueba de signos.
    colas = p[:453].sum() + p[545:].sum()
    assert math.isclose(colas, prueba_de_signos([1] * 452 + [-1] * 545), rel_tol=1e-9)


def test_marcas_de_los_ejes():
    assert figuras_informe._bytes(1e3) == "1 KB"
    assert figuras_informe._bytes(1e8) == "100 MB"
    assert figuras_informe._bytes(2e3) == ""
    assert figuras_informe._porcentaje_log(0.1) == "0,1 %"
    assert figuras_informe._coma(3.805) == "3,805"
