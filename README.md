# Proyecto final — Análisis y Diseño de Algoritmos (UNAL Manizales, 2026-2)

Daniel Felipe Gómez Zapata · Profesor: Jairo Hernán Aponte Melo

Un solo problema, resuelto con varias estrategias de diseño (mínimo cuatro) y
comparado de dos formas: **analítica** (complejidad de cada solución) y
**experimental** (miles de instancias aleatorias, tiempos medidos, estadística y
gráficas). Sustentación en la semana 16 (7 al 11 de diciembre).

**Problema: Partition, versión de decisión** (asignado por Aponte el 18-nov). ¿Se puede
partir un multiconjunto de enteros positivos en dos subconjuntos de suma exactamente igual?
{1, 2, 3, 4} → sí; {1, 2, 5} → no. Enunciado y convenciones en `proyecto/problema.py`.

> **Estado (24-nov):** problema, verificador y fuerza bruta funcionando, con sus pruebas.
> Programación dinámica, backtracking y voraz LPT tienen el contrato escrito y lanzan
> `NotImplementedError`: sus pruebas se saltan hasta que existan. Requisitos y preguntas
> pendientes en [`REQUISITOS.md`](REQUISITOS.md).

## Estructura

```
proyecto/
  problema.py          Partition: tamano(), generar_instancia(rng, n), verificar()
  estrategias/         una estrategia por módulo, todas con resolver(instancia) -> (sí/no, partición)
    __init__.py        ESTRATEGIAS: el registro que leen las pruebas y el medidor
    fuerza_bruta.py  programacion_dinamica.py  backtracking.py  voraz_lpt.py
  instancias.py        lotes aleatorios reproducibles (semilla maestra -> una semilla por instancia)
  medir.py             corre todo y escribe resultados/tiempos.csv (+ .json con la máquina)
  estadisticas.py      mediana, cuartiles, mín., máx., desviación por estrategia y n
  graficas.py          diagramas de cajas por n y mediana contra n (escala log)
tests/
  test_problema.py     el generador y el verificador (que rechace cada tipo de error)
  test_estrategias.py  pruebas diseñadas, verificación cruzada y aleatorias (como el notebook de la subasta)
  test_herramientas.py la tubería de medición, probada con un problema de juguete
resultados/            CSV, resúmenes y gráficas del experimento
```

La estructura de las pruebas y los docstrings (Parámetros, Precondiciones,
Retorna) sigue la del notebook del parcial 2 (subasta de acciones), que a su vez
sigue la plantilla del morral que dio Aponte.

## Uso

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest                                   # pruebas
.venv/bin/python -m proyecto.medir --tamanos 4 8 12 16 --por-tamano 1000 --semilla 2026
.venv/bin/python -m proyecto.estadisticas resultados/tiempos.csv
.venv/bin/python -m proyecto.graficas resultados/tiempos.csv
```

## Para añadir una estrategia

1. Su módulo en `proyecto/estrategias/`, con `resolver(instancia)` que retorne `(valor, solucion)`.
2. Una línea en `estrategias/__init__.py` con su complejidad (`tiempo`, `espacio`) y, si es
   exponencial, un `n_max`. Si no siempre acierta (voraz, aproximada): `exacta=False`.
3. Las pruebas la toman solas: casos diseñados, cruzados y aleatorios contra la fuerza bruta.
