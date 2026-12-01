# Requisitos del proyecto final

Reunidos el 28-oct-2026 de las grabaciones de clase, el programa del curso y lo
registrado en Moodle. Cada requisito lleva su fuente: fecha de la clase y minuto
(h:mm:ss) de la grabación, o el documento.

No hay enunciado ni rúbrica escritos del proyecto (en los archivos del curso no
aparece ninguno); todo lo de abajo lo dijo Aponte en clase.

## Confirmado

### Qué se hace

| # | Requisito | Fuente |
|---|---|---|
| 1 | **Un solo problema**, escogido por cada pareja, resuelto con **todas las estrategias vistas que sean aplicables** (calculaba unas 5 o 6). | Clase 9-oct, 1:33:51–1:34:21 |
| 2 | **Mínimo cuatro algoritmos.** Se pueden incluir voraces, de aproximación y probabilísticos (Monte Carlo, Las Vegas). | Clase 16-oct, 1:37:15–1:37:45 y 1:43:35–1:44:00 |
| 3 | El problema **se acuerda con él** («lo discute con su compañero y conmigo y nos ponemos de acuerdo»). Tres decisiones, en orden: con quién, qué problema, qué algoritmos. | Clase 16-oct, 1:43:09–1:44:03 |
| 4 | **Pruebas unitarias** para comprobar que cada implementación está bien. | Clase 16-oct, 1:37:49–1:37:57 |
| 5 | Las implementaciones y las pruebas automatizadas siguen el notebook del morral («vamos a hacer esta parte que está acá», «pruebas automatizadas como están acá»). | Clase 16-oct, 1:37:04–1:37:15 y 1:38:30 |
| 6 | **Comparación analítica:** calcular la complejidad de cada solución (cuadrática, cúbica, exponencial…). | Clase 9-oct, 1:34:25–1:34:46 |
| 7 | **Comparación experimental:** correr todas las soluciones con muchas entradas y medir cuánto tarda cada una. **Es «lo más importante del proyecto».** | Clase 9-oct, 1:34:47–1:35:07; clase 16-oct, 1:38:16–1:38:23 |
| 8 | **Instancias aleatorias generadas automáticamente**, miles: «1000, 2000, 3000, 5000, 10.000, las que dé la máquina», con el ejemplo de 20.000. Automatizar la generación y la medición. | Clase 16-oct, 1:39:15–1:40:27 y 1:41:08–1:41:13 |
| 9 | **Estadística de los tiempos:** medianas, máximos, mínimos, desviación estándar y diagramas de bigotes (cajas). | Clase 16-oct, 1:40:35–1:40:58 |
| 10 | Ver si la diferencia teórica (su ejemplo: n·2ⁿ de fuerza bruta frente a 2ⁿ de backtracking) **se nota en la práctica y si es estadísticamente significativa**; «no vamos a conformarnos» con la O grande. | Clase 16-oct, 1:41:36–1:42:42 |
| 11 | **Informe** con todas las gráficas y las conclusiones del análisis estadístico. Puede ir dentro del notebook o donde se quiera. | Clase 16-oct, 1:41:20–1:41:31 y 1:44:51–1:45:00 |
| 12 | **Formato libre:** notebook (Colab) o repositorio («donde quieran»; nombró GitLab y Bitbucket) corriendo en la máquina propia. «No es obligación que usen notebook». Avisó que Colab puede quedarse corto con los algoritmos pesados. | Clase 16-oct, 1:36:48–1:37:02, 1:38:46 y 1:46:29–1:47:04 |
| 13 | Python para la estadística y las gráficas (nombró matplotlib). | Clase 16-oct, 1:44:19–1:44:48 |
| 14 | **Opcional:** repetir el experimento en dos máquinas distintas, o en dos lenguajes (C, Java, Go, Rust frente a Python). | Clase 16-oct, 1:45:00–1:46:07 |

### Grupo, peso y fechas

