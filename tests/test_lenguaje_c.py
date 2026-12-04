"""La versión en C responde lo mismo que Python y la comparación empareja bien."""

import random
import shutil
import sys

import pytest

from proyecto import lenguaje_c
from proyecto.estrategias import ESTRATEGIAS


@pytest.mark.skipif(sys.platform != "darwin" or shutil.which("cc") is None,
                    reason="c/partition.c usa el reloj de macOS y necesita cc")
def test_c_responde_lo_mismo_que_python(tmp_path):
    rng = random.Random(7)
    instancias = [(1,), (2, 2), (1, 2, 5), (1, 2, 3, 4), (3, 3, 2, 2, 2), (1, 1, 1)]
    instancias += [tuple(rng.randint(1, 30) for _ in range(rng.randint(2, 11))) for _ in range(60)]
    casos = [(e.nombre, a) for a in instancias for e in ESTRATEGIAS]
    resultados = lenguaje_c.ejecutar(lenguaje_c.compilar(tmp_path), casos)
    por_nombre = {e.nombre: e.resolver for e in ESTRATEGIAS}
    for (nombre, a), (tiempo, valor, repeticiones) in zip(casos, resultados):
        assert valor == por_nombre[nombre](a)[0], (nombre, a)
        assert tiempo > 0 and repeticiones >= 1


def test_comparar_empareja_por_instancia():
    def fila(i, t):
        return {"instancia": i, "estrategia": "Karmarkar-Karp", "n": 6, "tiempo_ms": t}
    python = [fila("0", 10.0), fila("1", 30.0)]
    en_c = [fila("1", 1.0), fila("0", 2.0)]
    (f,) = lenguaje_c.comparar(python, en_c)
    assert f["mediana_razon"] == 17.5
    assert f["mediana_python_ms"] == 20.0 and f["mediana_c_ms"] == 1.5
