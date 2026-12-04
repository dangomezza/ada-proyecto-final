"""
Pruebas de las estrategias, con la estructura del notebook de la subasta:

1. Pruebas diseñadas: casos escogidos a mano (bordes, trampas, los ejemplos de
   Aponte), corridos con TODAS las estrategias gracias a parametrize.
2. Verificación cruzada: todas las exactas dan la misma respuesta en casos
   medianos.
3. Pruebas aleatorias: cientos de instancias pequeñas al azar; la fuerza bruta
   da la referencia y cada estrategia se compara contra ella.

Si una estrategia lanzara NotImplementedError (una nueva a medio hacer), se
salta (skip) en vez de fallar. Las pruebas no demuestran que una implementación sea correcta, pero
bajan mucho la probabilidad de que tenga errores.
"""

import random
from functools import partial

import pytest

from proyecto import problema
from proyecto.estrategias import ESTRATEGIAS
from proyecto.instancias import generar_lote

# Casos diseñados: (nombre, instancia, respuesta correcta).
CASOS_PRUEBA = [
    # Los dos ejemplos del enunciado de Aponte (correo del 15-nov).
    ("aponte-1-2-3-4", (1, 2, 3, 4), True),     # {1,4} y {2,3}
    ("aponte-1-2-5", (1, 2, 5), False),         # el 5 solo ya pasa de 4
    # Bordes de tamaño.
    ("vacia", (), True),                        # dos lados vacíos, suman 0
    ("un-numero", (7,), False),
    ("dos-iguales", (5, 5), True),
    ("dos-distintos", (2, 4), False),
    # Suma total impar: la respuesta es no sin mirar nada más.
    ("suma-impar", (1, 2, 4), False),
    ("suma-impar-larga", (3, 1, 4, 1, 5, 9, 2, 6), False),
    # Suma par pero sin partición: aquí sí hay que buscar.
    ("par-todos-pares-mitad-impar", (2, 2, 2), False),   # mitad 3, todo es par
    ("par-sin-forma", (1, 1, 4), False),                 # mitad 3: 1+1 no llega, 4 se pasa
    ("uno-mayor-que-la-mitad", (1, 2, 10, 1), False),    # mitad 7, el 10 no cabe
    ("par-dos-2-y-un-6", (2, 2, 6), False),              # Aponte 25-nov: mitad 5, nadie llega
    # Trampa de interpretación (Aponte, 25-nov): quien busque «dos subconjuntos
    # disjuntos de igual suma» sin usar todos responde sí con {1} y {1}.
    ("no-usar-todos", (1, 1, 5), False),
    # Repetidos (es un multiconjunto).
    ("repetidos-cuatro-3", (3, 3, 3, 3), True),
    ("repetidos-seis-1", (1, 1, 1, 1, 1, 1), True),
    ("repetidos-tres-1", (1, 1, 1), False),
    # Uno solo contra todos los demás.
    ("uno-contra-todos", (1, 1, 1, 3), True),
    ("grande-al-principio", (6, 1, 2, 3), True),
    # Trampa para Karmarkar-Karp: 3-3 deja 0, 2-2 deja 0, y el último 2 queda
    # solo, así que arma 3+2+2 contra 3+2 y dice no; la respuesta es sí
    # (3+3 contra 2+2+2).
    ("trampa-kk", (3, 3, 2, 2, 2), True),
]

# Casos medianos para la verificación cruzada: (instancia, respuesta correcta).
CASOS_CRUZADOS = [
    (tuple(range(1, 17)), True),          # 1..16 suma 136: p. ej. 1+16, 2+15… a cada lado
    ((200,) + tuple(range(1, 16)), False),  # mitad 160: el 200 no cabe y el resto suma 120
]

# Pruebas aleatorias: tamaños pequeños, para que la fuerza bruta termine
# rápido, y números chicos, para que salgan tanto síes como noes.
LOTES_ALEATORIOS = {
    "suma-libre": dict(generador=partial(problema.generar_instancia, maximo=10, suma_par=False),
                       tamanos=list(range(0, 11)), por_tamano=30, semilla=2026),
    "suma-par": dict(generador=partial(problema.generar_instancia, maximo=30, suma_par=True),
                     tamanos=list(range(0, 13)), por_tamano=30, semilla=1125),
}


