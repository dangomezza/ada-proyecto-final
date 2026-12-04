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


# --- El orden de medición (aleatorio con semilla_orden) ----------------------

def minimo_recorrido(lista):
    return min(lista), None


TRES = JUGUETE + [Estrategia("mínimo", minimo_recorrido, tiempo="O(n)")]


def _medir_en_orden(tmp_path, nombre, semilla_orden):
    """Mide un lote de juguete y retorna (filas del CSV, metadatos)."""
    lote = generar_lote(lista_aleatoria, [5, 15, 30], 12, semilla=8)
    ruta = medir(TRES, lote, tmp_path / nombre / "tiempos.csv", avisar=lambda _: None,
                 semilla_orden=semilla_orden)
    with ruta.open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    return filas, json.loads(ruta.with_suffix(".json").read_text(encoding="utf-8"))


def _secuencia(filas):
    """(instancia, estrategia) en el orden en que se midieron."""
    return [(f["instancia"], f["estrategia"]) for f in sorted(filas, key=lambda f: int(f["orden"]))]


def test_orden_con_la_misma_semilla_es_el_mismo(tmp_path):
    a, _ = _medir_en_orden(tmp_path, "a", 41)
    b, _ = _medir_en_orden(tmp_path, "b", 41)
    c, _ = _medir_en_orden(tmp_path, "c", 42)
    assert _secuencia(a) == _secuencia(b)
    assert _secuencia(a) != _secuencia(c)


def test_orden_aleatorio_intercala_tamanos_y_estrategias(tmp_path):
    filas, _ = _medir_en_orden(tmp_path, "t", 41)
    secuencia = sorted(filas, key=lambda f: int(f["orden"]))
    tamanos = [int(f["n"]) for f in secuencia]
    assert tamanos != sorted(tamanos)
    # no se mide un tamaño entero antes de pasar al siguiente
    primeras = [int(f["n"]) for f in secuencia[:len(secuencia) // 3]]
    assert len(set(primeras)) > 1
    # no todas las instancias empiezan por la misma estrategia
    por_instancia = {}
    for f in secuencia:
        por_instancia.setdefault(f["instancia"], f["estrategia"])
    assert len(set(por_instancia.values())) > 1


def test_orden_aleatorio_conserva_el_emparejamiento(tmp_path):
    filas, meta = _medir_en_orden(tmp_path, "t", 41)
    ordenes = sorted(int(f["orden"]) for f in filas)
    assert ordenes == list(range(len(filas)))            # 0, 1, 2…, sin huecos ni repetidos
    posiciones = {}
    for f in filas:
        posiciones.setdefault(f["instancia"], []).append(int(f["orden"]))
    for instancia, lista in posiciones.items():
        lista.sort()
        assert lista == list(range(lista[0], lista[0] + len(lista))), instancia
        # todas sus estrategias: las tres con n <= 20, dos con n = 30 («ordenando» tiene tope 20)
        n = int(next(f["n"] for f in filas if f["instancia"] == instancia))
        assert len(lista) == (3 if n <= 20 else 2)
    assert meta["filas"] == len(filas) == 12 * 3 * 2 + 12 * 2


def test_orden_aleatorio_deja_el_csv_en_el_orden_del_lote(tmp_path):
    """Los consumidores del CSV ven las filas como siempre: lote y registro."""
    barajado, _ = _medir_en_orden(tmp_path, "a", 41)
    fijo, _ = _medir_en_orden(tmp_path, "b", None)
    clave = [(f["instancia"], f["n"], f["semilla"], f["estrategia"], f["valor"]) for f in barajado]
    assert clave == [(f["instancia"], f["n"], f["semilla"], f["estrategia"], f["valor"])
                     for f in fijo]


def test_sin_semilla_de_orden_se_mide_como_antes(tmp_path):
    filas, meta = _medir_en_orden(tmp_path, "t", None)
    assert [int(f["orden"]) for f in filas] == list(range(len(filas)))
    assert [int(f["instancia"]) for f in filas] == sorted(int(f["instancia"]) for f in filas)
    registro = [e.nombre for e in TRES]
    for instancia in {f["instancia"] for f in filas}:
        suyas = [f["estrategia"] for f in filas if f["instancia"] == instancia]
        assert suyas == [e for e in registro if e in suyas]
    assert meta["orden"]["aleatorio"] is False
    assert meta["orden"]["semilla"] is None


def test_metadatos_registran_la_semilla_de_orden(tmp_path):
    _, meta = _medir_en_orden(tmp_path, "t", 41)
    assert meta["orden"]["aleatorio"] is True
    assert meta["orden"]["semilla"] == 41
    assert "barajadas" in meta["orden"]["como"]


def test_avisos_de_progreso_por_porcentaje(tmp_path):
    avisos = []
    lote = generar_lote(lista_aleatoria, [5, 15], 10, semilla=8)
    medir(JUGUETE, lote, tmp_path / "tiempos.csv", avisar=avisos.append, semilla_orden=3)
    porcentajes = [a for a in avisos if " % (" in a]
    assert len(porcentajes) == 10
    assert porcentajes[-1].endswith("100 % (20 de 20 instancias)")
    assert not any("n = " in a for a in avisos)


def test_experimento_fija_una_semilla_de_orden_por_familia():
    from proyecto.experimento import FAMILIAS
    semillas = [f["semilla_orden"] for f in FAMILIAS.values()]
    assert all(isinstance(s, int) for s in semillas)
    assert len(set(semillas)) == len(semillas)
    assert not set(semillas) & {f["semilla"] for f in FAMILIAS.values()}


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
