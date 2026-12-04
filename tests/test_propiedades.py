"""
Pruebas de propiedades: reglas que deben cumplirse en TODA instancia, revisadas
sobre muchas instancias generadas al azar con semilla fija (sin hypothesis:
random.Random, para que cada fallo se pueda repetir con su semilla).

Qué se revisa:
1. Oráculo independiente: la fuerza bruta coincide con un cálculo de sumas
   alcanzables hecho con los bits de un entero, que no comparte código con
   ninguna estrategia. Sin esto, la fuerza bruta solo se compara consigo misma.
2. Las exactas (tabla y backtracking) coinciden con la fuerza bruta en n
   pequeño, y entre ellas en n mediano, donde la fuerza bruta ya no alcanza.
3. El certificado: si una exacta dice sí, sus posiciones van en orden
   creciente, sin repetir, dentro del rango, y suman exactamente S/2; si dice
   no, devuelve None. Se comprueba a mano, sin problema.verificar, para no
   heredar lo que el verificador deja pasar (un «sí» sin partición cuando se
   conoce la respuesta, o posiciones desordenadas).
4. Suma impar implica no, en las cuatro.
5. Invariancia: permutar la instancia o multiplicarla por una constante no
   cambia la respuesta. Vale también para Karmarkar-Karp: siempre toma los
   dos mayores valores, así que la sucesión de diferencias no depende del
   orden de entrada, y escalar multiplica todas las diferencias por igual.
6. Monotonía: si A se puede partir, A con dos copias de un mismo número
   también (una copia a cada lado). Y una partición plantada siempre se halla.
7. Karmarkar-Karp nunca dice sí con un reparto que no cuadra, su sí implica el sí de
   la fuerza bruta, y su lado pesado no pasa de 7/6 del óptimo, aquí con
   multiconjuntos con muchos repetidos y n hasta 30.

Dominio (proyecto/problema.py): enteros POSITIVOS. Los ceros no están en el
dominio y por eso no se generan.
"""

import random
import sys

import pytest

from proyecto import problema
from proyecto.estrategias import ESTRATEGIAS

FUERZA_BRUTA = ESTRATEGIAS[0]
EXACTAS = [e for e in ESTRATEGIAS if e.exacta]
EXACTAS_RAPIDAS = [e for e in EXACTAS if e is not FUERZA_BRUTA]
APROXIMADA = next(e for e in ESTRATEGIAS if not e.exacta)

SEMILLAS = list(range(6))          # cada semilla es un lote; el fallo dice cuál
POR_SEMILLA = 60                   # instancias por lote
N_MAX_FUERZA_BRUTA = 12

# Bordes que se revisan siempre, además de los aleatorios.
BORDES = [
    (), (1,), (2,), (1, 1), (1, 2), (5, 5), (1, 1, 5), (2, 2, 6), (1, 2, 5),
    (3, 3, 2, 2, 2), (1, 1, 1), (1, 1, 1, 1), (7, 7, 7), (7, 7, 7, 7),
    (2,) * 7 + (4,), (100, 1, 1, 1), (1,) * 11 + (11,),
]


# ---------------------------------------------------------------------------
# Generadores
# ---------------------------------------------------------------------------

