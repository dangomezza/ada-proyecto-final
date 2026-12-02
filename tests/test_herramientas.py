"""
Pruebas de las herramientas del experimento (generador, medidor, estadísticas,
gráficas), independientes del problema del proyecto.

Para no depender de él usan un problema de juguete: el máximo de una lista,
con dos «estrategias» triviales. No es parte del proyecto; solo comprueba que
la tubería instancias -> CSV -> resumen -> gráficas funciona de punta a punta.
"""

import csv
import json
import random

import pytest

import math

from proyecto.estadisticas import (aciertos, discrepancias, leer_tiempos, resumen,
                                   significancia, wilcoxon)
from proyecto.estrategias import ESTRATEGIAS, Estrategia
from proyecto.graficas import graficar_cajas, graficar_cajas_juntas, graficar_medianas
from proyecto.instancias import generar_lote, instancia_desde_semilla
from proyecto.medir import (COLUMNAS, con_topes, diferencia_de, generador_con_maximo, medir,
                            medir_llamado)
from proyecto.timer import Timer, TimerError


def lista_aleatoria(rng: random.Random, n: int):
    return [rng.randint(-100, 100) for _ in range(n)]


def maximo_recorrido(lista):
    mejor = None
    for x in lista:
        if mejor is None or x > mejor:
            mejor = x
    return mejor, mejor


def maximo_ordenando(lista):
    if not lista:
        return None, None
    return sorted(lista)[-1], sorted(lista)[-1]


def sin_implementar(lista):
    raise NotImplementedError("estrategia de prueba sin implementar")


JUGUETE = [
    Estrategia("recorrido", maximo_recorrido, tiempo="O(n)"),
    Estrategia("ordenando", maximo_ordenando, tiempo="O(n log n)", n_max=20),
]


def test_lote_reproducible_y_regenerable():
    a = list(generar_lote(lista_aleatoria, [3, 5], 4, semilla=11))
    b = list(generar_lote(lista_aleatoria, [3, 5], 4, semilla=11))
    assert a == b
    assert [n for _, n, _, _ in a] == [3] * 4 + [5] * 4
    assert [i for i, _, _, _ in a] == list(range(8))
    _, n, semilla, instancia = a[5]
    assert instancia_desde_semilla(lista_aleatoria, n, semilla) == instancia


def test_otra_semilla_otras_instancias():
    a = [inst for *_, inst in generar_lote(lista_aleatoria, [10], 3, semilla=1)]
    b = [inst for *_, inst in generar_lote(lista_aleatoria, [10], 3, semilla=2)]
    assert a != b


def test_medir_llamado():
    tiempo, resultado = medir_llamado(maximo_recorrido, [3, 9, 2], repeticiones=3)
    assert resultado == (9, 9)
    assert isinstance(tiempo, float) and tiempo >= 0


def test_medir_escribe_csv_y_metadatos(tmp_path):
    lote = generar_lote(lista_aleatoria, [5, 30], 10, semilla=3)
    estrategias = JUGUETE + [Estrategia("pendiente", sin_implementar)]
    avisos = []
    ruta = medir(estrategias, lote, tmp_path / "t" / "tiempos.csv", avisar=avisos.append)

    with ruta.open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    assert list(filas[0].keys()) == COLUMNAS
    # «recorrido» en las 20 instancias; «ordenando» solo en las 10 con n <= 20
    assert sum(f["estrategia"] == "recorrido" for f in filas) == 20
    assert sum(f["estrategia"] == "ordenando" for f in filas) == 10
    assert not any(f["estrategia"] == "pendiente" for f in filas)
    assert any("pendiente" in a for a in avisos)

    meta = json.loads(ruta.with_suffix(".json").read_text(encoding="utf-8"))
    assert meta["filas"] == 30
    assert "pendiente" in meta["omitidas"]
    assert meta["maquina"]["python"]


@pytest.fixture
def csv_juguete(tmp_path):
    lote = generar_lote(lista_aleatoria, [5, 15], 25, semilla=5)
    return medir(JUGUETE, lote, tmp_path / "tiempos.csv", avisar=lambda _: None)


