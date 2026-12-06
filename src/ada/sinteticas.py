"""Generadores de instancias sintéticas para la validación experimental.

Todas las funciones devuelven un caso en el mismo formato JSON de la profesora (un diccionario que
leer_instancia acepta tal cual), así los experimentos usan el mismo lector que el programa principal.

Reproducibilidad: las funciones al azar reciben una `semilla` y usan su propio random.Random(semilla),
así que la misma semilla da exactamente la misma instancia, en cualquier máquina y en cualquier orden
de llamada. Las familias especiales (peor caso, familias adversas) no tienen azar.

Familias:
    cadena(n, B, semilla)                     Parte 1: flujo en serie (DP de mochila)
    capas(n, ancho, semilla)                  Variante 3: grafo acíclico por capas (con cruces)
    ramas(n, k, semilla)                      Variante 3: inicio -> k ramas sin cruce -> fin (DP por ramas)
    cadena_con_cobertura(n, r, semilla, B_conjunto)
                                              Variante 2: cadena + cobertura con costos y presupuesto
                                              conjunto (por defecto sin presupuesto_aceleracion_B)
    cobertura_al_azar(n, r, semilla)          Parte 2 y variante 1: coberturas factibles al azar
    peor_caso_voraz(n, r)                     Parte 2 y variante 1: el voraz hace min(n, r - r//2) vueltas
                                              revisando listas largas, como en T(n, r) = O(n·r·min(n, r));
                                              trabajo_voraz_peor_caso(n, r) da el conteo exacto
    familia_adversa_cardinal(m)               Parte 2: el voraz usa m - 1 interacciones y el óptimo 2
    familia_adversa_ponderada(k)              Variante 1: el voraz paga H(k) veces lo que paga el óptimo
"""

import random
from fractions import Fraction
from math import factorial


def _ids(n, prefijo="E"):
    ancho = max(2, len(str(n)))
    return [f"{prefijo}{k + 1:0{ancho}d}" for k in range(n)]


def _caso(descripcion, t, c, d, B, aristas, completas, r, costos_auditoria=None, B_conjunto=None, ids=None):
    """Arma el diccionario en el formato de la profesora. completas[j] son índices de categoría.

    Con B = None no se escribe presupuesto_aceleracion_B (caso solo de la variante 2; necesita B_conjunto).
    """
    if B is None and B_conjunto is None:
        raise ValueError("sin B hace falta B_conjunto")
    n = len(t)
    ids = ids or _ids(n)
    cats = _ids(r, "R")
    costos_auditoria = costos_auditoria if costos_auditoria is not None else [1] * n
    etapas = []
    for k in range(n):
        lista = [cats[x] for x in completas[k]]
        etapas.append(
            {
                "id": ids[k],
                "duracion_normal": t[k],
                "costo_aceleracion": c[k],
                "reduccion_tiempo_si_acelera": d[k],
                "riesgos_cubiertos_auditoria_completa": lista,
                "variaciones_auditoria": [{"id": "completa", "costo": costos_auditoria[k], "riesgos_cubiertos": lista}],
            }
        )
    parametros = {
        "numero_etapas": n,
        "presupuesto_aceleracion_B": B,
        "presupuesto_conjunto_aceleracion_y_auditoria": B if B_conjunto is None else B_conjunto,
        "numero_categorias_riesgo": r,
    }
    if B is None:
        del parametros["presupuesto_aceleracion_B"]
    return {
        "_descripcion": descripcion,
        "parametros": parametros,
        "flujo": [{"origen": ids[a], "destino": ids[b]} for a, b in aristas],
        "categorias_riesgo": [{"id": x, "categoria": x.lower(), "importancia": 1} for x in cats],
        "etapas": etapas,
    }


def _exigir(**condiciones):
    """ValueError claro si algún parámetro está fuera de rango: _exigir(**{"n >= 1": n >= 1})."""
    malas = [nombre for nombre, ok in condiciones.items() if not ok]
    if malas:
        raise ValueError("parámetros fuera de rango: se necesita " + ", ".join(malas))


def _en_serie(n):
    return [(k, k + 1) for k in range(n - 1)]


def _etapas_neutras(n):
    """Duraciones mínimas para casos que solo prueban la cobertura (la Parte 1 no importa ahí)."""
    return [1] * n, [1] * n, [0] * n


