"""Variante 3: algoritmos para acelerar un flujo con rutas paralelas (DAG) con presupuesto B.

* exacto_ramas: DP por ramas, exacto pseudopolinomial, solo para ramas sin cruce.
* exacto_enumeracion: código Gray, exacto para cualquier DAG, exponencial.
* heuristica_ruta_critica: rápida, no siempre óptima.
Las herramientas de grafo (ruta más larga, forma de ramas) están en dag.py.
"""

from dataclasses import dataclass, field

from .aceleracion import dp_cadena
from .dag import duracion_con_aceleracion, ramas_sin_cruce, ruta_critica_lexicografica, ruta_mas_larga

LIMITE_CANDIDATAS_EXACTO = 20  # 2^20 ≈ 1 millón de subconjuntos
LIMITE_PARES_RAMAS = 5_000_000  # tope de k·B² para la DP por ramas
LIMITE_RUTA_TRAZA = 30  # rutas y opciones más largas se recortan en la traza (si no, pesa megas)
METODO_RAMAS = "programacion_dinamica_por_ramas"
METODO_GRAY = "enumeracion_codigo_gray"
METODO_HEURISTICA = "heuristica_ruta_critica"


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
    actualizan en O(1). Empate en duración: la menor máscara de bits (Σ 2^i), que es la regla de
    la mochila de la Parte 1 (si se puede no usar la etapa de índice más alto, no se usa); así, en
    una cadena, el subconjunto coincide con el de la mochila. Ruta crítica: la lexicográficamente menor.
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
    mascara, mejor_mascara = 0, 0
    factibles = 1  # el vacío

    for bit in orden_gray(k):
        i = candidatas[bit]
        mascara ^= 1 << i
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
        if r.duracion < mejor.duracion or (r.duracion == mejor.duracion and mascara < mejor_mascara):
            mejor, mejor_x, mejor_costo, mejor_mascara = r, x[:], costo, mascara

    return SolucionExacta(
        ejecutado=True,
        candidatas=candidatas,
        x=mejor_x,
        costo=mejor_costo,
        duracion_sin_acelerar=normal.duracion,
        duracion=mejor.duracion,
        ruta_critica=_ruta_lexicografica(t, d, mejor_x, sucesores, mejor.orden),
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


def _ruta_lexicografica(t, d, x, sucesores, orden):
    return ruta_critica_lexicografica([t[i] - d[i] * x[i] for i in range(len(t))], sucesores, orden)


def _es_mejor(i, j, c, d):
    """Regla de la guía: mayor d/c (productos cruzados, sin decimales); empate: mayor d; luego menor índice."""
    izquierda, derecha = d[i] * c[j], d[j] * c[i]
    if izquierda != derecha:
        return izquierda > derecha
    if d[i] != d[j]:
        return d[i] > d[j]
    return i < j


def heuristica_ruta_critica(t, c, d, B, sucesores, ids=None):
    """Ruta crítica (si hay varias, la lexicográficamente menor); de sus etapas que caben en B se
    ordena por mayor d_i / c_i; empate: mayor d_i; luego menor índice.
    REGLA 2 (sustentación): en cada paso se guardan las DOS etapas de mejor razón d_i / c_i y se siguen
    los dos planes (de todos los planes nuevos quedan los dos de menor duración). Se devuelve el de menor
    duración (empate: el más barato).
    """
    nombres = ids if ids is not None else list(range(len(t)))
    pasos = []
    operaciones = 0
    planes = [([0] * len(t), 0)]  # (x, costo)
    terminados = []  # (duración, costo, x, ruta)
    duracion_normal = None
    while planes:
        nuevos = []
        for x, costo in planes:
            pesos = [t[i] - d[i] * x[i] for i in range(len(t))]
            r = ruta_mas_larga(pesos, sucesores, ids)
            ruta = ruta_critica_lexicografica(pesos, sucesores, r.orden)
            operaciones += 2 * (r.operaciones["etapas_procesadas"] + r.operaciones["aristas_relajadas"])
            if duracion_normal is None:
                duracion_normal = r.duracion
            opciones = [i for i in ruta if not x[i] and d[i] > 0 and costo + c[i] <= B]
            dos = []  # las dos etapas de mejor razón, en orden
            for _ in range(2):
                mejor = None
                for i in opciones:
                    if i not in dos and (mejor is None or _es_mejor(i, mejor, c, d)):
                        mejor = i
                if mejor is not None:
                    dos.append(mejor)
            if not dos:  # este plan ya no puede acelerar nada más
                terminados.append((r.duracion, costo, x, ruta))
                continue
            for i in dos:
                x2 = x[:]
                x2[i] = 1
                nuevos.append((duracion_con_aceleracion(t, d, x2, sucesores).duracion, costo + c[i], x2, ruta, i))
        nuevos.sort(key=lambda p: (p[0], p[1]))
        planes = []
        for dur, costo, x2, ruta, i in nuevos:
            if len(planes) < 2 and all(x2 != p[0] for p in planes):  # los dos mejores, sin repetir
                planes.append((x2, costo))
                pasos.append({"paso": len(pasos) + 1, "duracion": dur, "ruta_critica": [nombres[k] for k in ruta],
                              "opciones": [], "costo_acumulado": costo,
                              "elegida": f"{nombres[i]} (plan {len(planes)}: duración {dur})"})

    duracion, costo, x, ruta = min(terminados, key=lambda p: (p[0], p[1]))
    return SolucionHeuristica(x, costo, duracion_normal, duracion, ruta, pasos, operaciones)

# --------------------------------------------------------------------------------------------------
# Ramas sin cruce: DP pseudopolinomial
# --------------------------------------------------------------------------------------------------
def _ultima_fila(c, d, B):
    """Última fila de la mochila: fila[b] = máximo ahorro con presupuesto b. O(len·B), memoria O(B)."""
    fila = [0] * (B + 1)
    for ci, di in zip(c, d):
        for b in range(B, ci - 1, -1):
            if fila[b - ci] + di > fila[b]:
                fila[b] = fila[b - ci] + di
    return fila


def pares_dp_ramas(forma, B):
    """Parejas (b, b_j) que revisaría la DP por ramas al combinar: (k - 1)·(B + 1)(B + 2)/2."""
    return max(0, len(forma["ramas"]) - 1) * (B + 1) * (B + 2) // 2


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
        return _ultima_fila([c[i] for i in nodos], [d[i] for i in nodos], B)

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
    # empate: el mayor b para la serie; en una cadena es b = B y sale la misma solución que la Parte 1
    b_serie = min(range(B + 1), key=lambda b: (largo_serie - fila_serie[b] + H[B - b], -b))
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
        ruta_critica=_ruta_lexicografica(t, d, x, sucesores, final.orden),
        forma={
            "inicio": [nombres[i] for i in forma["inicio"]],
            "ramas": [[nombres[i] for i in rama] for rama in ramas],
            "fin": [nombres[i] for i in forma["fin"]],
        },
        presupuestos={"serie": b_serie, "ramas": presupuestos_ramas},
        celdas_mochila=celdas,
        pares_combinacion=pares,
    )