def test_resumen(csv_juguete):
    filas = leer_tiempos(csv_juguete)
    tabla = resumen(filas)
    assert {(f["estrategia"], f["n"]) for f in tabla} == {
        ("recorrido", 5), ("recorrido", 15), ("ordenando", 5), ("ordenando", 15)}
    for f in tabla:
        assert f["cantidad"] == 25
        assert f["minimo_ms"] <= f["q1_ms"] <= f["mediana_ms"] <= f["q3_ms"] <= f["maximo_ms"]
        assert f["desviacion_ms"] >= 0


def test_resumen_con_valores_conocidos():
    filas = [{"estrategia": "a", "n": 1, "tiempo_ms": float(t)} for t in (1, 2, 3, 4, 10)]
    (f,) = resumen(filas)
    assert f["mediana_ms"] == 3
    assert f["minimo_ms"] == 1 and f["maximo_ms"] == 10
    assert f["media_ms"] == 4


def test_resumen_trae_las_medidas_de_dispersion():
    filas = [{"estrategia": "x", "n": 1, "tiempo_ms": float(t)} for t in (1, 2, 3, 4)]
    (f,) = resumen(filas)
    assert f["rango_ms"] == 3.0
    assert f["rango_intercuartil_ms"] == f["q3_ms"] - f["q1_ms"] == 2.5
    assert f["varianza_ms2"] == pytest.approx(5 / 3)
    assert f["coeficiente_variacion"] == pytest.approx((5 / 3) ** 0.5 / 2.5)


def test_discrepancias():
    filas = [
        {"instancia": "0", "estrategia": "a", "valor": "5"},
        {"instancia": "0", "estrategia": "b", "valor": "5"},
        {"instancia": "1", "estrategia": "a", "valor": "7"},
        {"instancia": "1", "estrategia": "b", "valor": "6"},
        {"instancia": "1", "estrategia": "voraz", "valor": "1"},
    ]
    assert discrepancias(filas, {"a", "b"}) == {"1": {"a": "7", "b": "6"}}


def test_graficas(csv_juguete, tmp_path):
    filas = leer_tiempos(csv_juguete)
    cajas = graficar_cajas(filas, tmp_path / "graficas")
    juntas = graficar_cajas_juntas(filas, tmp_path / "graficas", "juguete")
    medianas = graficar_medianas(filas, tmp_path / "graficas")
    assert sorted(p.name for p in cajas) == ["cajas_n15.png", "cajas_n5.png"]
    for ruta in cajas + [juntas, medianas]:
        assert ruta.stat().st_size > 1000


# --- El instrumento: las tres formas del Timer de la clase del 20-nov --------

def test_timer_tres_formas():
    Timer.timers.clear()
    t = Timer(logger=None)                       # 1. start / stop
    t.start()
    segundos = t.stop()
    assert segundos >= 0

    with Timer(name="ctx", logger=None):         # 2. context manager
        sum(range(1000))

    @Timer(name="deco", logger=None)              # 3. decorador
    def f():
        return sum(range(1000))
    f()
    f()
    assert set(Timer.timers) == {"ctx", "deco"}  # acumula la SUMA por nombre
    assert Timer.timers["deco"] > 0


def test_timer_decorador_falla_con_recursion():
    """Por esto el medidor usa start/stop: el backtracking es recursivo."""
    reloj = Timer(name="rec", logger=None)

    @reloj
    def cuenta(k):
        return 0 if k == 0 else cuenta(k - 1)

    with pytest.raises(TimerError):
        cuenta(3)


def test_diferencia_de():
    assert diferencia_de((1, 2, 3, 4), (0, 3)) == 0
    assert diferencia_de((3, 3, 2, 2, 2), (0, 2, 3)) == 2
    assert diferencia_de((1, 2), None) is None


def test_generador_con_maximo():
    rng = random.Random(0)
    grande = generador_con_maximo("2^n")(rng, 10)
    assert len(grande) == 10 and max(grande) <= 2 ** 10
    chico = generador_con_maximo("7")(rng, 50)
    assert max(chico) <= 7


