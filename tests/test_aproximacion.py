"""
Pruebas del error relativo de la aproximada y del oráculo exacto
(proyecto/aproximacion.py). No miden tiempos.
"""

import csv
import itertools
import json
import random

import pytest

from proyecto import aproximacion
from proyecto.aproximacion import diferencia_optima, error_relativo
from proyecto.estrategias import ESTRATEGIAS
from proyecto.instancias import instancia_desde_semilla
from proyecto.medir import diferencia_de, generador_con_maximo


def por_fuerza_bruta(instancia):
    """La menor |S1 - S2| probando los 2^n repartos: el oráculo del oráculo."""
    total = sum(instancia)
    return min(abs(total - 2 * sum(lado)) for k in range(len(instancia) + 1)
               for lado in itertools.combinations(instancia, k))


def casos_pequenos():
    rng = random.Random(20261204)
    casos = [(), (7,), (0,), (5, 5), (3, 3, 3), (4,) * 7, (1, 1), (2, 3), (1, 2, 5),
             (8, 7, 6, 5, 4), (10, 1, 1, 1), (1,) * 9, (100, 1, 2, 3)]
    for _ in range(600):
        n = rng.randint(0, 12)
        maximo = rng.choice([1, 3, 10, 50, 2 ** n + 1, 10 ** 6])
        casos.append(tuple(rng.randint(1, maximo) for _ in range(n)))
    return casos


@pytest.mark.parametrize("metodo", [None, "mitades", "bits"])
def test_oraculo_igual_que_fuerza_bruta(metodo):
    for instancia in casos_pequenos():
        assert diferencia_optima(instancia, metodo) == por_fuerza_bruta(instancia), instancia


def test_oraculo_casos_borde():
    assert diferencia_optima(()) == 0
    assert diferencia_optima((9,)) == 9
    assert diferencia_optima((6,) * 10) == 0
    assert diferencia_optima((6,) * 11) == 6
    assert diferencia_optima((8, 7, 6, 5, 4)) == 0      # {8, 7} y {6, 5, 4}


def test_los_dos_metodos_coinciden_en_instancias_medianas():
    rng = random.Random(3)
    for n in (16, 20, 24):
        for _ in range(5):
            instancia = tuple(rng.randint(1, 5000) for _ in range(n))
            assert diferencia_optima(instancia, "mitades") == diferencia_optima(instancia, "bits")


def test_oraculo_rechaza_lo_que_no_cabe():
    with pytest.raises(ValueError):
        diferencia_optima((-1, 2))
    with pytest.raises(ValueError):
        diferencia_optima(tuple(2 ** 40 + i for i in range(aproximacion.N_MAX_MITADES + 1)))
    with pytest.raises(ValueError):
        diferencia_optima((1, 2), metodo="otro")


def test_error_relativo_a_mano():
    # {8, 7, 6, 5, 4}: S = 30. El método de diferencias deja 2 (lados 16 y 14);
    # el óptimo es 0 (15 y 15). Lado mayor: 16 frente a 15, error 1/15 = 2/30.
    assert error_relativo(30, 2, 0) == pytest.approx(2 / 30)
    assert error_relativo(30, 0, 0) == 0
    assert error_relativo(31, 3, 1) == pytest.approx((17 - 16) / 16)
    assert error_relativo(0, 0, 0) == 0
    with pytest.raises(ValueError):
        error_relativo(30, 0, 2)


def test_las_aproximadas_nunca_superan_al_oraculo():
    aproximadas = [e for e in ESTRATEGIAS if not e.exacta]
    rng = random.Random(11)
    for _ in range(200):
        instancia = tuple(rng.randint(1, 2 ** 12) for _ in range(rng.randint(1, 12)))
        optima = diferencia_optima(instancia)
        for e in aproximadas:
            d = diferencia_de(instancia, e.resolver(instancia)[1])
            assert d >= optima and error_relativo(sum(instancia), d, optima) >= 0


# ----------------------------------------------------------- la tubería entera

EXACTAS = ["exacta A", "exacta B"]
APROX = "aprox de juguete"


