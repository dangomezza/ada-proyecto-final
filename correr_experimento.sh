#!/bin/zsh
# Corre el experimento completo con la máquina lo más libre posible (macOS).
#   ./correr_experimento.sh --revisar   solo comprueba las condiciones
#   ./correr_experimento.sh             comprueba, mide y analiza
#   ./correr_experimento.sh --forzar    mide aunque una condición falle
#   ./correr_experimento.sh --escenario con-carga
#        mide solo el experimento principal en otras condiciones (por ejemplo, con
#        aplicaciones abiertas), en resultados/escenarios/<nombre>/, sin tocar los
#        datos del informe. Registra las condiciones pero no exige la máquina libre.
#   ./correr_experimento.sh --repeticion segunda
#        repite el experimento principal en las MISMAS condiciones que el del informe
#        (las exige todas y, si una falla, no mide), en resultados/repeticiones/<etiqueta>/,
#        con su propio condiciones.txt. No toca resultados/dificil ni resultados/facil:
#        la corrida del informe sigue siendo la primera hasta comparar las dos con
#            .venv/bin/python -m proyecto.escenarios --repeticiones
#        Unos 5 minutos en la máquina del informe.
set -eu
cd "$(dirname "$0")"
MODO="${1:-}"
ESCENARIO=""
if [[ "$MODO" == "--escenario" ]]; then
  ESCENARIO="${2:?falta el nombre del escenario, p. ej. --escenario con-carga}"
fi
REPETICION=""
if [[ "$MODO" == "--repeticion" ]]; then
  REPETICION="${2:?falta la etiqueta, p. ej. --repeticion segunda}"
  if [[ ! "$REPETICION" =~ '^[A-Za-z0-9_-]+$' ]]; then
    print "La etiqueta solo puede llevar letras sin tilde, números, - y _: «$REPETICION» no sirve."
    exit 1
  fi
  if [[ -e "resultados/repeticiones/$REPETICION" ]]; then
    print "Ya existe resultados/repeticiones/$REPETICION: elige otra etiqueta, para no pisar esa corrida."
    exit 1
  fi
fi
PY=.venv/bin/python
FALLAS=0

falla() { print "  ✗ $1"; FALLAS=$((FALLAS + 1)); }
bien()  { print "  ✓ $1"; }

print "Condiciones de la máquina:"
if pmset -g batt | grep -q "AC Power"; then bien "conectada a la corriente"; else falla "está en batería: conéctala"; fi
if pmset -g | grep -Eq "lowpowermode +1"; then falla "modo de bajo consumo activo: apágalo"; else bien "sin modo de bajo consumo"; fi

# Aplicaciones que la comprobación admite abiertas: Finder, Terminal y Claude.
abiertas() { lsappinfo visibleProcessList | grep -o '"[^"]*"' | tr -d '"' | grep -vxE "Finder|Terminal|Claude" | paste -sd, - || true; }
ABIERTAS=$(abiertas)
if [[ -n "$ABIERTAS" ]]; then falla "cierra antes: $ABIERTAS"; else bien "sin otras aplicaciones abiertas"; fi

OCUPADOS=$(ps -Aceo pcpu=,comm= -r | awk '$1 > 10 && $2 !~ /^(ps|awk|WindowServer|kernel_task|Terminal|Claude)$/' | head -8)
if [[ -n "$OCUPADOS" ]]; then falla "hay procesos usando más del 10 % de un núcleo:"; print "$OCUPADOS"; else bien "ningún proceso pesado"; fi