def oraculo(instancia):
    """
    ¿Se puede partir? Con las sumas alcanzables guardadas como bits de un
    entero: el bit s vale 1 si algún subconjunto suma s. No comparte código ni
    idea de implementación con las estrategias.
    """
    total = sum(instancia)
    if total % 2:
        return False
    alcanzables = 1
    for a in instancia:
        alcanzables |= alcanzables << a
    return bool(alcanzables >> (total // 2) & 1)


def mejor_lado_pesado(instancia):
    """El menor valor posible del lado más pesado, con el mismo truco de bits."""
    total = sum(instancia)
    alcanzables = 1
    for a in instancia:
        alcanzables |= alcanzables << a
    mitad = total // 2
    mejor = max(s for s in range(mitad + 1) if alcanzables >> s & 1)
    return total - mejor


def particion_plantada(rng, n, maximo):
    """
    Una instancia de n números que SÍ se puede partir: se arma un lado al azar
    y el otro se obtiene repartiendo la misma suma en partes positivas.
    """
    k = rng.randint(1, max(1, n - 1))
    lado = [rng.randint(1, maximo) for _ in range(k)]
    meta, resto = sum(lado), n - k
    resto = min(resto, meta)                 # no se pueden hacer más partes que unidades
    cortes = sorted(rng.sample(range(1, meta), resto - 1)) if resto > 1 else []
    otro = [b - a for a, b in zip([0] + cortes, cortes + [meta])]
    numeros = lado + otro
    rng.shuffle(numeros)
    return tuple(numeros)


def instancia_al_azar(rng, n_max):
    """Mezcla de familias: chicos con muchos repetidos, amplios, de n bits y plantados."""
    n = rng.randint(0, n_max)
    familia = rng.randrange(4)
    if familia == 0:                         # pocos valores distintos: multiconjunto
        valores = [rng.randint(1, 9) for _ in range(rng.randint(1, 3))]
        return tuple(rng.choice(valores) for _ in range(n))
    if familia == 1:                         # números de 1 a 30
        return tuple(rng.randint(1, 30) for _ in range(n))
    if familia == 2:                         # números de hasta n bits (la familia difícil)
        return tuple(rng.randint(1, max(2, 2 ** n)) for _ in range(n))
    return particion_plantada(rng, max(n, 2), 20)


def lote(semilla, n_max=N_MAX_FUERZA_BRUTA, cuantas=POR_SEMILLA):
    rng = random.Random(semilla)
    return [instancia_al_azar(rng, n_max) for _ in range(cuantas)]


def revisar_certificado_exacta(instancia, resultado):
    """El contrato de las exactas, comprobado sin problema.verificar."""
    valor, solucion = resultado
    assert type(valor) is bool, f"valor no es bool: {valor!r}"
    if not valor:
        assert solucion is None, f"dijo no y devolvió {solucion!r} en vez de None"
        return
    assert isinstance(solucion, tuple), f"dijo sí sin tupla de posiciones: {solucion!r}"
    assert all(type(i) is int and 0 <= i < len(instancia) for i in solucion), solucion
    assert all(a < b for a, b in zip(solucion, solucion[1:])), \
        f"posiciones no estrictamente crecientes: {solucion}"
    lado = sum(instancia[i] for i in solucion)
    resto = sum(instancia[i] for i in range(len(instancia)) if i not in set(solucion))
    assert lado == resto == sum(instancia) // 2, f"lados {lado} y {resto}"


# ---------------------------------------------------------------------------
# 1 y 2. Oráculos
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("semilla", SEMILLAS)
def test_fuerza_bruta_contra_oraculo_independiente(semilla):
    respuestas = set()
    for instancia in BORDES + lote(semilla):
        esperado = oraculo(instancia)
        respuestas.add(esperado)
        assert FUERZA_BRUTA.resolver(instancia)[0] == esperado, (instancia, semilla)
    assert respuestas == {True, False}, "el lote no trae síes y noes"


@pytest.mark.parametrize("estrategia", EXACTAS_RAPIDAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS)
def test_exactas_coinciden_con_fuerza_bruta(estrategia, semilla):
    for instancia in BORDES + lote(semilla):
        esperado = FUERZA_BRUTA.resolver(instancia)[0]
        assert estrategia.resolver(instancia)[0] == esperado, (instancia, semilla)


@pytest.mark.parametrize("semilla", SEMILLAS)
def test_tabla_y_backtracking_coinciden_en_n_mediano(semilla):
    """De 13 a 24 números chicos: la fuerza bruta ya no alcanza, el oráculo sí."""
    rng = random.Random(1000 + semilla)
    for _ in range(25):
        n = rng.randint(13, 24)
        if rng.random() < 0.5:
            instancia = tuple(rng.randint(1, 60) for _ in range(n))
        else:
            instancia = particion_plantada(rng, n, 60)
        esperado = oraculo(instancia)
        for estrategia in EXACTAS_RAPIDAS:
            resultado = estrategia.resolver(instancia)
            assert resultado[0] == esperado, (estrategia.nombre, instancia, semilla)
            revisar_certificado_exacta(instancia, resultado)


# ---------------------------------------------------------------------------
# 3 y 4. Certificado y paridad
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("estrategia", EXACTAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS)
def test_certificado_de_las_exactas(estrategia, semilla):
    for instancia in BORDES + lote(semilla):
        revisar_certificado_exacta(instancia, estrategia.resolver(instancia))


@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS)
def test_suma_impar_implica_no(estrategia, semilla):
    rng = random.Random(2000 + semilla)
    for instancia in lote(semilla):
        if not instancia:
            continue
        if sum(instancia) % 2 == 0:          # se vuelve impar subiendo un número en 1
            i = rng.randrange(len(instancia))
            instancia = instancia[:i] + (instancia[i] + 1,) + instancia[i + 1:]
        assert estrategia.resolver(instancia)[0] is False, instancia


# ---------------------------------------------------------------------------
# 5 y 6. Invariancia y monotonía
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS)
def test_invariante_ante_permutaciones(estrategia, semilla):
    rng = random.Random(3000 + semilla)
    for instancia in BORDES + lote(semilla):
        base = estrategia.resolver(instancia)[0]
        for _ in range(3):
            permutada = list(instancia)
            rng.shuffle(permutada)
            permutada = tuple(permutada)
            valor, solucion = estrategia.resolver(permutada)
            assert valor == base, (instancia, permutada)
            if estrategia.exacta:
                revisar_certificado_exacta(permutada, (valor, solucion))