def escribir_familia(carpeta, desacuerdo=None):
    """
    Un tiempos.csv y su tiempos.json de juguete, con semillas enteras.

    Las exactas responden lo correcto (desde la fuerza bruta) salvo en la
    instancia `desacuerdo`, donde «exacta B» dice lo contrario. La aproximada
    pone el primer número en un lado y el resto en el otro. La columna extra
    «orden» y las filas desordenadas prueban que no se depende de su posición.
    """
    generador = generador_con_maximo("50")
    filas = []
    ident = 0
    for n in (4, 6):
        for k in range(6):
            semilla = 1000 * n + k
            instancia = instancia_desde_semilla(generador, n, semilla)
            hay = por_fuerza_bruta(instancia) == 0
            medidas = EXACTAS if n == 4 else EXACTAS[:1]
            for orden, e in enumerate(medidas):
                valor = hay if not (ident == desacuerdo and e == "exacta B") else not hay
                filas.append({"orden": orden, "instancia": ident, "n": n, "semilla": semilla,
                              "estrategia": e, "tiempo_ms": 0.1, "valor": valor,
                              "diferencia": 0 if valor else ""})
            filas.append({"orden": len(medidas), "instancia": ident, "n": n, "semilla": semilla,
                          "estrategia": APROX, "tiempo_ms": 0.01, "valor": False,
                          "diferencia": diferencia_de(instancia, (0,))})
            ident += 1
    random.Random(5).shuffle(filas)
    columnas = ["orden", "estrategia", "instancia", "n", "semilla", "tiempo_ms", "valor",
                "diferencia"]
    with (carpeta / "tiempos.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)
    metadatos = {"parametros": {"maximo": "50"},
                 "estrategias": [{"nombre": e, "exacta": True} for e in EXACTAS]
                 + [{"nombre": APROX, "exacta": False}]}
    (carpeta / "tiempos.json").write_text(json.dumps(metadatos), encoding="utf-8")


def leer(ruta):
    with ruta.open(newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def test_tuberia_sobre_un_csv_de_juguete(tmp_path):
    escribir_familia(tmp_path)
    mensajes = []
    assert aproximacion.analizar(tmp_path, avisar=mensajes.append) == []

    errores = leer(tmp_path / "error_relativo.csv")
    assert len(errores) == 12 and {f["estrategia"] for f in errores} == {APROX}
    generador = generador_con_maximo("50")
    for f in errores:
        instancia = instancia_desde_semilla(generador, int(f["n"]), int(f["semilla"]))
        assert int(f["S"]) == sum(instancia)
        assert int(f["d_opt"]) == por_fuerza_bruta(instancia)
        assert int(f["d_aprox"]) == abs(sum(instancia) - 2 * instancia[0])
        esperado = (int(f["d_aprox"]) - int(f["d_opt"])) / (int(f["S"]) + int(f["d_opt"]))
        assert float(f["error_relativo"]) == pytest.approx(esperado)

    resumen = leer(tmp_path / "error_relativo_resumen.csv")
    assert [int(f["n"]) for f in resumen] == [4, 6]
    for f in resumen:
        propios = sorted(float(e["error_relativo"]) for e in errores if e["n"] == f["n"])
        assert float(f["minimo"]) == propios[0] and float(f["maximo"]) == propios[-1]
        assert float(f["minimo"]) <= float(f["q1"]) <= float(f["mediana"]) <= float(f["q3"])
        assert int(f["optimas"]) == sum(e == 0 for e in propios)

    corroboracion = {int(f["n"]): f for f in leer(tmp_path / "corroboracion.csv")}
    assert corroboracion[4]["con_2_exactas"] == "6" and corroboracion[6]["con_1_exactas"] == "6"
    assert all(f["desacuerdos"] == "0" and f["coinciden"] == "6" for f in corroboracion.values())

    assert (tmp_path / "tabla_error_relativo.tex").read_text(encoding="utf-8").count(r"\\") >= 4
    assert (tmp_path / "graficas" / "error_relativo.pdf").stat().st_size > 0
    assert any("coinciden con el oráculo" in m for m in mensajes)


def test_corroboracion_detecta_un_desacuerdo_plantado(tmp_path):
    escribir_familia(tmp_path, desacuerdo=2)
    mensajes = []
    desacuerdos = aproximacion.analizar(tmp_path, avisar=mensajes.append)
    assert [(d["instancia"], d["estrategia"]) for d in desacuerdos] == [("2", "exacta B")]
    fila = {int(f["n"]): f for f in leer(tmp_path / "corroboracion.csv")}[4]
    assert fila["desacuerdos"] == "1" and fila["coinciden"] == "5"
    assert any(m.startswith("AVISO") and "instancia 2" in m for m in mensajes)


def test_semilla_como_texto_se_detecta(tmp_path):
    """Si la instancia regenerada no es la medida, la paridad o el rango lo delatan."""
    escribir_familia(tmp_path)
    filas, maximo, exactas = aproximacion.leer_carpeta(tmp_path)
    assert all(isinstance(f["semilla"], int) for f in filas)
    for f in filas:
        if f["estrategia"] == APROX:
            f["diferencia"] = str(10 ** 6 + 1)     # imposible con números hasta 50
    with pytest.raises(ValueError, match="no es la que se midió"):
        aproximacion.errores(filas, exactas, aproximacion.optimos(filas, maximo))