def resolver_o_saltar(estrategia, instancia):
    """Corre la estrategia; si aún no está implementada, salta la prueba."""
    try:
        return estrategia.resolver(instancia)
    except NotImplementedError as error:
        pytest.skip(str(error))


@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("instancia, esperado",
                         [pytest.param(i, e, id=nombre) for nombre, i, e in CASOS_PRUEBA])
def test_casos_disenados(estrategia, instancia, esperado):
    """Cada caso diseñado con cada estrategia."""
    resultado = resolver_o_saltar(estrategia, instancia)
    problema.verificar(instancia, resultado, esperado if estrategia.exacta else None)


@pytest.mark.parametrize("estrategia", [e for e in ESTRATEGIAS if e.exacta],
                         ids=lambda e: e.nombre)
@pytest.mark.parametrize("instancia, esperado", CASOS_CRUZADOS, ids=["cruzado-si", "cruzado-no"])
def test_verificacion_cruzada(estrategia, instancia, esperado):
    """Todas las estrategias exactas dan la respuesta correcta en casos medianos."""
    resultado = resolver_o_saltar(estrategia, instancia)
    problema.verificar(instancia, resultado, esperado)


@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("lote", LOTES_ALEATORIOS.values(), ids=LOTES_ALEATORIOS.keys())
def test_instancias_aleatorias(estrategia, lote):
    """Cada estrategia contra la fuerza bruta, en cientos de instancias al azar."""
    referencia = ESTRATEGIAS[0]
    instancias = list(generar_lote(**lote))
    respuestas = set()
    for _, n, semilla, instancia in instancias:
        esperado, _ = referencia.resolver(instancia)
        respuestas.add(esperado)
        resultado = resolver_o_saltar(estrategia, instancia)
        try:
            problema.verificar(instancia, resultado, esperado if estrategia.exacta else None)
        except AssertionError as error:
            raise AssertionError(
                f"«{estrategia.nombre}» falla con {instancia} (n={n}, semilla={semilla}): {error}"
            ) from error
    # Si el lote solo trajera noes, una estrategia que siempre dice no pasaría.
    assert respuestas == {True, False}, "el lote no tiene síes y noes a la vez"


def test_registro():
    """Nombres distintos (los usan el CSV y las gráficas) y la fuerza bruta de primera."""
    nombres = [e.nombre for e in ESTRATEGIAS]
    assert len(nombres) == len(set(nombres))
    assert ESTRATEGIAS[0].nombre == "fuerza bruta" and ESTRATEGIAS[0].exacta


def test_semilla_reproducible():
    """La misma semilla genera exactamente las mismas instancias."""
    a = list(generar_lote(problema.generar_instancia, [3, 8], 5, 7))
    b = list(generar_lote(problema.generar_instancia, [3, 8], 5, 7))
    assert a == b
    assert all(problema.tamano(inst) == n for _, n, _, inst in a)
    random.seed(0)  # el módulo random global no debe influir
    c = list(generar_lote(problema.generar_instancia, [3, 8], 5, 7))
    assert a == c


# ---------------------------------------------------------------------------
# Pruebas propias de cada estrategia
# ---------------------------------------------------------------------------

def _estrategia(nombre):
    return next(e for e in ESTRATEGIAS if e.nombre == nombre)


KK = "Karmarkar-Karp"


def test_kk_se_equivoca_en_la_trampa():
    """Es una aproximación: en (3, 3, 2, 2, 2) dice no y la respuesta es sí."""
    valor, solucion = _estrategia(KK).resolver((3, 3, 2, 2, 2))
    assert valor is False
    assert problema.sumas((3, 3, 2, 2, 2), solucion) in {(7, 5), (5, 7)}


def test_kk_ejemplo_8_7_6_5_4():
    """8-7=1, 6-5=1, 4-1=3, 3-1=2: deja diferencia 2 (7+5+4 = 16 contra 8+6 = 14),
    aunque 8+7 = 6+5+4 = 15 es una partición perfecta."""
    instancia = (8, 7, 6, 5, 4)
    valor, solucion = _estrategia(KK).resolver(instancia)
    assert valor is False
    assert solucion == (1, 3, 4)
    assert problema.sumas(instancia, solucion) == (16, 14)
    assert _estrategia("fuerza bruta").resolver(instancia)[0] is True


