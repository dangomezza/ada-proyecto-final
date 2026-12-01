"""
Estrategia 2: programación dinámica con TABULACIÓN (suma de subconjuntos con
objetivo S/2).

Idea:
Partir los números en dos lados de igual suma es lo mismo que encontrar un
subconjunto que sume exactamente la mitad del total, S/2: el resto suma la
otra mitad. Si S es impar no hay mitad entera y la respuesta es no.

La tabla: alcanza[i][s] responde «¿con los primeros i números se puede sumar
exactamente s?», para i de 0 a n y s de 0 a S/2.

- Caso base (fila 0, sin números): solo se puede sumar 0 (el subconjunto
  vacío). alcanza[0][0] es True y el resto de la fila es False.
- Recurrencia (fila i, el número a = instancia[i-1]): todo subconjunto de los
  primeros i números contiene a ese número o no lo contiene.
    · Si no lo usa, la suma s tenía que salir con los i-1 anteriores:
      alcanza[i-1][s].
    · Si lo usa (y a <= s), los anteriores tienen que poner lo que falta, s - a:
      alcanza[i-1][s - a].
  alcanza[i][s] = alcanza[i-1][s] or (a <= s and alcanza[i-1][s - a]).
- Orden de llenado: fila por fila, de arriba abajo. Cada casilla solo mira la
  fila anterior, que ya está completa cuando se llena la actual.
- Respuesta: alcanza[n][S/2].
- Reconstrucción: desde (n, S/2) hacia arriba. Si alcanza[i-1][s] ya era True,
  el número i no hace falta y se sube sin él; si no, la casilla solo pudo
  salir de usarlo: va al primer lado y se resta de s.

Complejidad del código de abajo (S = suma total, n = cuántos números):
- Tiempo: O(n·S). Se llenan (n + 1)·(S/2 + 1) casillas y cada una cuesta O(1);
  la reconstrucción sube n filas. Es PSEUDOPOLINOMIAL: depende del valor de S,
  no solo de n. Con números de b bits, S crece como n·2^b, así que con números
  grandes la tabla también explota. No contradice que Partition sea NP-completo.
- Espacio: O(n·S). Se guarda la tabla completa porque la reconstrucción
  necesita todas las filas (con una sola fila bastaría para el sí/no, pero no
  se podría decir qué números van a cada lado).
"""


def resolver(instancia):
    """
    Decide Partition con programación dinámica (tabulación).

    Parámetros:
    instancia (tuple[int]): los números (ver proyecto/problema.py).

    Precondiciones:
    - todos los números son enteros positivos.

    Retorna:
    tuple: (True, posiciones del primer lado, en orden creciente) si existe
           la partición; (False, None) si no existe.
    """
    total = sum(instancia)
    if total % 2 == 1:
        return False, None          # sin mitad entera no hay partición
    objetivo = total // 2
    n = len(instancia)

    # Fila 0: sin números solo se alcanza la suma 0.
    alcanza = [[False] * (objetivo + 1) for _ in range(n + 1)]
    alcanza[0][0] = True

    # Llenado fila por fila: la fila i solo lee la fila i-1.
    for i in range(1, n + 1):
        a = instancia[i - 1]
        anterior, actual = alcanza[i - 1], alcanza[i]
        for s in range(objetivo + 1):
            actual[s] = anterior[s] or (a <= s and anterior[s - a])

    if not alcanza[n][objetivo]:
        return False, None

    # Reconstrucción: de la última fila a la primera.
    primer_lado = []
    s = objetivo
    for i in range(n, 0, -1):
        if not alcanza[i - 1][s]:          # sin el número i no se llegaba: se usó
            primer_lado.append(i - 1)
            s -= instancia[i - 1]
    return True, tuple(reversed(primer_lado))
