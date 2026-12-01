# Proyecto final — Análisis y Diseño de Algoritmos (UNAL Manizales, 2026-2)

Daniel Felipe Gómez Zapata · Profesor: Jairo Hernán Aponte Melo

Un solo problema, resuelto con varias estrategias de diseño (mínimo cuatro) y
comparado de dos formas: **analítica** (complejidad de cada solución) y
**experimental** (miles de instancias aleatorias, tiempos medidos, estadística y
gráficas). Sustentación en la semana 16 (7 al 11 de diciembre).

**Problema: Partition, versión de decisión** (asignado por Aponte el 18-nov). ¿Se puede
partir un multiconjunto de enteros positivos en dos subconjuntos de suma exactamente igual?
{1, 2, 3, 4} → sí; {1, 2, 5} → no. Enunciado y convenciones en `proyecto/problema.py`.

> **Estado (1-dic):** las cuatro estrategias funcionan y pasan sus 258 pruebas (130 de ejemplos y casos borde, y 128 por propiedades contra un oráculo independiente). El experimento
> completo (dos familias de instancias, 1000 por tamaño) está en `resultados/`, y el informe es
> `Proyecto Final - Daniel Gómez.pdf`. Requisitos y preguntas pendientes en [`REQUISITOS.md`](REQUISITOS.md).

| Estrategia | Tiempo | Espacio | ¿Siempre acierta? |
|---|---|---|---|
| Fuerza bruta | O(n·2^n) | O(n) | sí |
| Programación dinámica (tabulación) | O(n·S), pseudopolinomial | O(n·S) | sí |
| Backtracking con poda | O(2^n) peor caso | O(n) | sí |
| Voraz LPT | O(n log n) | O(n) | no (lado pesado ≤ 7/6 del óptimo) |

## Estructura

```
proyecto/
  problema.py          Partition: tamano(), generar_instancia(rng, n), verificar()
  timer.py             la clase Timer de la clase del 20-nov (Real Python), tal cual
  estrategias/         una estrategia por módulo, todas con resolver(instancia) -> (sí/no, partición)
    __init__.py        ESTRATEGIAS: el registro que leen las pruebas y el medidor
    fuerza_bruta.py  programacion_dinamica.py  backtracking.py  voraz_lpt.py
  instancias.py        lotes aleatorios reproducibles (semilla maestra -> una semilla por instancia)
  medir.py             corre todo con el Timer y escribe un CSV en ms (+ .json con la máquina)
  experimento.py       el experimento del informe: dos familias, un solo comando
  estadisticas.py      mediana, cuartiles, mín., máx., desviación, Wilcoxon por parejas, aciertos de LPT
  graficas.py          diagramas de cajas y mediana contra n (escala log)
  tablas.py            las tablas LaTeX del informe, escritas desde los CSV
tests/
  test_problema.py     el generador y el verificador (que rechace cada tipo de error)
  test_estrategias.py  pruebas diseñadas, verificación cruzada y aleatorias (como el notebook de la subasta)
  test_herramientas.py la tubería de medición, probada con un problema de juguete
resultados/
  dificil/             números de 1 a 2^n: tiempos.csv, resumen, significancia, aciertos, gráficas
  facil/               números de 1 a 1000
```

La estructura de las pruebas y los docstrings (Parámetros, Precondiciones,
Retorna) sigue la del notebook del parcial 2 (subasta de acciones), que a su vez
sigue la plantilla del morral que dio Aponte.

## Uso

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest                          # las 258 pruebas
.venv/bin/python -m proyecto.experimento            # mide las dos familias y lo analiza todo
.venv/bin/python -m proyecto.experimento --analizar # solo estadística, gráficas y tablas
.venv/bin/python -m proyecto.medir --tamanos 8 12 16 --maximo 2^n --tope "fuerza bruta=16"  # a medida
```

El experimento completo toma unos 15 minutos de cómputo en un portátil (la mayor parte, la fuerza
bruta y la tabla en los tamaños grandes de la familia difícil). Si el equipo se duerme, la medición
se pausa pero no se altera: `perf_counter` no cuenta el tiempo de sueño.

## Para añadir una estrategia

1. Su módulo en `proyecto/estrategias/`, con `resolver(instancia)` que retorne `(valor, solucion)`.
2. Una línea en `estrategias/__init__.py` con su complejidad (`tiempo`, `espacio`) y, si es
   exponencial, un `n_max`. Si no siempre acierta (voraz, aproximada): `exacta=False`.
3. Las pruebas la toman solas: casos diseñados, cruzados y aleatorios contra la fuerza bruta.
