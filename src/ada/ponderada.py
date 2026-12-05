"""Variante 1: cobertura de auditoría de costo mínimo.

Cada etapa j es un candidato que cubre un conjunto S_j de categorías y cuesta a_j (costo de su
auditoría completa). Se quiere un conjunto de candidatos que cubra todas las categorías con la
menor suma de costos. Con todos los a_j iguales es la Parte 2 (cardinalidad); el voraz de esa
parte (auditoria.py) NO se toca: este módulo es aparte.

Voraz ponderado (Chvátal, 1979): en cada vuelta elige el candidato con menor costo por categoría
nueva, a_j / g_j, donde g_j es cuántas categorías todavía sin cubrir cubre. Garantía: costo del
voraz <= H(d) * costo óptimo, con d = máx |S_j|.

Las razones se comparan con productos cruzados de enteros, sin decimales:
    a_j / g_j < a_k / g_k   <=>   a_j * g_k < a_k * g_j      (g_j, g_k > 0)
Así nunca hay errores de redondeo. Desempate: gana el candidato que aparece primero en la entrada.

Cobertura exacta (para comparar y para obtener a*, que usa la variante 2): ramificación y
acotamiento con un tope de nodos. Si termina sin llegar al tope, el costo es el óptimo probado.
"""

import math
import sys
from fractions import Fraction

from .auditoria import categorias_sin_cubrir, construir_candidatos
from .errores import InstanciaInfactible

METODO_VORAZ = "voraz_menor_costo_por_categoria_nueva"
METODO_EXACTO = "ramificacion_y_acotamiento_costo_minimo"
LIMITE_NODOS_POR_DEFECTO = 20_000


def _texto_razon(a, g):
    """Razón a/g escrita como fracción reducida, por ejemplo '7/4' o '2'."""
    return str(Fraction(a, g))


def voraz_ponderado(r, conjuntos, costos, ids=None, categorias=None, con_traza=True):
    """Voraz de menor costo por categoría nueva.

    Devuelve (elegidos, traza): `elegidos` son índices de candidato en el orden de elección.
    Con con_traza=False no arma la traza (devuelve None): así se mide el algoritmo solo.
    Lanza InstanciaInfactible si alguna categoría no la cubre ningún candidato.
    """
    n = len(conjuntos)
    if len(costos) != n:
        raise ValueError(f"hay {n} candidatos pero {len(costos)} costos")
    conjuntos = [list(dict.fromkeys(S)) for S in conjuntos]  # una categoría repetida no cuenta dos veces
    ids = ids or [str(j) for j in range(n)]
    categorias = categorias or [str(k) for k in range(r)]
    faltantes = categorias_sin_cubrir(r, conjuntos)
    if faltantes:
        nombres = [categorias[k] for k in faltantes]
        raise InstanciaInfactible(
            f"instancia infactible: ningún candidato cubre las categorías {nombres}", nombres
        )

    cubierta = [False] * r
    elegida = [False] * n
    faltan = r
    elegidos = []
    vueltas = []
    costo_acumulado = 0
    while faltan > 0:
        mejor, a_mejor, g_mejor = -1, 0, 0
        ganancias = [] if con_traza else None
        for j in range(n):
            if elegida[j]:
                continue
            g = 0
            for k in conjuntos[j]:
                if not cubierta[k]:
                    g += 1
            if g == 0:
                continue  # no aporta nada nuevo: su razón sería infinita
            if con_traza:
                ganancias.append((j, g))
            # ¿a_j / g < a_mejor / g_mejor?  con productos cruzados (estricto: el empate lo gana el primero)
            if mejor < 0 or costos[j] * g_mejor < a_mejor * g:
                mejor, a_mejor, g_mejor = j, costos[j], g
        elegida[mejor] = True
        elegidos.append(mejor)
        costo_acumulado += a_mejor
        nuevas = []
        for k in conjuntos[mejor]:
            if not cubierta[k]:
                cubierta[k] = True
                faltan -= 1
                nuevas.append(categorias[k])
        if not con_traza:
            continue
        ordenadas = sorted(ganancias, key=lambda x: (Fraction(costos[x[0]], x[1]), x[0]))
        vueltas.append(
            {
                "vuelta": len(vueltas) + 1,
                "elegida": ids[mejor],
                "costo": a_mejor,
                "ganancia": g_mejor,
                "costo_por_categoria_nueva": _texto_razon(a_mejor, g_mejor),
                "categorias_nuevas": nuevas,
                "costo_acumulado": costo_acumulado,
                "cubiertas_acumuladas": r - faltan,
                "faltan": faltan,
                "categorias_faltantes": [categorias[k] for k in range(r) if not cubierta[k]],
                "empatadas_que_perdieron_por_desempate": [
                    ids[j] for j, g in ganancias if j != mejor and costos[j] * g_mejor == a_mejor * g
                ],
                "mejores_candidatos_de_la_vuelta": [
                    {
                        "candidato": ids[j],
                        "costo": costos[j],
                        "ganancia": g,
                        "costo_por_categoria_nueva": _texto_razon(costos[j], g),
                    }
                    for j, g in ordenadas[:5]
                ],
            }
        )
    if not con_traza:
        return elegidos, None
    traza = {
        "metodo": METODO_VORAZ,
        "criterio": "menor a_j / g_j (costo por categoría nueva), comparado con productos cruzados de enteros",
        "desempate": "gana el candidato que aparece primero en la entrada",
        "vueltas": vueltas,
    }
    return elegidos, traza


