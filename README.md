# Proyecto final — Análisis y Diseño de Algoritmos (UNAL Manizales, 2026-2)

Daniel Felipe Gómez Zapata · Profesor: Jairo Hernán Aponte Melo

Un solo problema, resuelto con varias estrategias de diseño (mínimo cuatro) y
comparado de dos formas: **analítica** (complejidad de cada solución) y
**experimental** (miles de instancias aleatorias, tiempos medidos, estadística y
gráficas). Sustentación en la semana 16 (7 al 11 de diciembre).

**Problema: Partition, versión de decisión** (asignado por Aponte el 18-nov). ¿Se puede
partir un multiconjunto de enteros positivos en dos subconjuntos de suma exactamente igual?
{1, 2, 3, 4} → sí; {1, 2, 5} → no. Enunciado y convenciones en `proyecto/problema.py`.

> **Estado:** 354 pruebas aprobadas, incluidas 128 por propiedades. Los datos del experimento principal
> (dos familias, 1000 instancias por tamaño, medidas el 4-dic con la máquina libre) y de los complementos de memoria,
> operaciones, ruido, C y error relativo están en `resultados/`; una medición en otras condiciones, en
> `resultados/escenarios/`. El
> informe, `Informe Proyecto Final - Daniel Gómez.pdf`, se entrega aparte en Moodle.

| Estrategia | Tiempo | Espacio | ¿Siempre acierta? |
|---|---|---|---|
| Fuerza bruta | O(n·2^n) | O(n) | sí |
| Programación dinámica (tabulación) | O(n·S), pseudopolinomial | O(n·S) | sí |
| Backtracking con poda | O(2^n) peor caso | O(n) | sí |
| Karmarkar-Karp (método de diferencias) | O(n log n) | O(n) | no (lado pesado ≤ 7/6 del óptimo) |

## Estructura

```
proyecto/
  problema.py          Partition: tamano(), generar_instancia(rng, n), verificar()
  timer.py             la clase Timer de la clase del 20-nov (Real Python), tal cual
  estrategias/         una estrategia por módulo, todas con resolver(instancia) -> (valor, solucion)
    __init__.py        ESTRATEGIAS: el registro que leen las pruebas y el medidor
    fuerza_bruta.py  programacion_dinamica.py  backtracking.py  karmarkar_karp.py
  instancias.py        lotes aleatorios reproducibles (semilla maestra -> una semilla por instancia)
  medir.py             corre todo con el Timer, en orden aleatorio con semilla fija, y escribe un CSV en ms (+ .json)
  experimento.py       el experimento del informe: dos familias, un solo comando
  contraste.py         crecimiento medido frente al teórico (bootstrap) y prueba de la razón
  aproximacion.py      error relativo de Karmarkar-Karp por instancia, con un oráculo exacto (encuentro a mitad o bits)
  recursos.py          experimento complementario: memoria (tracemalloc) y operaciones básicas
  ruido.py             experimento complementario: repeticiones, costo del Timer, orden al azar
  lenguaje_c.py        las mismas instancias con las estrategias en C, frente a Python
  escenarios.py        el experimento medido en otras condiciones (con carga, Colab), frente a la corrida oficial
  estadisticas.py      media, mediana, cuartiles, rango, varianza, desviación, CV, Wilcoxon por parejas, aciertos de Karmarkar-Karp
  graficas.py          diagramas de cajas y mediana contra n (escala log)
  figuras_informe.py   las demás figuras, desde los CSV: contraste, parejas, memoria, lenguajes, aciertos, ruido, bootstrap, signos, distribucion y sumas
  tablas.py            las tablas LaTeX del informe, escritas desde los CSV
c/partition.c          las cuatro estrategias en C
colab/medir_en_colab.ipynb  mide el experimento principal en Google Colab desde el ZIP de la entrega
correr_experimento.sh  comprueba que la máquina esté libre y corre todo el experimento
tests/
  test_problema.py     el generador y el verificador (que rechace cada tipo de error)
  test_estrategias.py  pruebas diseñadas, verificación cruzada y aleatorias (como el notebook de la subasta)
  test_herramientas.py la tubería de medición, probada con un problema de juguete
  test_propiedades.py  reglas que deben cumplirse en toda instancia (oráculo, invariancias, certificado)
  test_recursos.py     que los contadores de operaciones y la medición de memoria digan la verdad
  test_lenguaje_c.py   que C responda lo mismo que Python y que se emparejen bien
  test_contraste_y_ruido.py  el bootstrap, las fórmulas y el resumen de las repeticiones
  test_aproximacion.py el oráculo contra fuerza bruta, el error relativo y la corroboración de las exactas
  test_escenarios.py   que cada medición se empareje con su oficial y que se rechace otra instancia o respuesta
  test_figuras_informe.py  que cada figura se dibuje y que el bootstrap y la prueba de signos den las cifras de los CSV
resultados/
  dificil/             números de 1 a 2^n: tiempos.csv, resumen, significancia, aciertos,
                       recursos.csv, ruido.csv, tablas .tex y gráficas
  facil/               números de 1 a 1000, lo mismo
requirements.txt       versiones mínimas
requirements-exactas.txt  las versiones exactas con que se midió (pip freeze)
```

Las pruebas siguen la estructura de los cuadernos de morral y subasta del curso.
Cada estrategia documenta el parámetro y el resultado de su función. El informe trae el
pseudocódigo de cada una y remite aquí para el código.

