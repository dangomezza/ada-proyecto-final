# La mitad exacta: cuatro estrategias frente a Partition

Daniel Felipe Gómez Zapata · Análisis y Diseño de Algoritmos, Universidad Nacional de Colombia, Sede Manizales

Partition pregunta si un multiconjunto de enteros positivos se puede dividir en dos lados de igual suma. Es un problema de decisión NP-completo. En {1, 2, 3, 4}, los lados {1, 4} y {2, 3} suman 5. En {1, 2, 5}, cada lado tendría que sumar 4 y el 5 ya supera esa suma.

Comparé cuatro estrategias por su complejidad y por su rendimiento en miles de instancias aleatorias. El análisis completo está en `Informe Proyecto Final - Daniel Gómez.pdf`, que se entrega aparte. [Repositorio del proyecto](https://github.com/dangomezza/ada-proyecto-final).

| Estrategia | Tiempo | Espacio | ¿Siempre acierta? |
|---|---|---|---|
| Fuerza bruta | O(n·2^n) | O(n) | Sí |
| Programación dinámica por tabulación | O(n·S), pseudopolinomial | O(n·S) | Sí |
| Backtracking con poda | O(2^n) | O(n) | Sí |
| Karmarkar-Karp (método de diferencias) | O(n log n) | O(n) | No. El lado pesado es ≤ 7/6 del óptimo |

`n` es la cantidad de números y `S` es su suma. `resolver(instancia)` recibe una tupla de enteros positivos y devuelve `(valor, solucion)`. `valor` es `True` o `False`. `solucion` contiene las posiciones del primer lado en orden creciente. Si no hay partición, las exactas devuelven `None` y Karmarkar-Karp devuelve el reparto que encontró. La tabla de programación dinámica tiene (n + 1)(S/2 + 1) casillas. Con sumas muy grandes, la llamada puede lanzar `MemoryError` u `OverflowError`.

## Instalación y pruebas

Requiere Python 3.10 o posterior. Medí con CPython 3.14.4 en macOS. Para instalar las versiones del experimento y ejecutar las 357 pruebas, usa estos comandos desde la raíz del repositorio.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-exactas.txt
.venv/bin/python -m pytest
```

Con Python 3.10 o 3.11, instala `requirements.txt` en lugar de `requirements-exactas.txt`.

## Reproducir el análisis

Los comandos leen los datos guardados y regeneran las tablas y figuras. Ejecuta el último después de los demás porque usa sus resúmenes.

```bash
.venv/bin/python -m proyecto.experimento --analizar  # tiempos y error relativo
.venv/bin/python -m proyecto.recursos --analizar     # memoria y operaciones
.venv/bin/python -m proyecto.ruido --analizar        # repeticiones
.venv/bin/python -m proyecto.lenguaje_c --analizar    # Python frente a C
.venv/bin/python -m proyecto.escenarios              # medición en otras condiciones
.venv/bin/python -m proyecto.figuras_informe
```

## Volver a medir

La medición completa requiere macOS y el compilador `cc`. Al empezar, el script comprueba que el equipo esté conectado a la corriente, que el modo de bajo consumo esté desactivado, que no haya más aplicaciones abiertas que Finder y Terminal y que ningún proceso, salvo WindowServer, kernel_task y Terminal, use más del 10 % de un núcleo. Si una condición falla, se detiene antes de medir.

**Volver a medir sobrescribe `resultados/dificil` y `resultados/facil`.** La memoria y las operaciones se miden por separado con `.venv/bin/python -m proyecto.recursos`.

```bash
./correr_experimento.sh --revisar    # comprueba las condiciones
./correr_experimento.sh              # mide tiempos, repeticiones y C, y registra el estado del equipo
```

Para probar otros tamaños sin sustituir los datos del informe, usa una medición a medida. Queda en `resultados/a-medida/`.

```bash
.venv/bin/python -m proyecto.medir --tamanos 8 12 16 --maximo '2^n' --tope "fuerza bruta=16" --por-tamano 50
```

## Código y datos

- `proyecto/estrategias/` contiene las cuatro estrategias en Python. `proyecto/problema.py` genera instancias y verifica soluciones. `proyecto/timer.py` contiene el `Timer` de Real Python. `c/partition.c` implementa las mismas estrategias en C.
- `tests/` contiene las pruebas de las estrategias, el oráculo y los instrumentos. `colab/` contiene un cuaderno opcional para medir en Google Colab.
- `resultados/dificil/` usa números de 1 a 2^n, con `n` de 6 a 24. `resultados/facil/` usa números de 1 a 1000, con `n` de 5 a 100. Cada familia tiene 1000 instancias por tamaño.
- `tiempos.csv` guarda una fila por ejecución (`instancia, n, semilla, estrategia, tiempo_ms, valor, diferencia, orden`). `tiempos.json` guarda la máquina, los parámetros y el orden de medición. Las semillas permiten regenerar cada instancia.
- Las carpetas de cada familia también contienen los resúmenes, las tablas `.tex`, las gráficas y las mediciones complementarias. `resultados/condiciones.txt` registra el estado del equipo. `resultados/escenarios/` guarda la comparación con la medición en batería, con bajo consumo y otras aplicaciones abiertas.