if [[ "$MODO" == "--revisar" ]]; then exit $((FALLAS > 0)); fi
if [[ -n "$ESCENARIO" ]]; then
  DESTINO="resultados/escenarios/$ESCENARIO"
  mkdir -p "$DESTINO"
  INICIO=$(date "+%Y-%m-%d %H:%M:%S")
  {
    print "Escenario: $ESCENARIO"
    print "Inicio: $INICIO"
    print "Código: commit $(git rev-parse --short HEAD 2>/dev/null || print 'sin git')"
    print "Condiciones que fallaron al empezar: $FALLAS (en un escenario no se exigen)"
    print "Carga: $(uptime)"
    pmset -g batt | head -1
    pmset -g | grep lowpowermode || true
    print "Aplicaciones abiertas: $(lsappinfo visibleProcessList | grep -o '"[^"]*"' | tr -d '"' | paste -sd, -)"
    print "Procesos con más CPU:"
    ps -Aceo pcpu=,comm= -r | head -12
  } > "$DESTINO/condiciones.txt"
  caffeinate -dims -w $$ &
  $PY -m proyecto.experimento --carpeta "$DESTINO"
  {
    print "\nFin: $(date '+%Y-%m-%d %H:%M:%S')"
    print "Carga: $(uptime)"
    print "Aplicaciones abiertas: $(lsappinfo visibleProcessList | grep -o '"[^"]*"' | tr -d '"' | paste -sd, -)"
    print "Procesos con más CPU:"
    ps -Aceo pcpu=,comm= -r | head -12
    print "Sueños de la máquina desde el inicio (vacío = ninguno):"
    pmset -g log | awk -v i="$INICIO" 'substr($0, 1, 19) >= i' | grep -E "Entering Sleep|Wake from" || true
  } >> "$DESTINO/condiciones.txt"
  print "\nListo: $DESTINO (los datos del informe no se tocaron)"
  exit 0
fi
if (( FALLAS > 0 )) && [[ -n "$REPETICION" ]]; then
  print "\nNo se midió nada. La repetición exige las mismas condiciones que la corrida del informe:"
  print "corrige lo marcado con ✗ y vuelve a lanzarla."
  exit 1
fi
if (( FALLAS > 0 )) && [[ "$MODO" != "--forzar" ]]; then
  print "\nNo se midió nada. Corrige lo marcado con ✗ o usa --forzar."
  exit 1
fi

estado() {
  print "Carga: $(uptime)"
  pmset -g batt | head -1
  pmset -g | grep lowpowermode || true
  print "Aplicaciones abiertas (sin Finder, Terminal ni Claude): $(abiertas)"
  print "Procesos con más CPU:"
  ps -Aceo pcpu=,comm= -r | head -8
}
suenos() {
  print "Sueños de la máquina desde el inicio (vacío = ninguno):"
  pmset -g log | awk -v i="$1" 'substr($0, 1, 19) >= i' | grep -E "Entering Sleep|Wake from" || true
}

if [[ -n "$REPETICION" ]]; then
  DESTINO="resultados/repeticiones/$REPETICION"
  mkdir -p "$DESTINO"
  INICIO=$(date "+%Y-%m-%d %H:%M:%S")
  {
    print "Repetición: $REPETICION (misma medición que resultados/, en las mismas condiciones)"
    print "Inicio: $INICIO"
    print "Código: commit $(git rev-parse --short HEAD 2>/dev/null || print 'sin git')"
    git status --short -- proyecto c correr_experimento.sh 2>/dev/null || true
    print "Condiciones que fallaron al empezar: $FALLAS"
    estado
  } > "$DESTINO/condiciones.txt"
  caffeinate -dims -w $$ &
  $PY -m proyecto.experimento --carpeta "$DESTINO"
  { print "\nFin: $(date '+%Y-%m-%d %H:%M:%S')"; estado; suenos "$INICIO"; } >> "$DESTINO/condiciones.txt"
  $PY -m proyecto.escenarios --repeticiones
  print "\nListo: $DESTINO y la comparación en resultados/repeticiones/ (los datos del informe no se tocaron)"
  exit 0
fi

INICIO=$(date "+%Y-%m-%d %H:%M:%S")
RESPALDO=".respaldos/resultados-$(date +%Y-%m-%d_%H%M%S)"
REGISTRO=resultados/condiciones.txt
mkdir -p .respaldos
cp -R resultados "$RESPALDO"

{
  print "Inicio: $INICIO"
  print "Código: commit $(git rev-parse --short HEAD 2>/dev/null || print 'sin git')"
  git status --short -- proyecto c correr_experimento.sh 2>/dev/null || true
  print "Condiciones que fallaron al empezar: $FALLAS"
  estado
} > "$REGISTRO"

# Sin sueño de la máquina ni de la pantalla mientras dura.
caffeinate -dims -w $$ &

$PY -m pytest -q
$PY -m proyecto.experimento
$PY -m proyecto.ruido
$PY -m proyecto.lenguaje_c
# Memoria y operaciones no se cronometran ni dependen de la carga: recursos.csv se
# genera aparte (python -m proyecto.recursos). Aquí solo se une con los tiempos nuevos.
$PY -m proyecto.recursos --analizar
# Al final, porque varias figuras usan los resúmenes de recursos, ruido y C.
$PY -m proyecto.figuras_informe

{
  print "\nFin: $(date '+%Y-%m-%d %H:%M:%S')"
  estado
  suenos "$INICIO"
} >> "$REGISTRO"
print "\nListo. Las condiciones quedaron en $REGISTRO y lo anterior en $RESPALDO"
