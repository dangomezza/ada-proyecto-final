"""Registro de estrategias del experimento."""

from dataclasses import dataclass
from typing import Callable, Optional

from . import backtracking, fuerza_bruta, karmarkar_karp, programacion_dinamica


@dataclass(frozen=True)
class Estrategia:
    """Función, complejidades y condiciones de medición."""

    nombre: str
    resolver: Callable
    tiempo: str = "por calcular"
    espacio: str = "por calcular"
    n_max: Optional[int] = None
    exacta: bool = True


# Las pruebas aleatorias usan la primera estrategia exacta como referencia.
ESTRATEGIAS = [
    Estrategia("fuerza bruta", fuerza_bruta.resolver, tiempo="O(n·2^n)", espacio="O(n)"),
    Estrategia("programación dinámica", programacion_dinamica.resolver,
               tiempo="O(n·S)", espacio="O(n·S)"),
    Estrategia("backtracking", backtracking.resolver, tiempo="O(2^n)", espacio="O(n)"),
    Estrategia("Karmarkar-Karp", karmarkar_karp.resolver, tiempo="O(n log n)", espacio="O(n)",
               exacta=False),
]