La entrada es una tupla de enteros positivos. `solucion` contiene las posiciones del primer lado en orden
creciente. Las exactas devuelven `None` si no hay partición exacta. Karmarkar-Karp devuelve siempre las posiciones
del lado que construyó, incluso cuando las sumas difieren: con ellas se mide su error relativo.

## Uso

Los comandos usan CPython 3.14.4, como en el experimento. Para Python 3.10 o 3.11 usa
`requirements.txt` en el paso de instalación.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-exactas.txt     # las mismas versiones del informe
.venv/bin/python -m pytest                            # las 354 pruebas
.venv/bin/python -m proyecto.experimento --analizar   # rehace estadística, tablas y gráficas desde los CSV
.venv/bin/python -m proyecto.recursos --analizar      # lo mismo para memoria y operaciones
.venv/bin/python -m proyecto.ruido --analizar         # y para las repeticiones
.venv/bin/python -m proyecto.lenguaje_c --analizar    # Python frente a C
```

El experimento completo, con la máquina libre (macOS, con el compilador `cc`):

```bash
./correr_experimento.sh --revisar    # solo comprueba corriente, carga y aplicaciones abiertas
./correr_experimento.sh              # comprueba, mide todo y deja resultados/condiciones.txt
```

Con `--analizar` se regeneran, desde los datos medidos, todas las tablas y figuras del informe. Para volver a
medir (los tiempos absolutos serán los de la máquina en que se corra):

```bash
.venv/bin/python -m proyecto.experimento               # mide las dos familias y lo analiza todo
.venv/bin/python -m proyecto.recursos                  # memoria y operaciones, en paralelo (unos 30 min)
.venv/bin/python -m proyecto.ruido                     # repeticiones; con la máquina sin otra carga
.venv/bin/python -m proyecto.experimento --familia facil   # una sola familia
```

Volver a medir **sobrescribe** `resultados/dificil` y `resultados/facil`. Para una medición a medida
sin tocar los datos del informe, `proyecto.medir` escribe por defecto en `resultados/a-medida/`, que
git ignora:

```bash
.venv/bin/python -m proyecto.medir --tamanos 8 12 16 --maximo '2^n' --tope "fuerza bruta=16" --por-tamano 50
```

La suma de los tiempos medidos del experimento principal es de 4,6 minutos (3,5 en difícil y 1,1 en
fácil), casi toda la duración de la corrida del 4-dic, que se hizo sin suspensiones ni otras
aplicaciones abiertas (`resultados/condiciones.txt`). Cada instancia se regenera sola desde la semilla que
guarda su fila del CSV:

```bash
.venv/bin/python -c "from proyecto.instancias import instancia_desde_semilla as d; from proyecto.medir import generador_con_maximo as g; print(d(g('2^n'), 6, 511616025))"
```

## Medir en otras condiciones

El experimento principal se puede repetir en otra situación sin tocar los datos del informe. Cada
escenario queda en `resultados/escenarios/<nombre>/`, con la misma estructura que `resultados/`:

```bash
./correr_experimento.sh --escenario con-carga   # este Mac con aplicaciones abiertas; registra condiciones.txt
```

Para Google Colab, sube `colab/medir_en_colab.ipynb` y, cuando lo pida, el ZIP de la entrega. El
cuaderno corre las pruebas, mide en `resultados/escenarios/colab/` y descarga `escenario-colab.zip`,
que se descomprime en `resultados/escenarios/`. Después, para compararlos con la corrida oficial
(sin volver a medir; las instancias son las mismas porque salen de las mismas semillas):

```bash
.venv/bin/python -m proyecto.escenarios
```

Comprueba que cada escenario tenga las mismas instancias y las mismas respuestas que la corrida
oficial y escribe en `resultados/escenarios/` `comparacion.csv` (por escenario, familia, n y
estrategia: medianas de cada corrida y su diferencia relativa, cociente por instancia
escenario/oficial con un intervalo del 95 % y sus cuartiles, prueba de signos pareada, porcentaje
de instancias más lentas y coeficiente de variación de cada corrida), `tabla_escenarios.tex`,
`tabla_intervalos_<nombre>.tex`, `tabla_maquinas.tex` y `graficas/escenarios.pdf`.

## Repetir la medición en las mismas condiciones

Para saber cuánto cambian los tiempos de una corrida a otra, el experimento principal se repite con
la máquina igual de libre que el 4-dic (reiniciada, conectada, sin bajo consumo, solo la app de
Claude abierta y sin sesiones trabajando). El script exige esas condiciones y, si una falla, no
mide. La repetición queda en `resultados/repeticiones/<etiqueta>/` con su propio `condiciones.txt`;
`resultados/dificil` y `resultados/facil` no se tocan. Tarda unos 5 minutos y al terminar compara
las dos corridas:

```bash
./correr_experimento.sh --repeticion segunda
```

La comparación (la misma de los escenarios, con rótulos de repetición) queda en
`resultados/repeticiones/`. Se puede rehacer sin medir con
`.venv/bin/python -m proyecto.escenarios --repeticiones`.

## Para añadir una estrategia

1. Su módulo en `proyecto/estrategias/`, con `resolver(instancia)` que retorne `(valor, solucion)`.
2. Una línea en `estrategias/__init__.py` con su complejidad (`tiempo`, `espacio`) y, si es
   exponencial, un `n_max`. Para una estrategia aproximada, usa `exacta=False`.
3. Las pruebas la toman solas: casos diseñados, cruzados y aleatorios contra la fuerza bruta.
4. Para los experimentos complementarios: cómo contar su operación básica en
   `recursos.contar_operaciones` y su función de complejidad en `contraste.formula`.
