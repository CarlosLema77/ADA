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
"""

from fractions import Fraction

from .auditoria import categorias_sin_cubrir, construir_candidatos
from .errores import InstanciaInfactible

METODO_VORAZ = "voraz_menor_costo_por_categoria_nueva"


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
