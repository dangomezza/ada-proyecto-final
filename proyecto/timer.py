# La clase Timer de este archivo está copiada del tutorial de Real Python; es el mismo
# código del paquete codetiming, que se distribuye bajo la siguiente licencia:
#
# MIT License
#
# Copyright (c) 2019 Real Python
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Clase Timer de Real Python, del tutorial «Python Timer Functions: Three Ways
to Monitor Your Code» (Geir Arne Hjelle) y del paquete codetiming.

El cronómetro resta dos lecturas de time.perf_counter() para obtener segundos.

1. start / stop:      t = Timer(logger=None); t.start(); f(x); s = t.stop()
2. gestor de contexto: with Timer(name="f", logger=None): f(x)
3. decorador:         @Timer(name="f", logger=None) sobre la definición de f

El medidor usa start y stop para guardar cada ejecución por separado.
Timer.timers acumula los tiempos con el mismo nombre. Al decorar una
función recursiva, la llamada interna intenta iniciar un reloj en marcha
y lanza TimerError.
"""

import time
from contextlib import ContextDecorator
from dataclasses import dataclass, field
from typing import Any, Callable, ClassVar, Dict, Optional


class TimerError(Exception):
    """Error de uso del cronómetro."""


@dataclass
class Timer(ContextDecorator):
    """Mide tiempo como clase, gestor de contexto o decorador."""

    timers: ClassVar[Dict[str, float]] = {}
    name: Optional[str] = None
    text: str = "Elapsed time: {:0.4f} seconds"
    logger: Optional[Callable[[str], None]] = print
    _start_time: Optional[float] = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        """Registra el cronómetro si tiene nombre."""
        if self.name:
            self.timers.setdefault(self.name, 0)

    def start(self) -> None:
        """Inicia el cronómetro. Lanza TimerError si ya está en marcha."""
        if self._start_time is not None:
            raise TimerError(f"Timer is running. Use .stop() to stop it")

        self._start_time = time.perf_counter()

    def stop(self) -> float:
        """Detiene el cronómetro y devuelve los segundos transcurridos."""
        if self._start_time is None:
            raise TimerError(f"Timer is not running. Use .start() to start it")

        elapsed_time = time.perf_counter() - self._start_time
        self._start_time = None

        if self.logger:
            self.logger(self.text.format(elapsed_time))
        if self.name:
            self.timers[self.name] += elapsed_time

        return elapsed_time

    def __enter__(self) -> "Timer":
        """Inicia el cronómetro al entrar en el bloque."""
        self.start()
        return self

    def __exit__(self, *exc_info: Any) -> None:
        """Detiene el cronómetro al salir del bloque."""
        self.stop()
