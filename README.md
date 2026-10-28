# Proyecto final — Análisis y Diseño de Algoritmos (UNAL Manizales, 2026-2)

Daniel Felipe Gómez Zapata · Profesor: Jairo Hernán Aponte Melo

Un solo problema, resuelto con varias estrategias de diseño (mínimo cuatro) y
comparado de dos formas: **analítica** (complejidad de cada solución) y
**experimental** (miles de instancias aleatorias, tiempos medidos, estadística y
gráficas). Sustentación en la semana 16 (7 al 11 de diciembre).

> **Estado (28-oct):** esqueleto genérico. El problema **todavía no está acordado**
> con el profesor, así que no hay código del problema: todo lo que depende de él
> lanza `NotImplementedError` y sus pruebas se saltan. Requisitos y preguntas
> pendientes en [`REQUISITOS.md`](REQUISITOS.md).

## Estructura

```
proyecto/
  problema.py          el problema: tamano(), generar_instancia(rng, n), verificar()
  estrategias/         una estrategia por módulo, todas con resolver(instancia) -> (valor, solucion)
    __init__.py        ESTRATEGIAS: el registro que leen las pruebas y el medidor
    exhaustiva.py  backtracking.py  dividir_conquistar.py  memorizacion.py  tabulacion.py
  instancias.py        lotes aleatorios reproducibles (semilla maestra -> una semilla por instancia)
  medir.py             corre todo y escribe resultados/tiempos.csv (+ .json con la máquina)
  estadisticas.py      mediana, cuartiles, mín., máx., desviación por estrategia y n
  graficas.py          diagramas de cajas por n y mediana contra n (escala log)
tests/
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

## Al elegir el problema

1. Enunciado y representación de la instancia en `proyecto/problema.py`; implementar sus tres funciones.
2. Cada estrategia en su módulo. En `estrategias/__init__.py`, su complejidad
   (`tiempo`, `espacio`) y un `n_max` para las exponenciales, que no aguantan n grandes.
   Voraces, aproximados o probabilísticos: módulo nuevo y `exacta=False`.
3. Llenar `CASOS_PRUEBA` y `CASO_CRUZADO` en `tests/test_estrategias.py`.
4. Medir, resumir, graficar y escribir el informe con las conclusiones (formato por definir: ver `REQUISITOS.md`).