def cobertura_exacta(r, conjuntos, costos, limite_nodos=LIMITE_NODOS_POR_DEFECTO):
    """Cobertura de costo mínimo por ramificación y acotamiento.

    Idea: siempre hay que cubrir la categoría pendiente con menos candidatos, así que se ramifica
    sobre cuál candidato la cubre (en la rama i quedan prohibidos los candidatos de las ramas
    anteriores, para no repetir soluciones). Se poda con la cota inferior

        costo_actual + suma, sobre cada categoría pendiente e, de  min { a_j / |S_j ∩ pendientes| : e ∈ S_j }

    que es válida porque cualquier cobertura reparte el costo de cada candidato entre las categorías
    pendientes que cubre. La primera mejor solución es la del voraz.

    Antes de buscar se quitan los candidatos dominados: si S_j ⊆ S_k y a_k <= a_j, cambiar j por k
    nunca encarece una cobertura, así que j sobra (con todo igual se queda el primero de la entrada).

    Devuelve un diccionario con: elegidos (índices en orden de entrada), costo, optimo_probado,
    nodos_explorados, podas_por_cota, costo_inicial_voraz y mejoras (cuándo bajó el costo).
    Lanza InstanciaInfactible si alguna categoría no la cubre ningún candidato.
    """
    n = len(conjuntos)
    if len(costos) != n:
        raise ValueError(f"hay {n} candidatos pero {len(costos)} costos")
    voraz_elegidos, _ = voraz_ponderado(r, conjuntos, costos, con_traza=False)  # también revisa factibilidad
    todas = [sum(1 << k for k in set(S)) for S in conjuntos]
    originales = [  # índices de los candidatos que sobreviven a la dominancia
        j for j in range(len(todas))
        if todas[j] and not any(
            k != j and todas[j] & ~todas[k] == 0
            and (costos[k] < costos[j] or (costos[k] == costos[j] and (todas[k] != todas[j] or k < j)))
            for k in range(len(todas))
        )
    ]
    mascaras = [todas[j] for j in originales]
    costos_originales, costos = costos, [costos[j] for j in originales]
    n = len(mascaras)
    todo = (1 << r) - 1
    cubren = [[j for j in range(n) if mascaras[j] >> k & 1] for k in range(r)]
    for k in range(r):  # primero los más baratos: así aparecen antes las buenas soluciones
        cubren[k].sort(key=lambda j: (costos[j], j))

    costo_voraz = sum(costos_originales[j] for j in voraz_elegidos)
    mejor = {"costo": costo_voraz, "elegidos": sorted(voraz_elegidos)}  # este en índices originales
    cuenta = {"nodos": 0, "podas": 0, "cortado": False}
    mejoras = []

    def cota_inferior(pendientes, prohibidos):
        """Suma de los precios mínimos por categoría; None si una categoría ya no se puede cubrir.

        Recorre cada candidato permitido una vez: su precio a_j / |S_j ∩ pendientes| se le ofrece a cada
        categoría pendiente que cubre, y cada categoría se queda con el precio más bajo.
        """
        precio = {}
        for j in range(n):
            if prohibidos >> j & 1:
                continue
            nuevas = mascaras[j] & pendientes
            if not nuevas:
                continue
            p = costos[j] / nuevas.bit_count()
            while nuevas:
                bit = nuevas & -nuevas
                if p < precio.get(bit, math.inf):
                    precio[bit] = p
                nuevas ^= bit
        if len(precio) < pendientes.bit_count():
            return None
        return sum(precio.values())

    def buscar(cubierto, costo, elegidos, prohibidos):
        if cuenta["nodos"] >= limite_nodos:
            cuenta["cortado"] = True
            return
        cuenta["nodos"] += 1
        if cubierto == todo:
            if costo < mejor["costo"]:
                mejor["costo"], mejor["elegidos"] = costo, sorted(originales[j] for j in elegidos)
                mejoras.append({"nodo": cuenta["nodos"], "costo": costo})
            return
        pendientes = todo & ~cubierto
        cota = cota_inferior(pendientes, prohibidos)
        # Los costos son enteros: solo sirve una solución de costo <= mejor - 1.
        # El 1e-9 absorbe el redondeo de las divisiones sin podar nunca de más.
        if cota is None or costo + math.ceil(cota - 1e-9) >= mejor["costo"]:
            cuenta["podas"] += 1
            return
        k = min((k for k in range(r) if pendientes >> k & 1), key=lambda k: (len(cubren[k]), k))
        for j in cubren[k]:
            if prohibidos >> j & 1:
                continue
            elegidos.append(j)
            buscar(cubierto | mascaras[j], costo + costos[j], elegidos, prohibidos)
            elegidos.pop()
            prohibidos |= 1 << j  # las ramas siguientes ya no usan j
            if cuenta["cortado"]:
                return

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 4 * r + 1000))  # profundidad <= r
    buscar(0, 0, [], 0)
    return {
        "elegidos": mejor["elegidos"],
        "costo": mejor["costo"],
        "optimo_probado": not cuenta["cortado"],
        "nodos_explorados": cuenta["nodos"],
        "podas_por_cota": cuenta["podas"],
        "limite_nodos": limite_nodos,
        "candidatos_tras_dominancia": n,
        "costo_inicial_voraz": costo_voraz,
        "mejoras": mejoras,
    }