@pytest.mark.parametrize("instancia, lados", [
    ((5, 5), (5, 5)),                 # una diferencia: 5-5 = 0
    ((4, 4, 4, 4), (8, 8)),           # 4-4 y 4-4 dejan 0 y 0
    ((1, 1, 1, 1, 1, 1), (3, 3)),
    ((10, 10, 10), (10, 20)),         # 10-10 = 0, queda un 10 suelto
    ((2, 1, 1), (2, 2)),              # 2-1 = 1, 1-1 = 0
])
def test_kk_con_repetidos(instancia, lados):
    """Con valores repetidos, los empates no cambian las diferencias ni la respuesta."""
    valor, solucion = _estrategia(KK).resolver(instancia)
    assert sorted(problema.sumas(instancia, solucion)) == sorted(lados)
    assert valor == (lados[0] == lados[1])


def test_kk_siempre_devuelve_particion():
    """Diga sí o no, entrega el reparto que armó, y nunca dice un sí falso."""
    rng = random.Random(4)
    fb = _estrategia("fuerza bruta")
    for _ in range(300):
        instancia = problema.generar_instancia(rng, rng.randint(1, 12), maximo=50)
        valor, solucion = _estrategia(KK).resolver(instancia)
        assert solucion is not None
        problema.verificar(instancia, (valor, solucion))
        if valor:
            assert fb.resolver(instancia)[0] is True, instancia


def test_kk_cota_siete_sextos():
    """El lado más pesado nunca pasa de 7/6 del mejor posible (Fischetti y Martello, 1987)."""
    rng = random.Random(76)
    kk = _estrategia(KK)
    for _ in range(300):
        instancia = problema.generar_instancia(rng, rng.randint(2, 10), maximo=40, suma_par=False)
        _, solucion = kk.resolver(instancia)
        pesado_kk = max(problema.sumas(instancia, solucion))
        # El mejor lado pesado posible, revisando todos los subconjuntos.
        total = sum(instancia)
        n = len(instancia)
        optimo = min(max(s, total - s) for s in
                     (sum(instancia[i] for i in range(n) if m >> i & 1) for m in range(2 ** n)))
        assert 6 * pesado_kk <= 7 * optimo, (instancia, pesado_kk, optimo)


@pytest.mark.parametrize("nombre", ["programación dinámica", "backtracking"])
def test_n_grande_sin_romperse(nombre):
    """Con n = 3000 la fuerza bruta no termina; las otras exactas sí, y sin desbordar la pila."""
    estrategia = _estrategia(nombre)
    si = (1,) * 3000                       # mitad 1500: el backtracking baja 1500 niveles
    problema.verificar(si, estrategia.resolver(si), True)


def test_trampa_de_paridad_para_backtracking():
    """
    Todos pares y la mitad impar: la respuesta es no, pero ninguna poda lo ve.
    El backtracking prueba casi todas las combinaciones (crece como 2^n);
    la programación dinámica llena su tabla igual que siempre, O(n·S).
    Aquí se comprueba con n = 3000 en la tabla y n = 16 en el backtracking.
    """
    pd, bt = _estrategia("programación dinámica"), _estrategia("backtracking")
    grande = (2,) * 2999 + (4,)            # suma 6002, mitad 3001
    problema.verificar(grande, pd.resolver(grande), False)
    chica = (2,) * 15 + (4,)               # suma 34, mitad 17
    problema.verificar(chica, bt.resolver(chica), False)


def test_programacion_dinamica_numeros_grandes_pocos():
    """La tabla depende de S, no de n: pocos números enormes también se resuelven bien."""
    pd = _estrategia("programación dinámica")
    problema.verificar((100_000, 60_000, 40_000), pd.resolver((100_000, 60_000, 40_000)), True)
    problema.verificar((100_000, 60_000, 40_002), pd.resolver((100_000, 60_000, 40_002)), False)