| # | Requisito | Fuente |
|---|---|---|
| 15 | **En parejas, sin grupos de tres.** Con 29 inscritos dijo que alguien quedaría solo y lo tomó como algo normal: «es más rápido», «no se pierde tiempo en reuniones». | Clase 16-oct, 1:47:13–1:47:58 |
| 16 | La pareja se registró en Moodle el 16-oct, en la tarea «Conformación de grupos para proyecto (Parejas)». **La compañera registrada canceló la materia (28-oct)**: hay que actualizar ese registro. | Moodle, 16-oct; nota de voz de Dani, 28-oct |
| 17 | **Sustentación en la semana 16 (7 al 11 de diciembre), media hora por pareja**, en franjas que programa él; lugar por definir (no tiene oficina desde el terremoto). | Clase 16-oct, 1:50:09–1:50:14 y 1:51:25–1:51:54 |
| 18 | **La última semana de noviembre no hay actividades** del curso (encuentro de Ciencias de la Computación). El programa ponía sustentaciones en las semanas 15 (30-nov) y 16; él dejó solo la 16. | Clase 16-oct, 1:48:10–1:48:37; programa del curso |
| 19 | Peso: **25 % de la nota**. El programa lo describe como «un problema algorítmico no trivial». | Programa del curso (Syllabus 2026-2), Evaluación y Metodología |
| 20 | Entregas tardías: −20 % hasta un día, −40 % hasta dos, −100 % más de dos; menos de una hora no cuenta. Es la regla general del curso; no dijo si aplica igual al proyecto. | Programa del curso, Metodología |

### Lo que entra después y puede sumar estrategias

Según el programa, quedan por ver los algoritmos voraces (semana 11, desde el 3-nov) y «afrontando limitaciones
algorítmicas» (semanas 13 y 14: backtracking, ramificación y poda, aproximación; Levitin 12.1–12.4). Como el
proyecto pide todas las estrategias aplicables, un voraz o un aproximado puede entrar como estrategia no exacta.

## Falta preguntarle a Aponte

1. **Hacerlo solo: confirmado** (28-oct: hay compañeros que van solos). Queda preguntar si el alcance cambia
   (¿siguen siendo mínimo cuatro estrategias?) y cómo se actualiza el registro de Moodle.
2. **El problema:** llevarle una o dos propuestas. ¿Cuándo y cómo se aprueba (clase o correo)? ¿Puede ser uno de la
   Lista 4, o tiene que ser distinto de los vistos (morral, subasta)?
3. **Entregable:** ¿hay enunciado o rúbrica en Moodle? ¿Qué se entrega (repositorio o notebook más el informe), en
   qué formato va el informe, por dónde y con qué fecha límite antes de la sustentación?
4. **Sustentación:** ¿qué día y franja dentro del 7 al 11 de diciembre, dónde, y qué se presenta en la media hora?
5. **Alcance técnico:** ¿memorización y tabulación cuentan como dos estrategias distintas? ¿La prueba de
   significancia estadística es obligatoria o bastan las estadísticas descriptivas y las gráficas?

## Problema asignado (18-nov)

En el Moodle, sección «PROYECTO FINAL», Aponte publicó la «Asignación de problemas» (copia en esta carpeta). A Daniel
Felipe Gómez Zapata, solo, le tocó **Partition**, con estrategias aplicables: **exhaustiva, backtracking y programación
dinámica**. Partition: dado un multiconjunto de enteros positivos, ¿se puede partir en dos subconjuntos de igual suma?
Es NP-completo, pero tiene programación dinámica pseudopolinomial (la de suma de subconjuntos, con objetivo S/2), la misma
familia del morral y de la subasta. El documento no trae rúbrica ni fechas: lo demás sigue siendo lo de arriba.

## Correo de Aponte del 15-nov (Dani lo vio el 18-nov)

Asunto «[ADA] Proyecto Final - asignación de problemas», enviado con copia oculta. Adjuntos: «Problemas NP-Completos.pdf»
(copia en esta carpeta: un párrafo y un ejemplo por problema) y el documento de la asignación. Lo que deja resuelto:

- **El problema, tal como lo plantea:** «Determinar si un multiconjunto de enteros positivos A = {a1, …, an} se puede
  dividir en dos subconjuntos con sumas exactas e iguales». Es la **versión de decisión** (sí/no). Sus ejemplos:
  {1, 2, 3, 4} → sí ({1, 4} y {2, 3}, suma 5); {1, 2, 5} → no (cada parte tendría que sumar 4 y el 5 se pasa).
  Multiconjunto: puede haber valores repetidos.
- **Al menos 4 estrategias algorítmicas** (lo confirma por escrito). La asignación da 3 para Partition y las llama
  «algunas estrategias que se pueden aplicar»: **falta escoger una cuarta.**
- **Medir tiempos de ejecución en milisegundos** y comparar desempeños.
- **Primer paso, «por ahora»:** escoger las estrategias, implementarlas y crear un conjunto de **pruebas unitarias**.

Sigue sin responder (lo preguntó Dani por correo el 18-nov, 11:11): rúbrica, qué se entrega exactamente, por dónde y
para cuándo; fecha y franja de la sustentación.

## Respuesta de Aponte (correo del 19-nov, 11:01)

- No había publicado la lista de problemas; la publicó a raíz del correo de Dani. Es el mismo documento de arriba.
- **Todavía no hay documento formal de requisitos.** Espera dejarlo el **viernes 20-nov**: qué se debe hacer y entregar.
- Lo que dijo en la clase del 18-nov: comparar **al menos 4 algoritmos** por tiempo de ejecución, y **uno de ellos debe
  ser el de fuerza bruta** (la exhaustiva de Partition).
- En la clase del 20-nov: **tres formas de medir tiempos de ejecución en Python**. Revisar `proyecto/medir.py`
  contra lo que enseñe.
- **Clase del 20-nov:** Aponte dijo que se puede agregar un **algoritmo de aproximación**. Para Partition, la candidata
  natural es la voraz «el mayor que queda va al lado con menos suma» (LPT con dos máquinas): no siempre acierta, pero la
  suma del lado más pesado nunca pasa de 7/6 del óptimo. Puede ser la cuarta estrategia, junto a fuerza bruta,
  backtracking y programación dinámica.

## Ideas para ir más allá de la clase (23-nov)

Dani quiere que el documento muestre que no se quedó solo con lo de clase. Por orden de peso:

1. **Karmarkar-Karp (1982), el «método de diferencias»**: la heurística clásica para Partition. Toma los dos números
   más grandes, los reemplaza por su diferencia y repite. En la práctica deja diferencias mucho menores que LPT. Sirve
   de quinta estrategia o de comparación contra el voraz LPT. Es lo que más suma: es del problema, no de contexto.
2. **Brian Hayes, «The Easiest Hard Problem» (American Scientist, 2002)**: artículo de divulgación sobre Partition.
   Explica por qué es NP-completo y aun así casi siempre fácil, y la transición de fase (Mertens): las instancias
   difíciles aparecen cuando los números tienen muchos bits comparados con cuántos son. Da para un párrafo de discusión
   y para elegir instancias de prueba que sí cuesten.
3. **pequalnp.com** (vista el 23-nov): un grupo de agentes de IA intentando, en vivo, resolver P vs NP con pruebas
   verificadas en Lean; veredicto abierto. Solo vale como una frase en la introducción («el problema sigue abierto; hay
   hasta intentos en curso con IA»), citando primero algo sólido (el premio del Milenio del Clay Institute). No es una
   fuente académica: no apoyar nada técnico en ella.

Antes de citar 1 y 2, verificar la referencia exacta.

## Recomendaciones de Aponte para los notebooks (correo del 25-nov, 8:03)

Venían con las notas de los parciales. Las escribió para los notebooks de la subasta, y dice que muchas aplican al
proyecto final. Cada una va con lo que significa para Partition:

1. **El enunciado claro antes de diseñar:** entradas, salida esperada, restricciones y objetivo. En la subasta, un
   oferente podía no recibir acciones y no hacía falta venderlas todas.
   *Partition:* la entrada es un multiconjunto de enteros positivos (puede tener repetidos y puede venir vacío); la
   salida, sí o no y, si es sí, las dos partes. Restricción: **todo** elemento va a una de las dos partes.
