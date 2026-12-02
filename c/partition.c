/*
 * Las cuatro estrategias del proyecto, en C, con los mismos pasos que en Python.
 * Las compila y las corre proyecto/lenguaje_c.py.
 *
 * Una línea por caso. Entrada: estrategia n a1 ... an
 *                     Salida:  tiempo_ms valor repeticiones
 * El reloj es el de macOS que usa time.perf_counter en Python.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAXIMO_N 128

static int64_t a[MAXIMO_N];
static int n;
static int orden[MAXIMO_N], lado_a[MAXIMO_N], en_lado;

static int64_t sumar(void) {
    int64_t total = 0;
    for (int i = 0; i < n; i++) total += a[i];
    return total;
}

static int fuerza_bruta(void) {
    int64_t total = sumar();
    int pos[MAXIMO_N];
    for (int k = 0; k <= n; k++) {
        for (int i = 0; i < k; i++) pos[i] = i;
        for (;;) {
            int64_t suma = 0;
            for (int i = 0; i < k; i++) suma += a[pos[i]];
            if (2 * suma == total) return 1;
            /* La siguiente combinación, en orden lexicográfico. */
            int i = k - 1;
            while (i >= 0 && pos[i] == n - k + i) i--;
            if (i < 0) break;
            pos[i]++;
            for (int j = i + 1; j < k; j++) pos[j] = pos[j - 1] + 1;
        }
    }
    return 0;
}

static int programacion_dinamica(void) {
    int64_t total = sumar();
    if (total % 2) return 0;
    int64_t objetivo = total / 2, ancho = objetivo + 1;
    uint8_t *tabla = calloc((size_t)(n + 1) * (size_t)ancho, 1);
    if (!tabla) { fprintf(stderr, "sin memoria\n"); exit(1); }
    tabla[0] = 1;
    for (int i = 1; i <= n; i++) {
        uint8_t *anterior = tabla + (size_t)(i - 1) * ancho, *actual = anterior + ancho;
        int64_t v = a[i - 1];
        for (int64_t s = 0; s <= objetivo; s++)
            actual[s] = anterior[s] || (v <= s && anterior[s - v]);
    }
    int valor = tabla[(size_t)n * ancho + objetivo];
    /* La reconstrucción también se mide, como en Python. */
    int64_t s = objetivo;
    en_lado = 0;
    if (valor)
        for (int i = n; i > 0; i--)
            if (!tabla[(size_t)(i - 1) * ancho + s]) { lado_a[en_lado++] = i - 1; s -= a[i - 1]; }
    free(tabla);
    return valor;
}

static int mayor_primero(const void *x, const void *y) {
    int i = *(const int *)x, j = *(const int *)y;
    if (a[i] != a[j]) return (a[i] < a[j]) - (a[i] > a[j]);
    return i - j;
}

static int menor_primero(const void *x, const void *y) {
    return *(const int *)x - *(const int *)y;
}

static int64_t valores[MAXIMO_N], restante[MAXIMO_N + 1], meta;

static void ordenar_posiciones(void) {
    for (int i = 0; i < n; i++) orden[i] = i;
    qsort(orden, n, sizeof(int), mayor_primero);
}

static int explorar(int k, int64_t suma) {
    if (suma == meta) return 1;
    if (k == n || suma + restante[k] < meta) return 0;
    if (suma + valores[k] <= meta) {
        lado_a[en_lado++] = k;
        if (explorar(k + 1, suma + valores[k])) return 1;
        en_lado--;
    }
    return explorar(k + 1, suma);
}

static int backtracking(void) {
    int64_t total = sumar();
    if (total % 2) return 0;
    if (n == 0) return 1;
    meta = total / 2;
    ordenar_posiciones();
    for (int k = 0; k < n; k++) valores[k] = a[orden[k]];
    restante[n] = 0;
    for (int k = n - 1; k >= 0; k--) restante[k] = restante[k + 1] + valores[k];
    if (valores[0] > meta) return 0;
    en_lado = 1;
    lado_a[0] = 0;
    if (!explorar(1, valores[0])) return 0;
    for (int i = 0; i < en_lado; i++) lado_a[i] = orden[lado_a[i]];
    qsort(lado_a, en_lado, sizeof(int), menor_primero);
    return 1;
}

static int voraz_lpt(void) {
    int64_t primero = 0, segundo = 0;
    ordenar_posiciones();
    en_lado = 0;
    for (int i = 0; i < n; i++) {
        if (primero <= segundo) { lado_a[en_lado++] = orden[i]; primero += a[orden[i]]; }
        else segundo += a[orden[i]];
    }
    qsort(lado_a, en_lado, sizeof(int), menor_primero);
    return primero == segundo;
}

static int (*const ESTRATEGIA[])(void) = {fuerza_bruta, programacion_dinamica, backtracking, voraz_lpt};

static uint64_t ahora(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW); }

/* El reloj avanza cada 41,67 ns. Una llamada corta se repite, duplicando las
 * veces, hasta durar al menos esto, y se reporta el promedio (como timeit). */
#define MINIMO_NS 20000

int main(void) {
    int estrategia;
    while (scanf("%d %d", &estrategia, &n) == 2) {
        if (n > MAXIMO_N || estrategia < 0 || estrategia > 3) return 2;
        for (int i = 0; i < n; i++)
            if (scanf("%lld", (long long *)&a[i]) != 1) return 2;
        volatile int valor = 0;
        uint64_t duracion = 0;
        long repeticiones = 1;
        for (;; repeticiones *= 2) {
            uint64_t inicio = ahora();
            for (long r = 0; r < repeticiones; r++) valor = ESTRATEGIA[estrategia]();
            duracion = ahora() - inicio;
            if (duracion >= MINIMO_NS) break;
        }
        printf("%.9f %d %ld\n", (double)duracion / repeticiones / 1e6, valor, repeticiones);
    }
    return 0;
}
