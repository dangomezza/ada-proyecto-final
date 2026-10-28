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

1. **La compañera de proyecto canceló la materia. ¿Puedo hacer el proyecto solo, o debo unirme a otra pareja?
   Si lo hago solo, ¿cambia el alcance (siguen siendo mínimo cuatro estrategias)?** ¿Cómo actualizo el registro
   de Moodle?
2. **El problema:** llevarle una o dos propuestas. ¿Cuándo y cómo se aprueba (clase o correo)? ¿Puede ser uno de la
   Lista 4, o tiene que ser distinto de los vistos (morral, subasta)?
3. **Entregable:** ¿hay enunciado o rúbrica en Moodle? ¿Qué se entrega (repositorio o notebook más el informe), en
   qué formato va el informe, por dónde y con qué fecha límite antes de la sustentación?
4. **Sustentación:** ¿qué día y franja dentro del 7 al 11 de diciembre, dónde, y qué se presenta en la media hora?
5. **Alcance técnico:** ¿memorización y tabulación cuentan como dos estrategias distintas? ¿La prueba de
   significancia estadística es obligatoria o bastan las estadísticas descriptivas y las gráficas?
