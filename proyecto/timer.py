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

"""
El instrumento de medición: la clase Timer de Real Python, copiada sin
cambios del tutorial «Python Timer Functions: Three Ways to Monitor Your Code»
(Geir Arne Hjelle). Es el mismo código que publica el paquete codetiming.

Por dentro usa time.perf_counter(): un reloj de alta resolución cuyo valor
suelto no significa nada; lo que sirve es la resta entre dos lecturas, en
segundos.

Las tres formas de usarla:
1. start / stop:      t = Timer(logger=None); t.start(); f(x); s = t.stop()
2. context manager:   with Timer(name="f", logger=None): f(x)
3. decorador:         @Timer(name="f", logger=None) sobre la definición de f

El medidor del proyecto (proyecto/medir.py) usa la forma 1 porque la
estadística necesita CADA medición: las formas 2 y 3 están pensadas para
acumular en Timer.timers, que guarda la SUMA de todas las mediciones con el
mismo nombre. (El decorador tampoco sirve sobre una función recursiva: cada
llamada interna intentaría arrancar el mismo reloj ya en marcha y saltaría
TimerError.)
"""

import time
from contextlib import ContextDecorator
from dataclasses import dataclass, field
from typing import Any, Callable, ClassVar, Dict, Optional


class TimerError(Exception):
    """A custom exception used to report errors in use of Timer class"""


@dataclass
class Timer(ContextDecorator):
    """Time your code using a class, context manager, or decorator"""

    timers: ClassVar[Dict[str, float]] = {}
    name: Optional[str] = None
    text: str = "Elapsed time: {:0.4f} seconds"
    logger: Optional[Callable[[str], None]] = print
    _start_time: Optional[float] = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        """Initialization: add timer to dict of timers"""
        if self.name:
            self.timers.setdefault(self.name, 0)

    def start(self) -> None:
        """Start a new timer"""
        if self._start_time is not None:
            raise TimerError(f"Timer is running. Use .stop() to stop it")

        self._start_time = time.perf_counter()

    def stop(self) -> float:
        """Stop the timer, and report the elapsed time"""
        if self._start_time is None:
            raise TimerError(f"Timer is not running. Use .start() to start it")

        # Calculate elapsed time
        elapsed_time = time.perf_counter() - self._start_time
        self._start_time = None

        # Report elapsed time
        if self.logger:
            self.logger(self.text.format(elapsed_time))
        if self.name:
            self.timers[self.name] += elapsed_time

        return elapsed_time

    def __enter__(self) -> "Timer":
        """Start a new timer as a context manager"""
        self.start()
        return self

    def __exit__(self, *exc_info: Any) -> None:
        """Stop the context manager timer"""
        self.stop()