@pytest.mark.parametrize("estrategia", ESTRATEGIAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS[:3])
def test_invariante_ante_escala(estrategia, semilla):
    rng = random.Random(4000 + semilla)
    for instancia in lote(semilla, n_max=10, cuantas=40):
        if max(instancia, default=0) > 1000:   # que la tabla no crezca de más
            continue
        c = rng.randint(2, 5)
        escalada = tuple(c * x for x in instancia)
        assert estrategia.resolver(escalada)[0] == estrategia.resolver(instancia)[0], \
            (instancia, c)


@pytest.mark.parametrize("estrategia", EXACTAS, ids=lambda e: e.nombre)
@pytest.mark.parametrize("semilla", SEMILLAS[:3])
def test_agregar_un_par_conserva_el_si(estrategia, semilla):
    rng = random.Random(5000 + semilla)
    for instancia in lote(semilla, n_max=10):
        if not oraculo(instancia):
            continue
        v = rng.randint(1, 50)
        posicion = rng.randint(0, len(instancia))
        ampliada = instancia[:posicion] + (v,) + instancia[posicion:] + (v,)
        resultado = estrategia.resolver(ampliada)
        assert resultado[0] is True, (instancia, v)
        revisar_certificado_exacta(ampliada, resultado)


@pytest.mark.parametrize("estrategia", EXACTAS_RAPIDAS, ids=lambda e: e.nombre)
def test_particion_plantada_hasta_n_40(estrategia):
    rng = random.Random(6000)
    for _ in range(60):
        instancia = particion_plantada(rng, rng.randint(2, 40), 100)
        resultado = estrategia.resolver(instancia)
        assert resultado[0] is True, instancia
        revisar_certificado_exacta(instancia, resultado)


# ---------------------------------------------------------------------------
# 7. La aproximada (Karmarkar-Karp)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("semilla", SEMILLAS)
def test_aproximada_nunca_miente(semilla):
    """Su reparto cubre todo; dice sí solo si los lados cuadran; su sí es un sí real."""
    for instancia in BORDES + lote(semilla):
        valor, solucion = APROXIMADA.resolver(instancia)
        assert type(valor) is bool
        assert isinstance(solucion, tuple)
        assert all(a < b for a, b in zip(solucion, solucion[1:]))
        assert all(0 <= i < len(instancia) for i in solucion)
        lado = sum(instancia[i] for i in solucion)
        assert valor == (2 * lado == sum(instancia)), (instancia, solucion)
        if valor:
            assert FUERZA_BRUTA.resolver(instancia)[0] is True, instancia


@pytest.mark.parametrize("semilla", SEMILLAS)
def test_aproximada_cota_siete_sextos_con_repetidos(semilla):
    rng = random.Random(7000 + semilla)
    for _ in range(80):
        n = rng.randint(1, 30)
        valores = [rng.randint(1, 40) for _ in range(rng.randint(1, 5))]
        instancia = tuple(rng.choice(valores) for _ in range(n))
        _, solucion = APROXIMADA.resolver(instancia)
        lado = sum(instancia[i] for i in solucion)
        pesado = max(lado, sum(instancia) - lado)
        assert 6 * pesado <= 7 * mejor_lado_pesado(instancia), instancia


# ---------------------------------------------------------------------------
# Efecto lateral del backtracking
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("instancia", [(1,) * 3000, (2, 2, 6), (1, 2, 3, 4)],
                         ids=["n3000", "no", "si"])
def test_backtracking_restaura_el_limite_de_recursion(instancia):
    """Sube el límite de recursión si lo necesita, pero lo deja como estaba."""
    backtracking = next(e for e in ESTRATEGIAS if e.nombre == "backtracking")
    antes = sys.getrecursionlimit()
    backtracking.resolver(instancia)
    assert sys.getrecursionlimit() == antes
