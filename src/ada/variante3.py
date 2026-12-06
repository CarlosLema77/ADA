"""Variante 3: algoritmos para acelerar un flujo con rutas paralelas (DAG) con presupuesto B.

* exacto_ramas: DP por ramas, exacto pseudopolinomial, solo para ramas sin cruce.
* exacto_enumeracion: código Gray, exacto para cualquier DAG, exponencial.
* heuristica_ruta_critica: rápida, no siempre óptima.
Las herramientas de grafo (ruta más larga, forma de ramas) están en dag.py.
"""

from dataclasses import dataclass, field

from .aceleracion import dp_cadena
from .dag import duracion_con_aceleracion, ramas_sin_cruce, ruta_mas_larga

LIMITE_CANDIDATAS_EXACTO = 20  # 2^20 ≈ 1 millón de subconjuntos


# --------------------------------------------------------------------------------------------------
# Solución exacta: enumeración en código Gray
# --------------------------------------------------------------------------------------------------
def orden_gray(k):
    """Bit que cambia en cada paso del código Gray de k bits (2^k - 1 pasos, uno por subconjunto)."""
    for j in range(1, 1 << k):
        yield (j & -j).bit_length() - 1


@dataclass
class SolucionExacta:
    ejecutado: bool  # False si había demasiadas candidatas (ver aviso)
    candidatas: list  # etapas con d > 0 y c <= B
    aviso: str = ""
    x: list = field(default_factory=list)
    costo: int = 0
    duracion_sin_acelerar: int = 0
    duracion: int = 0
    ruta_critica: list = field(default_factory=list)
    subconjuntos_revisados: int = 0  # 2^k
    subconjuntos_factibles: int = 0  # los que caben en B
    operaciones: int = 0  # suma de (n + m) de cada ruta calculada


def exacto_enumeracion(t, c, d, B, sucesores, ids=None, limite_candidatas=LIMITE_CANDIDATAS_EXACTO):
    """Mínima duración con costo <= B, probando los 2^k subconjuntos de candidatas. O(2^k · (n + m)).

    Gray: entre un subconjunto y el siguiente cambia una sola etapa, así costo y pesos se
    actualizan en O(1). Empates: menor costo y, después, el primero encontrado.
    """
    n = len(t)
    candidatas = [i for i in range(n) if d[i] > 0 and c[i] <= B]
    k = len(candidatas)
    if limite_candidatas is not None and k > limite_candidatas:
        return SolucionExacta(
            ejecutado=False,
            candidatas=candidatas,
            aviso=(
                f"hay {k} etapas candidatas y el exacto revisaría 2^{k} = {1 << k} subconjuntos; "
                f"el tope es {limite_candidatas} candidatas, así que no se ejecuta"
            ),
        )

    x = [0] * n
    pesos = list(t)
    costo = 0
    normal = ruta_mas_larga(pesos, sucesores, ids)
    operaciones = normal.operaciones["etapas_procesadas"] + normal.operaciones["aristas_relajadas"]
    mejor = normal
    mejor_x, mejor_costo = x[:], 0
    factibles = 1  # el vacío

    for bit in orden_gray(k):
        i = candidatas[bit]
        if x[i]:
            x[i] = 0
            pesos[i] += d[i]
            costo -= c[i]
        else:
            x[i] = 1
            pesos[i] -= d[i]
            costo += c[i]
        if costo > B:
            continue
        factibles += 1
        r = ruta_mas_larga(pesos, sucesores, ids)
        operaciones += r.operaciones["etapas_procesadas"] + r.operaciones["aristas_relajadas"]
        if r.duracion < mejor.duracion or (r.duracion == mejor.duracion and costo < mejor_costo):
            mejor, mejor_x, mejor_costo = r, x[:], costo

    return SolucionExacta(
        ejecutado=True,
        candidatas=candidatas,
        x=mejor_x,
        costo=mejor_costo,
        duracion_sin_acelerar=normal.duracion,
        duracion=mejor.duracion,
        ruta_critica=mejor.ruta,
        subconjuntos_revisados=1 << k,
        subconjuntos_factibles=factibles,
        operaciones=operaciones,
    )


# --------------------------------------------------------------------------------------------------
# Heurística de la ruta crítica
# --------------------------------------------------------------------------------------------------
@dataclass
class SolucionHeuristica:
    x: list
    costo: int
    duracion_sin_acelerar: int
    duracion: int
    ruta_critica: list  # ruta crítica final
    pasos: list  # traza: un registro por vuelta
    operaciones: int  # suma de (n + m) de cada ruta calculada


def heuristica_ruta_critica(t, c, d, B, sucesores, ids=None):
    """En cada vuelta: calcula la ruta crítica y acelera, de sus etapas que aún caben en B, la de mayor
    d_i / c_i (comparando d_i·c_j > d_j·c_i, sin decimales; empate: la primera de la ruta).
    Para cuando ninguna etapa de la ruta crítica cabe. A lo sumo n vueltas de Θ(n + m): O(n·(n + m)).
    No siempre es óptima (ver casos propios 12 y 14).
    """
    nombres = ids if ids is not None else list(range(len(t)))
    x = [0] * len(t)
    costo = 0
    pasos = []
    operaciones = 0
    duracion_normal = None
    while True:
        r = duracion_con_aceleracion(t, d, x, sucesores, ids)
        operaciones += r.operaciones["etapas_procesadas"] + r.operaciones["aristas_relajadas"]
        if duracion_normal is None:
            duracion_normal = r.duracion
        opciones = [i for i in r.ruta if not x[i] and d[i] > 0 and costo + c[i] <= B]
        elegida = None
        for i in opciones:
            if elegida is None or d[i] * c[elegida] > d[elegida] * c[i]:
                elegida = i
        pasos.append(
            {
                "paso": len(pasos) + 1,
                "duracion": r.duracion,
                "ruta_critica": [nombres[i] for i in r.ruta],
                "opciones": [{"etapa": nombres[i], "d": d[i], "c": c[i]} for i in opciones],
                "elegida": None if elegida is None else nombres[elegida],
                "costo_acumulado": costo + (0 if elegida is None else c[elegida]),
            }
        )
        if elegida is None:
            break
        x[elegida] = 1
        costo += c[elegida]

    return SolucionHeuristica(x, costo, duracion_normal, r.duracion, r.ruta, pasos, operaciones)


