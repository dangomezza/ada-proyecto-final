"""
Pruebas de proyecto.escenarios: que empareje cada medición con su pareja oficial
aunque las filas vengan en otro orden, que se niegue a comparar si no son las
mismas instancias o las mismas respuestas, que el cociente sea el que se
calcula a mano y que la línea de comandos funcione con y sin escenarios.

Usan CSV de juguete escritos en tmp_path, con la forma de los de medir.py.
"""

import csv
import json
import math
import random
import statistics

import pytest

from proyecto import escenarios
from proyecto.estadisticas import leer_tiempos
from proyecto.medir import COLUMNAS


def fila(instancia, n, semilla, estrategia, tiempo, valor="True", diferencia="0"):
    return {"instancia": instancia, "n": n, "semilla": semilla, "estrategia": estrategia,
            "tiempo_ms": tiempo, "valor": valor, "diferencia": diferencia, "orden": 0}


def escribir(ruta, filas, maquina=None):
    """Un tiempos.csv (y, si se da la máquina, su tiempos.json) como los de medir.py."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)
    if maquina is not None:
        ruta.with_suffix(".json").write_text(json.dumps({
            "inicio": "2026-12-04T10:00:00", "fin": "2026-12-04T10:03:30", "maquina": maquina,
        }), encoding="utf-8")
    return leer_tiempos(ruta)


# Cuatro instancias de n = 5 con dos estrategias. En el escenario, backtracking
# tarda 2, 1, 4 y 0,5 veces lo oficial; Karmarkar-Karp, siempre el triple.
OFICIAL = [fila(i, 5, 100 + i, e, t)
           for i, (t_bt, t_kk) in enumerate([(1.0, 0.1), (2.0, 0.2), (1.0, 0.1), (4.0, 0.4)])
           for e, t in (("backtracking", t_bt), ("Karmarkar-Karp", t_kk))]
FACTOR_BT = [2.0, 1.0, 4.0, 0.5]


def escenario_de(oficial):
    nuevas = []
    for f in oficial:
        g = dict(f)
        factor = FACTOR_BT[f["instancia"]] if f["estrategia"] == "backtracking" else 3.0
        g["tiempo_ms"] = f["tiempo_ms"] * factor
        nuevas.append(g)
    return nuevas


@pytest.fixture
def datos(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    desordenadas = escenario_de(OFICIAL)
    random.Random(3).shuffle(desordenadas)
    escenario = escribir(tmp_path / "escenario.csv", desordenadas)
    return oficial, escenario


def test_empareja_aunque_las_filas_vengan_desordenadas(datos):
    oficial, escenario = datos
    pares = escenarios.emparejar(oficial, escenario)
    assert len(pares) == len(OFICIAL)
    for (n, estrategia, t_oficial, t_escenario), f in zip(pares, OFICIAL):
        assert (n, estrategia, t_oficial) == (5, f["estrategia"], f["tiempo_ms"])
        factor = FACTOR_BT[f["instancia"]] if estrategia == "backtracking" else 3.0
        assert t_escenario == pytest.approx(t_oficial * factor)


def test_cociente_calculado_a_mano(datos):
    filas = escenarios.comparar(escenarios.emparejar(*datos), "prueba", "facil")
    assert [f["estrategia"] for f in filas] == ["backtracking", "Karmarkar-Karp"]
    bt, kk = filas
    # Cocientes de backtracking: 2, 1, 4, 0,5 -> ordenados 0,5 1 2 4 -> mediana 1,5.
    assert bt["mediana_cociente"] == pytest.approx(1.5)
    q1, _, q3 = statistics.quantiles([0.5, 1, 2, 4], n=4)
    assert (bt["q1_cociente"], bt["q3_cociente"]) == pytest.approx((q1, q3))
    assert bt["porcentaje_mas_lenta"] == pytest.approx(50.0)    # 2 de 4 (la de factor 1 empata)
    assert bt["mediana_oficial_ms"] == pytest.approx(1.5)       # 1, 1, 2, 4
    assert bt["mediana_escenario_ms"] == pytest.approx(2.0)     # 2, 2, 4, 2
    assert bt["cv_escenario"] == pytest.approx(statistics.stdev([2, 2, 4, 2]) / 2.5)
    assert kk["mediana_cociente"] == pytest.approx(3.0)
    assert kk["porcentaje_mas_lenta"] == 100.0
    # Multiplicar todo por 3 no cambia la dispersión relativa.
    assert kk["cv_escenario"] == pytest.approx(kk["cv_oficial"])
    assert kk["p_signos"] == pytest.approx(2 / 2 ** 4)          # 4 de 4 más lentas
    assert (bt["escenario"], bt["familia"], bt["pares"]) == ("prueba", "facil", 4)
    assert bt["diferencia_relativa"] == pytest.approx(2.0 / 1.5 - 1)  # medianas 2 y 1,5
    assert kk["diferencia_relativa"] == pytest.approx(2.0)
    # Con 4 datos no hay intervalo del 95 % (el más ancho cubre 1 - 2/16 = 87,5 %):
    # se devuelven el mínimo y el máximo.
    assert (bt["ic_bajo_cociente"], bt["ic_alto_cociente"]) == pytest.approx((0.5, 4.0))


def test_intervalo_de_la_mediana_como_en_las_tablas():
    # Con 10 datos el intervalo del 95 % es [x(2), x(9)] (cobertura 97,9 %); con 1000,
    # [x(469), x(532)]. El orden de llegada no importa.
    assert escenarios.intervalo_mediana(list(range(10, 0, -1))) == (2, 9)
    assert escenarios.intervalo_mediana(list(range(1, 1001))) == (469, 532)
    # Con 6 datos ya se puede: P(B ≤ 0) = 1/64 ≤ 0,025, y queda [x(1), x(6)].
    assert escenarios.intervalo_mediana([3, 1, 2, 6, 5, 4]) == (1, 6)
    assert escenarios.intervalo_mediana([7.0]) == (7.0, 7.0)
    with pytest.raises(ValueError):
        escenarios.intervalo_mediana([])


def test_intervalo_cubre_la_mediana_al_menos_el_95_por_ciento():
    # Datos de una exponencial (asimétrica, mediana ln 2): de 2000 muestras de 50,
    # el intervalo debe contener la mediana verdadera en el 95 % o más.
    azar = random.Random(7)
    mediana = math.log(2)
    aciertos = 0
    for _ in range(2000):
        bajo, alto = escenarios.intervalo_mediana([azar.expovariate(1) for _ in range(50)])
        aciertos += bajo <= mediana <= alto
    assert aciertos / 2000 >= 0.95


def test_error_si_cambia_una_respuesta(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    nuevas = escenario_de(OFICIAL)
    nuevas[3] = dict(nuevas[3], valor="False", diferencia="2")
    escenario = escribir(tmp_path / "escenario.csv", nuevas)
    with pytest.raises(ValueError, match="1 respuesta distinta.*instancia 1, Karmarkar-Karp"):
        escenarios.emparejar(oficial, escenario)


def test_error_si_cambia_solo_la_diferencia(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    nuevas = escenario_de(OFICIAL)
    nuevas[0] = dict(nuevas[0], diferencia="4")
    with pytest.raises(ValueError, match="1 respuesta distinta"):
        escenarios.emparejar(oficial, escribir(tmp_path / "escenario.csv", nuevas))


def test_error_si_cambia_la_semilla(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    nuevas = [dict(f, semilla=999) if f["instancia"] == 2 else f for f in escenario_de(OFICIAL)]
    escenario = escribir(tmp_path / "escenario.csv", nuevas)
    with pytest.raises(ValueError, match="1 instancia tiene otra semilla.*999"):
        escenarios.emparejar(oficial, escenario)


def test_error_si_falta_una_medicion(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    escenario = escribir(tmp_path / "escenario.csv", escenario_de(OFICIAL)[:-1])
    with pytest.raises(ValueError, match="le faltan 1 medición.*instancia 3, Karmarkar-Karp"):
        escenarios.emparejar(oficial, escenario)


def test_error_si_una_medicion_esta_repetida(tmp_path):
    oficial = escribir(tmp_path / "oficial.csv", OFICIAL)
    nuevas = escenario_de(OFICIAL)
    escenario = escribir(tmp_path / "escenario.csv", nuevas + nuevas[:1])
    with pytest.raises(ValueError, match="dos filas de «backtracking»"):
        escenarios.emparejar(oficial, escenario)


def test_descubrir_solo_carpetas_con_tiempos(tmp_path):
    escribir(tmp_path / "con-carga" / "facil" / "tiempos.csv", OFICIAL)
    escribir(tmp_path / "colab" / "dificil" / "tiempos.csv", OFICIAL)
    (tmp_path / "graficas").mkdir()
    (tmp_path / "vacio" / "facil").mkdir(parents=True)
    (tmp_path / "comparacion.csv").write_text("")
    assert escenarios.descubrir(tmp_path) == ["colab", "con-carga"]
    assert escenarios.descubrir(tmp_path / "no-existe") == []


def test_cli_sin_escenarios(tmp_path, capsys):
    carpeta = tmp_path / "escenarios"
    assert escenarios.main(["--carpeta", str(carpeta), "--oficial", str(tmp_path)]) == 0
    assert "No hay escenarios" in capsys.readouterr().out
    assert not carpeta.exists()


def test_cli_de_punta_a_punta(tmp_path, capsys):
    maquina = {"plataforma": "macOS-27.2-arm64", "procesador": "Apple M5", "nucleos": 10,
               "memoria_gb": 16.0, "python": "3.14.4"}
    oficial = tmp_path / "resultados"
    carpeta = oficial / "escenarios"
    escribir(oficial / "facil" / "tiempos.csv", OFICIAL, maquina)
    escribir(carpeta / "colab" / "facil" / "tiempos.csv", escenario_de(OFICIAL),
             dict(maquina, plataforma="Linux-6.1-x86_64", procesador="Intel(R) Xeon(R) CPU @ 2.20GHz",
                  nucleos=2, memoria_gb=12.7, python="3.12.12"))
    assert escenarios.main(["--carpeta", str(carpeta), "--oficial", str(oficial)]) == 0
    capsys.readouterr()

    with (carpeta / "comparacion.csv").open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    assert list(filas[0]) == escenarios.COLUMNAS
    assert [(f["escenario"], f["familia"], f["estrategia"]) for f in filas] == [
        ("colab", "facil", "backtracking"), ("colab", "facil", "Karmarkar-Karp")]
    assert float(filas[0]["mediana_cociente"]) == pytest.approx(1.5)

    tabla = (carpeta / "tabla_escenarios.tex").read_text(encoding="utf-8")
    assert r"\multicolumn{4}{c}{colab}" in tabla and "familia fácil" in tabla
    assert "5 &  &  & 1{,}50 & 3" in tabla           # FB y PD no corrieron
    maquinas = (carpeta / "tabla_maquinas.tex").read_text(encoding="utf-8")
    assert "del informe & macOS & Apple M5 & 10" in maquinas
    assert "colab & Linux & Intel Xeon @ 2.20GHz & 2 & 12{,}7 & 3.12.12" in maquinas
    assert "3{,}5 min" in maquinas
    assert (carpeta / "graficas" / "escenarios.pdf").stat().st_size > 0
    assert (carpeta / "graficas" / "escenarios.png").stat().st_size > 0


def test_cli_avisa_si_no_son_las_mismas_instancias(tmp_path):
    oficial = tmp_path / "resultados"
    escribir(oficial / "facil" / "tiempos.csv", OFICIAL)
    escribir(oficial / "escenarios" / "malo" / "facil" / "tiempos.csv",
             [dict(f, semilla=1) for f in escenario_de(OFICIAL)])
    with pytest.raises(SystemExit, match="escenario «malo», familia «facil»"):
        escenarios.main(["--carpeta", str(oficial / "escenarios"), "--oficial", str(oficial)])


def test_cli_repeticiones(tmp_path, capsys):
    maquina = {"plataforma": "macOS-27.2-arm64", "procesador": "Apple M5", "nucleos": 10,
               "memoria_gb": 16.0, "python": "3.14.4"}
    oficial = tmp_path / "resultados"
    escribir(oficial / "facil" / "tiempos.csv", OFICIAL, maquina)
    carpeta = oficial / "repeticiones"
    assert escenarios.main(["--repeticiones", "--carpeta", str(carpeta),
                            "--oficial", str(oficial)]) == 0
    assert "No hay repeticiones" in capsys.readouterr().out

    escribir(carpeta / "segunda" / "facil" / "tiempos.csv", escenario_de(OFICIAL), maquina)
    assert escenarios.main(["--repeticiones", "--carpeta", str(carpeta),
                            "--oficial", str(oficial)]) == 0
    capsys.readouterr()
    maquinas = (carpeta / "tabla_maquinas.tex").read_text(encoding="utf-8")
    assert "primera & macOS" in maquinas and "segunda & macOS" in maquinas
    intervalos = (carpeta / "tabla_intervalos_segunda.tex").read_text(encoding="utf-8")
    assert "5 &  &  & 1{,}500 [0{,}5000; 4] & 3{,}000 [3{,}000; 3{,}000]" in intervalos
    assert not (oficial / "escenarios").exists()       # la de escenarios no se toca


def test_duracion_legible():
    assert escenarios.duracion(69) == "69 s"
    assert escenarios.duracion(210) == "3{,}5 min"