def numero_armonico(d):
    """H(d) = 1 + 1/2 + ... + 1/d, como fracción exacta."""
    return sum((Fraction(1, i) for i in range(1, d + 1)), Fraction(0))


def resolver(inst, con_traza=True):
    """Resuelve la variante 1 con el voraz ponderado. Devuelve (salida, traza).

    Si el caso no trae costos de auditoría, la variante no aplica: salida con aplica=False y traza None.
    Lanza InstanciaInfactible igual que la Parte 2.
    """
    costos = inst.costos_auditoria
    if costos is None:
        return {"caso": inst.nombre, "aplica": False, "motivo": inst.motivo_variante1_no_aplica}, None
    ids, conjuntos = construir_candidatos(inst)
    elegidos, traza = voraz_ponderado(inst.r, conjuntos, costos, ids, inst.categorias, con_traza)
    d = max((len(set(S)) for S in conjuntos), default=0)
    H = numero_armonico(d)
    salida = {
        "caso": inst.nombre,
        "aplica": True,
        "metodo": METODO_VORAZ,
        "n_candidatos": len(conjuntos),
        "r_categorias": inst.r,
        "factible": True,
        "interacciones_elegidas": [ids[j] for j in elegidos],
        "tamano": len(elegidos),
        "costo_total": sum(costos[j] for j in elegidos),
        "d_max_categorias_por_candidato": d,
        "factor_H_d": round(float(H), 4),
        "garantia": "costo_total <= H(d) * costo óptimo",
        "cubre_todas_las_categorias": True,
    }
    return salida, traza


def resolver_exacto(inst, limite_nodos=LIMITE_NODOS_POR_DEFECTO):
    """Cobertura de costo mínimo para una Instancia. Devuelve (salida, traza).

    Si el caso no trae costos de auditoría: salida con aplica=False y traza None.
    """
    costos = inst.costos_auditoria
    if costos is None:
        return {"caso": inst.nombre, "aplica": False, "motivo": inst.motivo_variante1_no_aplica}, None
    ids, conjuntos = construir_candidatos(inst)
    res = cobertura_exacta(inst.r, conjuntos, costos, limite_nodos)
    salida = {
        "caso": inst.nombre,
        "aplica": True,
        "metodo": METODO_EXACTO,
        "n_candidatos": len(conjuntos),
        "r_categorias": inst.r,
        "factible": True,
        "interacciones_elegidas": [ids[j] for j in res["elegidos"]],
        "tamano": len(res["elegidos"]),
        "costo_total": res["costo"],
        "optimo_probado": res["optimo_probado"],
        "cubre_todas_las_categorias": True,
    }
    traza = {
        "metodo": METODO_EXACTO,
        "ramificacion": "sobre la categoría pendiente con menos candidatos; en la rama i se prohíben los anteriores",
        "cota_inferior": "costo actual + suma de min a_j / |S_j ∩ pendientes| por categoría pendiente",
        "costo_inicial_voraz": res["costo_inicial_voraz"],
        "nodos_explorados": res["nodos_explorados"],
        "podas_por_cota": res["podas_por_cota"],
        "limite_nodos": res["limite_nodos"],
        "candidatos_tras_dominancia": res["candidatos_tras_dominancia"],
        "mejoras_de_la_mejor_solucion": [
            {"nodo": m["nodo"], "costo": m["costo"]} for m in res["mejoras"]
        ],
    }
    return salida, traza
