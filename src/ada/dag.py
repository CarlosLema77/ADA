"""Variante 3: aceleración en un flujo con rutas paralelas (DAG).

La duración del flujo es la de la ruta más larga (ruta crítica):
    fin[v] = peso[v] + max{ fin[u] : u -> v },   duración = max_v fin[v]
"""

from collections import deque
from dataclasses import dataclass, field

from .errores import ErrorDeEntrada

LIMITE_CANDIDATAS_EXACTO = 20  # 2^20 ≈ 1 millón de subconjuntos


@dataclass
class RutaMasLarga:
    duracion: int
    ruta: list  # ruta crítica (índices), del inicio al final
    fin: list  # fin[v]: ruta más larga que termina en v
    orden: list  # orden topológico usado
    operaciones: dict  # {"etapas_procesadas": n, "aristas_relajadas": m}


def listas_de_adyacencia(ids, aristas):
    """Aristas (id_origen, id_destino) -> listas de sucesores por índice."""
    indice = {identificador: k for k, identificador in enumerate(ids)}
    sucesores = [[] for _ in ids]
    for origen, destino in aristas:
        if origen not in indice or destino not in indice:
            faltante = origen if origen not in indice else destino
            raise ErrorDeEntrada(f"la arista {origen} -> {destino} usa la etapa {faltante!r}, que no existe")
        sucesores[indice[origen]].append(indice[destino])
    return sucesores


def ruta_mas_larga(pesos, sucesores, ids=None):
    """Ruta más larga con Kahn (cola FIFO) + DP en el mismo recorrido. Θ(n + m).

    Desempates: el primer predecesor que llega y el final de menor índice.
    Lanza ErrorDeEntrada si hay un ciclo.
    """
    n = len(pesos)
    if len(sucesores) != n:
        raise ValueError(f"hay {n} pesos pero {len(sucesores)} listas de sucesores")

    grado_entrada = [0] * n
    for u in range(n):
        for v in sucesores[u]:
            grado_entrada[v] += 1

    cola = deque(k for k in range(n) if grado_entrada[k] == 0)
    llegada = [0] * n  # mejor fin entre los predecesores ya procesados
    anterior = [-1] * n
    fin = [0] * n
    orden = []
    aristas_relajadas = 0

    while cola:
        u = cola.popleft()
        orden.append(u)
        fin[u] = llegada[u] + pesos[u]
        for v in sucesores[u]:
            aristas_relajadas += 1
            if anterior[v] == -1 or fin[u] > llegada[v]:
                llegada[v] = fin[u]
                anterior[v] = u
            grado_entrada[v] -= 1
            if grado_entrada[v] == 0:
                cola.append(v)

    if len(orden) < n:
        nombres = ids if ids is not None else list(range(n))
        atrapadas = [nombres[k] for k in range(n) if grado_entrada[k] > 0]
        raise ErrorDeEntrada(
            "el flujo tiene un ciclo, así que no hay ruta más larga. "
            f"Etapas en el ciclo o detrás de él: {atrapadas[:10]}" + (" ..." if len(atrapadas) > 10 else "")
        )

    operaciones = {"etapas_procesadas": len(orden), "aristas_relajadas": aristas_relajadas}
    if n == 0:
        return RutaMasLarga(0, [], fin, orden, operaciones)

    final = 0
    for k in range(1, n):
        if fin[k] > fin[final]:
            final = k
    ruta = []
    actual = final
    while actual != -1:
        ruta.append(actual)
        actual = anterior[actual]
    ruta.reverse()
    return RutaMasLarga(fin[final], ruta, fin, orden, operaciones)


def duracion_con_aceleracion(t, d, x, sucesores, ids=None):
    """Ruta más larga con las etapas x[i] = 1 aceleradas (duran t[i] - d[i])."""
    pesos = [t[i] - d[i] * x[i] for i in range(len(t))]
    return ruta_mas_larga(pesos, sucesores, ids)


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
