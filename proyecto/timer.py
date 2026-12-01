"""
El instrumento de medición: la clase Timer del cuaderno de Aponte (clase del
20-nov), copiada tal cual, como él pidió. Sale del tutorial de Real Python
«Python Timer Functions: Three Ways to Monitor Your Code» (Geir Arne Hjelle),
el mismo código que publica el paquete codetiming.

Por dentro usa time.perf_counter(): un reloj de alta resolución cuyo valor
suelto no significa nada; lo que sirve es la resta entre dos lecturas, en
segundos.

Las tres formas de usarla:
1. start / stop:      t = Timer(logger=None); t.start(); f(x); s = t.stop()
2. context manager:   with Timer(name="f", logger=None): f(x)
3. decorador:         @Timer(name="f", logger=None) sobre la definición de f

El medidor del proyecto (proyecto/medir.py) usa la forma 1, por dos razones:
- La estadística necesita CADA medición. Las formas 2 y 3 están pensadas para
  acumular en Timer.timers, que guarda la SUMA de todas las mediciones con el
  mismo nombre.
- El decorador no sirve sobre una función recursiva (el backtracking): cada
  llamada interna intenta arrancar el mismo reloj ya en marcha y salta
  TimerError.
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