# --------------------------------------------------------------------------------------------------
# Ramas sin cruce: DP pseudopolinomial
# --------------------------------------------------------------------------------------------------
@dataclass
class SolucionRamas:
    x: list
    costo: int
    duracion_sin_acelerar: int
    duracion: int
    ruta_critica: list
    forma: dict  # {"inicio", "ramas", "fin"} con ids
    presupuestos: dict  # {"serie": b_s, "ramas": [b_1, ..., b_k]}
    celdas_mochila: int  # celdas de las mochilas (n + partes) · (B + 1)
    pares_combinacion: int  # parejas (b, b_j) revisadas al combinar ramas


def exacto_ramas(t, c, d, B, sucesores, ids=None):
    """Exacto para ramas sin cruce en O(n·B + k·B²). Devuelve None si el grafo no tiene esa forma.

    duración = (inicio + fin) + max_j rama_j, y cada parte en serie es una mochila (dp_cadena).
      A_j(b) = máximo ahorro de la rama j con presupuesto b   (última fila de su DP)
      H_1(b) = L_1 - A_1(b)
      H_j(b) = min_{0 <= b' <= b} max( H_{j-1}(b - b'), L_j - A_j(b') )
      óptimo = min_{0 <= b_s <= B} ( L_s - A_s(b_s) + H_k(B - b_s) )
    """
    forma = ramas_sin_cruce(sucesores)
    if forma is None:
        return None
    nombres = ids if ids is not None else list(range(len(t)))
    serie, ramas = forma["inicio"] + forma["fin"], forma["ramas"]

    def ultima_fila(nodos):
        tabla = dp_cadena([t[i] for i in nodos], [c[i] for i in nodos], [d[i] for i in nodos], B)[2]
        return tabla[-1]

    filas = [ultima_fila(rama) for rama in ramas]
    largo = [sum(t[i] for i in rama) for rama in ramas]
    pares = 0
    if ramas:
        H = [largo[0] - filas[0][b] for b in range(B + 1)]
        reparto = []  # reparto[j - 1][b]: presupuesto de la rama j cuando las ramas 0..j tienen b
        for j in range(1, len(ramas)):
            nuevo, eleccion = [0] * (B + 1), [0] * (B + 1)
            for b in range(B + 1):
                mejor = None
                for bj in range(b + 1):
                    valor = max(H[b - bj], largo[j] - filas[j][bj])
                    if mejor is None or valor < mejor:
                        mejor, eleccion[b] = valor, bj
                nuevo[b] = mejor
                pares += b + 1
            H = nuevo
            reparto.append(eleccion)
    else:
        H = [0] * (B + 1)

    fila_serie = ultima_fila(serie)
    largo_serie = sum(t[i] for i in serie)
    b_serie = min(range(B + 1), key=lambda b: (largo_serie - fila_serie[b] + H[B - b], b))
    optimo = largo_serie - fila_serie[b_serie] + H[B - b_serie]

    # reconstrucción: cuánto recibe cada rama y qué acelera cada parte
    presupuestos_ramas = [0] * len(ramas)
    b = B - b_serie
    for j in range(len(ramas) - 1, 0, -1):
        presupuestos_ramas[j] = reparto[j - 1][b]
        b -= presupuestos_ramas[j]
    if ramas:
        presupuestos_ramas[0] = b

    x = [0] * len(t)
    for nodos, presupuesto in [(serie, b_serie)] + list(zip(ramas, presupuestos_ramas)):
        decisiones = dp_cadena([t[i] for i in nodos], [c[i] for i in nodos], [d[i] for i in nodos],
                               presupuesto, guardar_tabla=False)[1]
        for dec in decisiones:
            if dec["acelerar"]:
                x[nodos[dec["posicion"] - 1]] = 1

    final = duracion_con_aceleracion(t, d, x, sucesores, ids)
    if final.duracion != optimo:
        raise AssertionError(f"la DP por ramas dio {optimo} pero la ruta más larga da {final.duracion}")
    celdas = sum((len(p) + 1) * (B + 1) for p in [serie] + ramas)
    return SolucionRamas(
        x=x,
        costo=sum(c[i] for i in range(len(t)) if x[i]),
        duracion_sin_acelerar=ruta_mas_larga(t, sucesores, ids).duracion,
        duracion=optimo,
        ruta_critica=final.ruta,
        forma={
            "inicio": [nombres[i] for i in forma["inicio"]],
            "ramas": [[nombres[i] for i in rama] for rama in ramas],
            "fin": [nombres[i] for i in forma["fin"]],
        },
        presupuestos={"serie": b_serie, "ramas": presupuestos_ramas},
        celdas_mochila=celdas,
        pares_combinacion=pares,
    )