def test_con_topes():
    topadas = con_topes(ESTRATEGIAS, {"fuerza bruta": 12})
    assert topadas[0].n_max == 12 and ESTRATEGIAS[0].n_max is None
    with pytest.raises(ValueError):
        con_topes(ESTRATEGIAS, {"no existe": 3})


# --- Estadística -----------------------------------------------------------

def test_wilcoxon_cuentas_a_mano():
    # Rangos 1..5; positivos los de 1, 3 y 4: W+ = 8; media 7.5; varianza 13.75.
    w, z, p = wilcoxon([1, -2, 3, 4, -5])
    assert w == 8
    assert math.isclose(z, 0.5 / math.sqrt(13.75))
    assert math.isclose(p, math.erfc(abs(z) / math.sqrt(2)))
    assert p > 0.8
    # Empates: |1|, |1| comparten el rango 1.5; W+ = 3 = la media, z = 0.
    w, z, _ = wilcoxon([1, 1, -2])
    assert w == 3 and z == 0
    # 30 diferencias positivas: W+ = 465, z = (465 - 232.5) / sqrt(2363.75).
    w, z, p = wilcoxon(list(range(1, 31)))
    assert w == 465 and math.isclose(z, 232.5 / math.sqrt(2363.75)) and p < 1e-5
    assert wilcoxon([0, 0]) == (0.0, 0.0, 1.0)


def test_prueba_de_signos_cuentas_a_mano():
    from proyecto.estadisticas import prueba_de_signos
    # 4 positivas y 1 negativa: P(X <= 1) = 6/32, dos colas = 12/32.
    assert math.isclose(prueba_de_signos([1, 2, 3, 4, -9]), 12 / 32)
    assert prueba_de_signos([5, -5]) == 1.0                    # 1 y 1: no dice nada
    assert prueba_de_signos([0, 0]) == 1.0
    assert prueba_de_signos([1] * 20) == 2 / 2 ** 20
    # Pierde muchas veces por poco y gana pocas por mucho: Wilcoxon no lo ve, signos sí.
    diferencias = [0.1] * 70 + [-10.0] * 30
    assert wilcoxon(diferencias)[2] > 0.05 and prueba_de_signos(diferencias) < 0.001


def test_significancia_y_aciertos():
    filas = []
    for i in range(40):
        filas.append({"instancia": str(i), "n": 4, "estrategia": "lenta",
                      "tiempo_ms": 10.0 + i, "valor": "True", "diferencia": "0"})
        filas.append({"instancia": str(i), "n": 4, "estrategia": "rapida",
                      "tiempo_ms": 1.0 + i / 100, "valor": "True", "diferencia": "0"})
        filas.append({"instancia": str(i), "n": 4, "estrategia": "voraz",
                      "tiempo_ms": 0.1, "valor": "True" if i % 4 else "False",
                      "diferencia": "0" if i % 4 else "2"})
    tabla = significancia(filas)
    (lr,) = [f for f in tabla if (f["a"], f["b"]) == ("lenta", "rapida")]
    assert lr["pares"] == 40 and lr["porcentaje_a_mas_lenta"] == 100 and lr["p"] < 1e-6
    (a,) = aciertos(filas, {"lenta", "rapida"}, "voraz")
    assert a["con_particion"] == 40 and a["la_encontro"] == 30
    assert a["porcentaje_aciertos"] == 75 and a["mediana_diferencia_al_fallar"] == 2


def test_formato_de_las_tablas():
    from proyecto.tablas import numero, valor_p
    assert numero(0.012345) == "0{,}0123"
    assert numero(12.345) == "12{,}3"
    assert numero(6.0) == "6"
    assert numero(0) == "0"
    assert valor_p(0.98) == "0{,}98"
    assert valor_p(1e-200) == r"$<10^{-16}$"
    assert valor_p(2.9e-58) == r"$<10^{-16}$"
    assert valor_p(3.2e-5) == r"$3{,}2\times10^{-5}$"
