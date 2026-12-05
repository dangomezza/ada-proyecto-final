# La mitad exacta: cuatro estrategias frente a Partition

Daniel Felipe Gómez Zapata · Análisis y Diseño de Algoritmos, Universidad Nacional de Colombia, Sede Manizales

Repositorio: https://github.com/dangomezza/ada-proyecto-final

**Partition** (versión de decisión): ¿se puede partir un multiconjunto de enteros positivos en dos partes de igual
suma? {1, 2, 3, 4} → sí ({1, 4} y {2, 3}); {1, 2, 5} → no. El problema es NP-completo. Este proyecto lo resuelve con
cuatro estrategias y las compara de forma analítica (complejidad) y experimental (tiempos medidos sobre miles de
instancias aleatorias, con estadística y gráficas). El análisis completo está en el informe,
`Informe Proyecto Final - Daniel Gómez.pdf`, que se entrega aparte.

| Estrategia | Tiempo | Espacio | ¿Siempre acierta? |
|---|---|---|---|
| Fuerza bruta | O(n·2^n) | O(n) | sí |
| Programación dinámica (tabulación) | O(n·S), pseudopolinomial | O(n·S) | sí |
| Backtracking con poda | O(2^n) | O(n) | sí |
| Karmarkar-Karp (método de diferencias) | O(n log n) | O(n) | no; el lado que más suma ≤ 7/6 del óptimo |

Todas tienen la misma interfaz: `resolver(instancia)` recibe una tupla de enteros positivos y devuelve
`(valor, solucion)`. `valor` es `True` o `False`; `solucion` son las posiciones del primer lado, en orden creciente,
o `None` si no hay partición. Karmarkar-Karp devuelve siempre su reparto, también cuando las sumas difieren, para
medir qué tan cerca quedó. La programación dinámica reserva una tabla de (n + 1)(S/2 + 1) casillas: con sumas enormes
no cabe en memoria y Python lanza `MemoryError` u `OverflowError`, que no son un «no».

## Uso

Requiere Python 3.10 o posterior. Los datos del informe se midieron con CPython 3.14.4 en macOS.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-exactas.txt     # las versiones exactas del experimento
.venv/bin/python -m pytest                            # las 357 pruebas
```

Con Python 3.10 o 3.11, instala `requirements.txt` en lugar de `requirements-exactas.txt`.

Para regenerar todas las tablas y figuras del informe desde los datos medidos, sin volver a medir:

```bash
.venv/bin/python -m proyecto.experimento --analizar   # estadística, tablas y figuras del experimento principal
.venv/bin/python -m proyecto.recursos --analizar      # memoria y operaciones básicas
.venv/bin/python -m proyecto.ruido --analizar         # repeticiones
.venv/bin/python -m proyecto.lenguaje_c --analizar    # Python frente a C
.venv/bin/python -m proyecto.escenarios               # la medición principal frente a la de otras condiciones
.venv/bin/python -m proyecto.figuras_informe          # al final: las figuras que usan los resúmenes anteriores
```

Para volver a medir (macOS, con el compilador `cc`). El script comprueba antes que el equipo esté conectado, sin modo
de bajo consumo, sin otras aplicaciones abiertas y sin procesos que pasen del 10 % de
CPU; si una condición falla, no mide. Medir de nuevo **sobrescribe**
`resultados/dificil` y `resultados/facil`. Memoria y operaciones se miden aparte, con
`.venv/bin/python -m proyecto.recursos`.

```bash
./correr_experimento.sh --revisar    # solo comprueba las condiciones
./correr_experimento.sh              # mide tiempos, repeticiones y C, y registra el estado del equipo en resultados/condiciones.txt
```

Una medición a medida, que no toca los datos del informe y queda en `resultados/a-medida/`:

```bash
.venv/bin/python -m proyecto.medir --tamanos 8 12 16 --maximo '2^n' --tope "fuerza bruta=16" --por-tamano 50
```

## Datos

- `resultados/dificil/`: números de 1 a 2^n, con n de 6 a 24. `resultados/facil/`: números de 1 a 1000, con n de 5 a
  100. Mil instancias por tamaño.
- `tiempos.csv` tiene una fila por ejecución: `instancia, n, semilla, estrategia, tiempo_ms, valor, diferencia, orden`.
  Cada instancia se regenera desde su semilla. `tiempos.json` guarda la máquina, los parámetros y el orden de medición.
- Al lado están los resúmenes (`resumen.csv`, `significancia.csv`, `aciertos.csv`, `contraste.csv`,
  `error_relativo_resumen.csv`), las mediciones complementarias (`recursos.csv`, `ruido.csv`, `tiempos_c.csv`), las tablas
  `.tex` y la carpeta `graficas/`.
- `resultados/condiciones.txt`: el estado del equipo al empezar y al terminar la medición.
- `resultados/escenarios/`: la misma medición en otras condiciones (en batería, con bajo consumo y otras aplicaciones
  abiertas), comparada con la principal mediante `.venv/bin/python -m proyecto.escenarios`.

## Estructura

```
proyecto/
  problema.py          el problema: generador de instancias y verificador de soluciones
  estrategias/         fuerza_bruta.py, programacion_dinamica.py, backtracking.py, karmarkar_karp.py
  timer.py             la clase Timer de Real Python, sin cambios
  instancias.py        lotes reproducibles: una semilla maestra, una semilla por instancia
  medir.py             mide con el Timer, en orden aleatorio con semilla fija, y escribe el CSV
  experimento.py       el experimento principal: dos familias, un solo comando
  estadisticas.py      descriptiva, prueba de signos, Wilcoxon y aciertos de Karmarkar-Karp
  contraste.py         crecimiento medido frente al teórico, con bootstrap
  aproximacion.py      error relativo de Karmarkar-Karp frente a un oráculo exacto
  recursos.py          memoria y operaciones básicas
  ruido.py             repeticiones de una muestra y costo del Timer
  lenguaje_c.py        las mismas instancias en C
  escenarios.py        compara una medición en otras condiciones con la principal
  graficas.py, figuras_informe.py, tablas.py    figuras y tablas del informe, desde los CSV
c/partition.c          las cuatro estrategias en C
colab/                 cuaderno opcional para medir en Google Colab
tests/                 357 pruebas: casos diseñados, verificación cruzada, propiedades contra un oráculo e instrumentos
resultados/            los datos medidos (ver «Datos»)
correr_experimento.sh  comprueba el equipo y corre todas las mediciones
```