# --------------------------------------------------------------------------------------------------
# Punto de entrada de la variante 3
# --------------------------------------------------------------------------------------------------
def _datos(inst):
    e = inst.etapas
    return [x.t for x in e], [x.c for x in e], [x.d for x in e], inst.B, inst.sucesores, [x.id for x in e]


def exacto(inst):
    """Elige el exacto: DP por ramas si el grafo tiene esa forma (y cabe), si no código Gray.

    Devuelve (metodo, solucion).
    """
    t, c, d, B, sucesores, ids = _datos(inst)
    forma = ramas_sin_cruce(sucesores)
    if forma is not None and pares_dp_ramas(forma, B) <= LIMITE_PARES_RAMAS:
        return METODO_RAMAS, exacto_ramas(t, c, d, B, sucesores, ids)
    return METODO_GRAY, exacto_enumeracion(t, c, d, B, sucesores, ids)


def heuristica(inst):
    return heuristica_ruta_critica(*_datos(inst))


def _paso_compacto(paso):
    """Copia del paso para la traza, con la ruta y las opciones recortadas si son largas."""
    ruta, opciones = paso["ruta_critica"], paso["opciones"]
    if len(ruta) <= LIMITE_RUTA_TRAZA:
        return paso
    return {**paso, "ruta_critica": ruta[:20] + ["..."] + ruta[-5:], "etapas_en_la_ruta": len(ruta),
            "opciones": opciones[:20], "opciones_omitidas": max(0, len(opciones) - 20)}


def resolver(inst):
    """Corre el exacto y la heurística. Devuelve (salida, traza), ambos diccionarios serializables."""
    if inst.B is None:
        return {"aplica": False, "motivo": "el caso no trae parametros.presupuesto_aceleracion_B"}, {}
    ids = [e.id for e in inst.etapas]
    metodo, ex = exacto(inst)
    h = heuristica(inst)
    ejecutado = metodo == METODO_RAMAS or ex.ejecutado

    def resumen(metodo_, sol, hecho=True):
        if not hecho:
            return {"metodo": metodo_, "ejecutado": False, "aviso": sol.aviso}
        return {
            "metodo": metodo_,
            "ejecutado": True,
            "etapas_aceleradas": [ids[k] for k in inst.orden if sol.x[k]],
            "costo_usado": sol.costo,
            "duracion_final": sol.duracion,
            "ahorro": sol.duracion_sin_acelerar - sol.duracion,
            "ruta_critica": [ids[k] for k in sol.ruta_critica],
        }

    salida = {
        "aplica": True,
        "presupuesto_B": inst.B,
        "duracion_sin_acelerar": h.duracion_sin_acelerar,
        "exacto": resumen(metodo, ex, ejecutado),
        "heuristica": resumen(METODO_HEURISTICA, h),
        "comparacion": {
            "diferencia": h.duracion - ex.duracion if ejecutado else None,
            "heuristica_es_optima": h.duracion == ex.duracion if ejecutado else None,
        },
    }
    if metodo == METODO_RAMAS:  # la guía pide también la enumeración: se corre si es practicable
        enum = exacto_enumeracion(*_datos(inst))
        if enum.ejecutado:
            salida["enumeracion"] = resumen(METODO_GRAY, enum)
            salida["comparacion"]["enumeracion_misma_duracion"] = enum.duracion == ex.duracion
    if metodo == METODO_RAMAS:
        traza_exacto = {
            "forma": ex.forma,
            "presupuestos": ex.presupuestos,
            "celdas_mochila": ex.celdas_mochila,
            "pares_combinacion": ex.pares_combinacion,
        }
    else:
        traza_exacto = {
            "candidatas": [ids[k] for k in ex.candidatas],
            "subconjuntos_revisados": ex.subconjuntos_revisados,
            "subconjuntos_factibles": ex.subconjuntos_factibles,
            "operaciones": ex.operaciones,
            "aviso": ex.aviso,
        }
    traza = {
        "exacto": {"metodo": metodo, **traza_exacto},
        "heuristica": {"pasos": [_paso_compacto(p) for p in h.pasos], "operaciones": h.operaciones},
    }
    return salida, traza