# ---------------------------------------------------------------- Parte 1 y variante 3


def cadena(n, B, semilla, t_max=50, c_max=20, r=1):
    """Cadena de n etapas con t_i en [1, t_max], c_i en [1, c_max] y d_i en [0, t_i]. Presupuesto B.

    Para estudiar el efecto de los bits de B (e2) se sube c_max junto con B, así la cantidad de etapas
    que caben en el presupuesto no cambia y solo crece el valor numérico.
    """
    _exigir(**{"n >= 1": n >= 1, "r >= 1": r >= 1, "B >= 0": B >= 0, "t_max >= 1": t_max >= 1,
               "c_max >= 1": c_max >= 1})
    rng = random.Random(semilla)
    t = [rng.randint(1, t_max) for _ in range(n)]
    c = [rng.randint(1, c_max) for _ in range(n)]
    d = [rng.randint(0, ti) for ti in t]
    completas = [[rng.randrange(r)] for _ in range(n)]
    for k in range(min(r, n)):  # que toda categoría la cubra alguien
        completas[k] = [k]
    for k in range(n, r):  # si hay más categorías que etapas, las que sobran se reparten en ronda
        completas[k % n].append(k)
    return _caso(f"cadena n={n}, B={B}, semilla={semilla}", t, c, d, B, _en_serie(n), completas, r)


def capas(n, ancho, semilla, densidad=0.5, B=None, t_max=50, c_max=20):
    """Grafo acíclico por capas: n etapas en capas de `ancho`; cada etapa tiene al menos un predecesor
    en la capa anterior (salvo la primera capa) y las demás aristas entre capas vecinas salen con
    probabilidad `densidad`. Por defecto B es la mitad de la suma de los costos.
    """
    _exigir(**{"n >= 1": n >= 1, "ancho >= 1": ancho >= 1, "0 <= densidad <= 1": 0 <= densidad <= 1,
               "B >= 0": B is None or B >= 0, "t_max >= 1": t_max >= 1, "c_max >= 1": c_max >= 1})
    rng = random.Random(semilla)
    t = [rng.randint(1, t_max) for _ in range(n)]
    c = [rng.randint(1, c_max) for _ in range(n)]
    d = [rng.randint(0, ti) for ti in t]
    niveles = [list(range(i, min(i + ancho, n))) for i in range(0, n, ancho)]
    aristas = []
    for anterior, actual in zip(niveles, niveles[1:]):
        for v in actual:
            obligatorio = rng.choice(anterior)
            for u in anterior:
                if u == obligatorio or rng.random() < densidad:
                    aristas.append((u, v))
    B = sum(c) // 2 if B is None else B
    return _caso(f"capas n={n}, ancho={ancho}, densidad={densidad}, semilla={semilla}",
                 t, c, d, B, aristas, [[0]] * n, 1)


def ramas(n, k, semilla, B=None, t_max=50, c_max=20):
    """Variante 3 sin cruces: una etapa de inicio, k ramas en paralelo (cadenas sin aristas entre sí)
    y una etapa de fin; las n - 2 etapas del medio se reparten casi igual entre las ramas.
    Es la forma que reconoce dag.ramas_sin_cruce y que resuelve la DP por ramas.
    Por defecto B es la mitad de la suma de los costos.
    """
    _exigir(**{"k >= 1": k >= 1, "n >= k + 2 (inicio, fin y al menos una etapa por rama)": n >= k + 2,
               "B >= 0": B is None or B >= 0, "t_max >= 1": t_max >= 1, "c_max >= 1": c_max >= 1})
    rng = random.Random(semilla)
    t = [rng.randint(1, t_max) for _ in range(n)]
    c = [rng.randint(1, c_max) for _ in range(n)]
    d = [rng.randint(0, ti) for ti in t]
    medio = list(range(1, n - 1))
    tramos = [medio[i::k] for i in range(k)]
    tramos = [sorted(x) for x in tramos]  # cada rama: etapas consecutivas en su propio orden
    aristas = []
    for rama in tramos:
        camino = [0] + rama + [n - 1]
        aristas.extend(zip(camino, camino[1:]))
    B = sum(c) // 2 if B is None else B
    return _caso(f"ramas sin cruce n={n}, k={k}, semilla={semilla}", t, c, d, B, aristas, [[0]] * n, 1)


# ---------------------------------------------------------------- Parte 2 y variante 1


