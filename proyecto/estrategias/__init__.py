"""
El registro de estrategias: la única lista que leen las pruebas y el medidor.

Para añadir una estrategia (voraz, aproximada, Monte Carlo, Las Vegas…):
1. Crear su módulo en esta carpeta con una función resolver(instancia) que
   retorne (valor, solucion).
2. Añadir una línea a ESTRATEGIAS. Si no siempre da el óptimo, exacta=False:
   las pruebas solo le exigen una solución válida y el informe mide además
   qué tan lejos queda del óptimo.
"""

from dataclasses import dataclass
from typing import Callable, Optional

from . import backtracking, dividir_conquistar, exhaustiva, memorizacion, tabulacion


@dataclass(frozen=True)
class Estrategia:
    """Una estrategia del experimento, con lo que el informe necesita de ella."""

    nombre: str
    resolver: Callable
    tiempo: str = "por calcular"       # complejidad temporal teórica, p. ej. "O(n·2^n)"
    espacio: str = "por calcular"      # complejidad espacial teórica
    n_max: Optional[int] = None        # mayor n con que se mide; None = sin tope
    exacta: bool = True                # False si no garantiza el óptimo


# El orden es el de los informes y las gráficas. La primera exacta es la
# referencia de las pruebas aleatorias.
ESTRATEGIAS = [
    Estrategia("exhaustiva", exhaustiva.resolver),
    Estrategia("backtracking", backtracking.resolver),
    Estrategia("dividir y conquistar", dividir_conquistar.resolver),
    Estrategia("memorización", memorizacion.resolver),
    Estrategia("tabulación", tabulacion.resolver),
]
