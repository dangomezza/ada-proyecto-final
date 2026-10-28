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

from proyecto.estadisticas import discrepancias, leer_tiempos, resumen
from proyecto.estrategias import Estrategia
from proyecto.graficas import graficar_cajas, graficar_medianas
from proyecto.instancias import generar_lote, instancia_desde_semilla
from proyecto.medir import COLUMNAS, medir, medir_llamado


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
    assert isinstance(tiempo, int) and tiempo >= 0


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
    filas = [{"estrategia": "a", "n": 1, "tiempo_ns": t * 1_000_000} for t in (1, 2, 3, 4, 10)]
    (f,) = resumen(filas)
    assert f["mediana_ms"] == 3
    assert f["minimo_ms"] == 1 and f["maximo_ms"] == 10
    assert f["media_ms"] == 4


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
    medianas = graficar_medianas(filas, tmp_path / "graficas")
    assert sorted(p.name for p in cajas) == ["cajas_n15.png", "cajas_n5.png"]
    for ruta in cajas + [medianas]:
        assert ruta.stat().st_size > 1000