2. **Explicar cada algoritmo antes del código:** qué se decide en cada paso, cómo se arma la solución y por qué el
   método da el resultado correcto. Según la estrategia, la poda, los casos base, la recurrencia o el orden de llenado
   de la tabla.
3. **El código debe ser la estrategia anunciada.** Si la sección dice tabulación, el código llena una tabla en un orden
   que respete las dependencias; si dice memoización, guarda y reutiliza los subproblemas. Ejemplos, títulos y código
   tienen que describir el mismo método.
4. **Analizar el tiempo y el espacio del código que se entrega**, no del algoritmo en abstracto.
5. **Contrato de salida uniforme y completo:** todas las funciones devuelven lo mismo y en el mismo orden. Así las
   pruebas automáticas y la medición de tiempos corren igual sobre todas.
   *Partition:* por ejemplo `(es_posible, parte_a, parte_b)`, con las partes vacías o `None` cuando no se puede. La
   voraz LPT devuelve la mejor partición que encuentre, aunque no sea exacta, y la prueba lo trata aparte.
6. **Pruebas que puedan revelar errores:** entradas vacías, casos límite y situaciones en que una interpretación
   equivocada dé otra respuesta. Aponte cita a Dijkstra: las pruebas muestran la presencia de errores, nunca su
   ausencia. Su ejemplo: 5 acciones y un solo oferente que puede comprar hasta 3 detecta si el algoritmo exige venderlas
   todas.
   *Partition, el equivalente:* {1, 1, 5}. Suma 7, impar, así que la respuesta es no. Un algoritmo que busque «dos
   subconjuntos disjuntos con la misma suma» sin exigir usar todos responde sí ({1} y {1}). Otros: lista vacía (sí: dos
   partes vacías), un solo número (no), todos iguales en cantidad par o impar, y una suma par que aun así no se puede
   partir ({2, 2, 6}: suma 10, nadie llega a 5).

## Marco teórico para el informe (diapositivas de la sección 6 del Moodle, vistas el 26-nov)

Fuentes: «10 Problemas P, NP y NPC» y «11 Algoritmia vs complejidad computacional» (Aponte), en `03 Recursos/`.
Lo que sirve para justificar por qué Partition es difícil:

1. **Partition es de decisión.** La teoría se restringe a problemas cuya respuesta es sí o no (diap. 9 de la 10).
   Partition ya lo es: «¿se puede dividir en dos partes de igual suma?». Las dos partes que devuelve el contrato
   `(es_posible, parte_a, parte_b)` son el **certificado**.
2. **Está en NP porque el verificador es polinomial.** NP = problemas cuya respuesta «sí» se comprueba en tiempo
   polinomial con un certificado (diap. 32 y 44). El `verificador` del proyecto hace eso: revisa que las partes usen
   todos los elementos una vez y que las sumas coincidan, en O(n). Es la prueba de que Partition está en NP.
3. **Es NP-completo.** Aponte lo pone por nombre en la diapositiva 40 entre los que se demostraron NP-completos a
   partir de SAT (Cook, 1971), y Karp lo incluyó en sus 21 problemas de 1972 (diap. 13 de la 11). La cadena de
   reducciones de la diapositiva 20 de la 11 pasa por `3-SAT ≤p SUBSET SUM ≤p 0/1 KNAPSACK`; Partition es el caso de
   SUBSET SUM con objetivo igual a la mitad de la suma.
4. **Consecuencia para el informe.** No se conoce algoritmo polinomial; si existiera, P = NP (diap. 38). Por eso:
   - la fuerza bruta es O(2ⁿ·n) y explota;
   - la programación dinámica es O(n·S), **pseudopolinomial**: depende del valor de la suma S, no solo de n, así que
     no contradice nada;
   - la voraz LPT es rápida pero puede fallar: es un algoritmo aproximado, la técnica que la diapositiva 6 de la 11
     recomienda «para problemas en NP-Hard».
5. **Frase de Aponte que conviene usar** (diap. 42 de la 10): ante un problema NP-completo no hay que buscar un
   algoritmo polinomial general, sino enfoques que alivien la intratabilidad. Ese es justamente el sentido de comparar
   las estrategias.