def cobertura_al_azar(n, r, semilla, d=None, costo_max=20):
    """n candidatos sobre r categorías; cada uno cubre entre 1 y d categorías al azar (por defecto
    d = max(1, r // 4)) y cuesta entre 1 y costo_max. Siempre es factible: cada categoría que nadie
    cubre se le agrega a un candidato al azar que todavía tenga menos de d (o a cualquiera si no hay).
    """
    _exigir(**{"n >= 1": n >= 1, "r >= 1": r >= 1, "costo_max >= 1": costo_max >= 1, "d >= 1": d is None or d >= 1})
    rng = random.Random(semilla)
    d = d or max(1, r // 4)
    completas, costos = _cobertura(rng, n, r, d, costo_max)
    t, c, dd = _etapas_neutras(n)
    return _caso(f"cobertura al azar n={n}, r={r}, d={d}, semilla={semilla}",
                 t, c, dd, 0, _en_serie(n), completas, r, costos_auditoria=costos)


def _cobertura(rng, n, r, d, costo_max):
    """Listas de categorías (factibles, de tamaño 1..d salvo relleno) y costos de auditoría."""
    completas = [rng.sample(range(r), rng.randint(1, min(d, r))) for _ in range(n)]
    cubiertas = set().union(*map(set, completas))
    for k in range(r):
        if k not in cubiertas:
            con_espacio = [j for j in range(n) if len(completas[j]) < d]
            completas[rng.choice(con_espacio) if con_espacio else rng.randrange(n)].append(k)
    completas = [sorted(set(S)) for S in completas]
    costos = [rng.randint(1, costo_max) for _ in range(n)]
    return completas, costos


def cadena_con_cobertura(n, r, semilla, B_conjunto, B=None, d=None, costo_max=20, t_max=50, c_max=20):
    """Variante 2: cadena con datos de aceleración al azar y cobertura factible con costos a_j.

    Por defecto no trae presupuesto_aceleracion_B (B = None): el caso es solo de la variante 2 y el
    presupuesto de aceleración sale de B_conjunto menos lo que cueste la auditoría.
    """
    _exigir(**{"n >= 1": n >= 1, "r >= 1": r >= 1, "B_conjunto >= 0": B_conjunto >= 0,
               "B >= 0": B is None or B >= 0, "costo_max >= 1": costo_max >= 1, "d >= 1": d is None or d >= 1,
               "t_max >= 1": t_max >= 1, "c_max >= 1": c_max >= 1})
    rng = random.Random(semilla)
    t = [rng.randint(1, t_max) for _ in range(n)]
    c = [rng.randint(1, c_max) for _ in range(n)]
    dd = [rng.randint(0, ti) for ti in t]
    d = d or max(1, r // 4)
    completas, costos = _cobertura(rng, n, r, d, costo_max)
    return _caso(f"cadena con cobertura n={n}, r={r}, B_conjunto={B_conjunto}, semilla={semilla}",
                 t, c, dd, B, _en_serie(n), completas, r, costos_auditoria=costos, B_conjunto=B_conjunto)


def peor_caso_voraz(n, r):
    """Peor caso del voraz (de cardinalidad, y del ponderado con costos iguales).

    Las primeras h = r // 2 categorías forman un bloque común C que contienen TODOS los candidatos.
    Las otras u = r - h categorías se reparten en m = min(n, u) bloques propios casi iguales; el
    candidato j < m cubre C ∪ bloque_j y los demás cubren solo C.

    El voraz elige primero un candidato con bloque propio (cubre C y su bloque); desde ahí a todos les
    queda solo su bloque propio, así que hace m = min(n, r - r//2) vueltas y en cada una revisa n listas
    de tamaño >= h. Trabajo total del ciclo interno ~ m · n · r/2, que es Θ(n · r · min(n, r)).
    El conteo exacto, por partes, lo da trabajo_voraz_peor_caso(n, r).
    """
    if n < 1 or r < 1:
        raise ValueError("se necesita n >= 1 y r >= 1")
    h = r // 2
    comun = list(range(h))
    propias = list(range(h, r))
    m = min(n, len(propias))
    bloques = [propias[k::m] for k in range(m)]  # reparto casi igual
    completas = [comun + bloques[j] if j < m else list(comun) for j in range(n)]
    t, c, d = _etapas_neutras(n)
    return _caso(f"peor caso del voraz n={n}, r={r} (bloque común {h}, {m} bloques propios)",
                 t, c, d, 0, _en_serie(n), completas, r, costos_auditoria=[1] * n)


def trabajo_voraz_peor_caso(n, r):
    """Cuántas veces el voraz recorre una categoría de alguna lista en peor_caso_voraz(n, r), por partes.

    - factibilidad: el chequeo previo recorre todas las listas una vez: suma de |S_j|.
    - revision: en la vuelta v (v = 0..m-1) se revisan las listas de los candidatos no elegidos. Como
      todos empatan y gana el primero, los elegidos son 0, 1, ..., m-1 y en la vuelta v quedan v..n-1.
    - marcado: después de elegir, se recorre la lista del elegido para marcar sus categorías.
    El total es la cantidad exacta que se puede comparar con un contador puesto en el código.
    """
    caso = peor_caso_voraz(n, r)
    tamanos = [len(e["riesgos_cubiertos_auditoria_completa"]) for e in caso["etapas"]]
    m = min(n, r - r // 2)
    partes = {
        "factibilidad": sum(tamanos),
        "revision": sum(sum(tamanos[v:]) for v in range(m)),
        "marcado": sum(tamanos[:m]),
    }
    partes["total"] = sum(partes.values())
    partes["vueltas"] = m
    return partes


def familia_adversa_cardinal(m):
    """Familia clásica donde el voraz de cardinalidad usa m - 1 interacciones y el óptimo solo 2 (m >= 3).

    Hay dos filas de 2^m - 2 categorías (una por columna). Dos candidatos cubren cada uno una fila
    completa: el óptimo es 2. Además hay m - 1 bloques que cubren, en las dos filas a la vez, grupos de
    2^(m-1), ..., 4, 2 columnas. Cuando en cada fila quedan 2^(i+1) - 2 columnas, el bloque de 2^i
    columnas cubre 2 · 2^i = 2^(i+1) categorías nuevas y una fila solo 2^(i+1) - 2, así que el voraz
    siempre prefiere el bloque: termina con los m - 1 bloques. Razón (m - 1) / 2 ≈ log2(r) / 2.
    """
    if m < 3:
        raise ValueError("se necesita m >= 3 (con m = 2 un solo bloque cubre todo)")
    columnas = 2 ** m - 2
    r = 2 * columnas
    fila_a = list(range(columnas))
    fila_b = list(range(columnas, r))
    bloques = []
    inicio = 0
    for i in range(1, m):
        tam = 2 ** i
        cols = list(range(inicio, inicio + tam))
        bloques.append(cols + [columnas + x for x in cols])
        inicio += tam
    bloques.reverse()  # los bloques grandes primero, como los vería el voraz
    completas = [fila_a, fila_b] + bloques
    n = len(completas)
    t, c, d = _etapas_neutras(n)
    return _caso(f"familia adversa del voraz de cardinalidad m={m}: voraz {m - 1}, óptimo 2",
                 t, c, d, 0, _en_serie(n), completas, r, costos_auditoria=[1] * n)


def familia_adversa_ponderada(k):
    """Familia donde el voraz ponderado paga H(k) veces el óptimo (Chvátal, 1979).

    k categorías. El candidato j (j = 0..k-1) cubre solo la categoría j y cuesta L / (k - j), con
    L = k! para que todo sea entero; un último candidato cubre las k y cuesta L + 1. En la vuelta j
    el voraz compara L/(k - j) (una categoría) contra (L + 1)/(k - j) (las k - j que faltan) y siempre
    gana el pequeño: paga L · H(k). El óptimo es el candidato grande: L + 1.
    """
    if k < 2:
        raise ValueError("se necesita k >= 2 (con k = 1 el voraz ya es óptimo)")
    L = factorial(k)
    completas = [[j] for j in range(k)] + [list(range(k))]
    costos = [L // (k - j) for j in range(k)] + [L + 1]
    n = k + 1
    t, c, d = _etapas_neutras(n)
    return _caso(f"familia adversa del voraz ponderado k={k}: voraz L·H(k), óptimo L+1 con L={L}",
                 t, c, d, 0, _en_serie(n), completas, k, costos_auditoria=costos)


def H(k):
    """Número armónico H(k) como fracción exacta."""
    return sum((Fraction(1, i) for i in range(1, k + 1)), Fraction(0))
