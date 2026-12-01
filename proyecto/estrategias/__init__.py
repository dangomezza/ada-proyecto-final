"""
El registro de estrategias: la única lista que leen las pruebas y el medidor.

Para añadir una estrategia (Karmarkar-Karp, memorización…):
1. Crear su módulo en esta carpeta con una función resolver(instancia) que
   retorne (valor, solucion), como dice proyecto/problema.py.
2. Añadir una línea a ESTRATEGIAS. Si no siempre acierta, exacta=False: las
   pruebas solo le exigen que lo que afirma sea cierto.
"""

from dataclasses import dataclass
from typing import Callable, Optional

from . import backtracking, fuerza_bruta, programacion_dinamica, voraz_lpt


@dataclass(frozen=True)
class Estrategia:
    """Una estrategia del experimento, con lo que el informe necesita de ella."""

    nombre: str
    resolver: Callable
    tiempo: str = "por calcular"       # complejidad temporal teórica, p. ej. "O(n·2^n)"
    espacio: str = "por calcular"      # complejidad espacial teórica
    n_max: Optional[int] = None        # mayor n con que se mide; None = sin tope
    exacta: bool = True                # False si no garantiza la respuesta correcta


# El orden es el de los informes y las gráficas. La primera exacta (la fuerza
# bruta) es la referencia de las pruebas aleatorias.
ESTRATEGIAS = [
    Estrategia("fuerza bruta", fuerza_bruta.resolver, tiempo="O(n·2^n)", espacio="O(n)"),
    Estrategia("programación dinámica", programacion_dinamica.resolver,
               tiempo="O(n·S)", espacio="O(n·S)"),
    Estrategia("backtracking", backtracking.resolver, tiempo="O(2^n)", espacio="O(n)"),
    Estrategia("voraz LPT", voraz_lpt.resolver, tiempo="O(n log n)", espacio="O(n)",
               exacta=False),
]
