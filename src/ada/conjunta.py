"""Variante 2: un solo presupuesto B para auditar (cubrir todas las categorías) y acelerar.

La auditoría solo cambia cuánto presupuesto queda para acelerar, y más presupuesto nunca alarga el
flujo. Por eso lo óptimo es auditar con el costo mínimo a* y acelerar de forma óptima con B − a*.
El voraz cambia a* por el costo a_g del voraz ponderado (a_g <= H(d)·a*) y acelera con B − a_g.

En una cadena las dos soluciones salen de UNA sola tabla DP (la de B − a*, la más ancha): se leen
DP[n][B − a*] y DP[n][B − a_g] en su última fila. La pérdida del voraz cumple
    DP[n][B − a*] − DP[n][B − a_g] <= ρ_max·Δ + d_max,   Δ = a_g − a*,  ρ_max = max d_i / c_i.

Este módulo solo combina: la auditoría es de ponderada.py y la aceleración de aceleracion.py.
"""

from dataclasses import replace
from fractions import Fraction

from . import aceleracion, ponderada
from .dag import duracion_con_aceleracion
from .auditoria import construir_candidatos
from .errores import InstanciaInfactible
from .grafo import es_cadena

METODO_EXACTO = "cobertura_minima_y_aceleracion_optima"
METODO_VORAZ = "voraz_ponderado_y_aceleracion_optima"
METODO_ULTIMA_FILA = "programacion_dinamica_cadena_ultima_fila"
LIMITE_FILAS_TRAZA = 500  # filas de la tabla «ahorro según costo de auditoría» que se guardan
CLAVES_ACELERACION = ("metodo", "etapas_aceleradas", "costo_usado", "duracion_sin_acelerar", "duracion_final",
                      "ahorro", "optimo_probado")


def motivo_no_aplica(inst):
    """None si la variante 2 aplica; si no, el motivo."""
    if inst.B_conjunto is None:
        return "el caso no trae parametros.presupuesto_conjunto_aceleracion_y_auditoria"
    if inst.costos_auditoria is None:
        return inst.motivo_variante1_no_aplica
    return None


def acelerar_con(inst, presupuesto):
    """Aceleración óptima de la Parte 1 con el presupuesto que sobra después de auditar."""
    salida, _ = aceleracion.resolver(replace(inst, B=presupuesto), traza_completa=False)
    return {k: salida[k] for k in CLAVES_ACELERACION}


def tabla_dp(inst, presupuesto):
    """Tabla DP de la Parte 1 sobre la cadena, calculada una sola vez con `presupuesto`."""
    e = inst.etapas
    t, c, d = ([getattr(e[k], campo) for k in inst.orden] for campo in ("t", "c", "d"))
    return aceleracion.dp_cadena(t, c, d, presupuesto)[2]


def leer_de_la_tabla(inst, tabla, b):
    """Solución con presupuesto b (b <= ancho de la tabla): ahorro DP[n][b] y reconstrucción.

    La etapa i se acelera si DP[i][b] > DP[i-1][b]: es el mismo desempate de la Parte 1.
    """
    e = inst.etapas
    elegidas = []
    for i in range(len(inst.orden), 0, -1):
        if tabla[i][b] > tabla[i - 1][b]:
            k = inst.orden[i - 1]
            elegidas.append(k)
            b -= e[k].c
    elegidas.reverse()
    normal = sum(x.t for x in e)
    ahorro = sum(e[k].d for k in elegidas)
    return {
        "metodo": METODO_ULTIMA_FILA,
        "etapas_aceleradas": [e[k].id for k in elegidas],
        "costo_usado": sum(e[k].c for k in elegidas),
        "duracion_sin_acelerar": normal,
        "duracion_final": normal - ahorro,
        "ahorro": ahorro,
        "optimo_probado": True,
    }


def cota_perdida(inst, delta):
    """ρ_max·Δ + d_max sobre las etapas con c > 0 y d > 0. Devuelve (cota, ρ_max, d_max) como Fraction/int."""
    utiles = [x for x in inst.etapas if x.c > 0 and x.d > 0]
    rho = max((Fraction(x.d, x.c) for x in utiles), default=Fraction(0))
    d_max = max((x.d for x in utiles), default=0)
    return rho * delta + d_max, rho, d_max


def combinar(inst, metodo, interacciones, costo_auditoria, tabla=None):
    """Audita `interacciones` (costo `costo_auditoria`) y acelera con lo que queda de B.

    Con `tabla` (cadena) lee la solución de la última fila; sin ella corre la Parte 1.
    """
    B = inst.B_conjunto
    solucion = {"metodo": metodo, "auditoria": {"interacciones": interacciones, "costo": costo_auditoria}}
    if costo_auditoria > B:
        return {**solucion, "factible": False,
                "mensaje": f"auditar cuesta {costo_auditoria} y el presupuesto conjunto es {B}"}
    if tabla is not None:
        acel = leer_de_la_tabla(inst, tabla, B - costo_auditoria)
    else:
        acel = acelerar_con(inst, B - costo_auditoria)
    return {
        **solucion,
        "ejecutado": True,
        "factible": True,
        "presupuesto_aceleracion": B - costo_auditoria,
        "aceleracion": acel,
        "costo_total": costo_auditoria + acel["costo_usado"],
        "duracion_final": acel["duracion_final"],
    }


def _situacion(a_estrella, a_g, B):
    if a_estrella > B:
        return "a* > B: ni la cobertura mínima cabe"
    if a_g > B:
        return "a* <= B < a_g: solo el exacto alcanza a auditar"
    return "a_g <= B: los dos alcanzan a auditar"


def resolver(inst, limite_nodos=ponderada.LIMITE_NODOS_POR_DEFECTO):
    """Exacto (a* + aceleración con B − a*) y voraz (a_g + aceleración con B − a_g). Devuelve (salida, traza)."""
    motivo = motivo_no_aplica(inst)
    if motivo is not None:
        return {"aplica": False, "motivo": motivo}, {}
    ids, conjuntos = construir_candidatos(inst)
    costos = inst.costos_auditoria
    try:  # el voraz va primero: si es infactible, avisa con los nombres de las categorías
        elegidos_voraz, traza_voraz = ponderada.voraz_ponderado(inst.r, conjuntos, costos, ids, inst.categorias)
    except InstanciaInfactible as e:
        return {"aplica": True, "factible": False, "mensaje": str(e),
                "categorias_sin_cubrir": e.categorias_sin_cubrir}, {}
    cobertura = ponderada.cobertura_exacta(inst.r, conjuntos, costos, limite_nodos)
    a_g = sum(costos[j] for j in elegidos_voraz)
    B = inst.B_conjunto
    cadena = es_cadena(inst.orden, inst.sucesores)
    traza_cobertura = {k: cobertura[k] for k in ("nodos_explorados", "podas_por_cota", "optimo_probado")}
    if not cobertura["optimo_probado"]:
        return _solo_voraz(inst, ids, elegidos_voraz, a_g, cadena, cobertura, limite_nodos), {
            "cobertura_exacta": traza_cobertura, "voraz_ponderado": traza_voraz, "una_sola_tabla": None}
    a_estrella = cobertura["costo"]
    tabla = tabla_dp(inst, B - a_estrella) if cadena and a_estrella <= B else None

    exacto = combinar(inst, METODO_EXACTO, [ids[j] for j in cobertura["elegidos"]], a_estrella, tabla)
    exacto["auditoria"]["optimo_probado"] = cobertura["optimo_probado"]
    voraz = combinar(inst, METODO_VORAZ, [ids[j] for j in elegidos_voraz], a_g, tabla)
    ambos = exacto["factible"] and voraz["factible"]
    perdida = voraz["duracion_final"] - exacto["duracion_final"] if ambos else None
    salida = {
        "aplica": True,
        "factible": exacto["factible"],
        "presupuesto_conjunto": inst.B_conjunto,
        "exacto": exacto,
        "voraz": voraz,
        "comparacion": {
            "a_estrella": a_estrella,
            "a_g": a_g,
            "diferencia_auditoria": a_g - a_estrella,
            "perdida_duracion": perdida,
            "situacion": _situacion(a_estrella, a_g, inst.B_conjunto),
            "cota_perdida": _resumen_cota(inst, a_g - a_estrella, perdida) if ambos and tabla else None,
        },
    }
    salida["reglas"] = [r for r in (regla1_busqueda_local(inst, conjuntos, costos, voraz),
                                     regla2_dos_costos(exacto, voraz),
                                     regla3_dos_mitades(inst, exacto)) if r]
    traza = {
        "cobertura_exacta": traza_cobertura,
        "voraz_ponderado": traza_voraz,
        "una_sola_tabla": None if tabla is None else _traza_tabla(tabla, a_estrella, a_g, B),
    }
    return salida, traza


def regla1_busqueda_local(inst, conjuntos, costos, plan):
    """Regla 1: sobre el plan armado se prueba cambiar una etapa acelerada por otra, o una interacción
    auditada por otra (y con lo que se ahorra se vuelve a acelerar). Se acepta si la duración baja, todo
    sigue cubierto y cabe en B; se repite hasta que ningún cambio mejore."""
    if not plan.get("factible"):
        return None
    e, B, n = inst.etapas, inst.B_conjunto, len(inst.etapas)
    t, c, d = [x.t for x in e], [x.c for x in e], [x.d for x in e]
    pos = {x.id: k for k, x in enumerate(e)}
    S = {pos[i] for i in plan["auditoria"]["interacciones"]}
    X = {pos[i] for i in plan["aceleracion"]["etapas_aceleradas"]}

    def duracion(acel):
        return duracion_con_aceleracion(t, d, [int(k in acel) for k in range(n)], inst.sucesores).duracion

    def cubre(aud):
        return len(set().union(*(conjuntos[j] for j in aud))) == inst.r

    actual, cambios = duracion(X), []
    mejoro = True
    while mejoro:
        mejoro = False
        gasto_aud = sum(costos[j] for j in S)
        for i in sorted(X):  # una etapa acelerada por otra
            for j in range(n):
                nuevo = (X - {i}) | {j}
                if j in X or gasto_aud + sum(c[k] for k in nuevo) > B:
                    continue
                dur = duracion(nuevo)
                if dur < actual:
                    cambios.append(f"acelera {e[j].id} en vez de {e[i].id}: {actual} -> {dur}")
                    X, actual, mejoro = nuevo, dur, True
                    break
            if mejoro:
                break
        if mejoro:
            continue
        for p in sorted(S):  # una interacción auditada por otra; con lo que sobra se vuelve a acelerar
            for q in range(n):
                nuevo = (S - {p}) | {q}
                gasto = sum(costos[k] for k in nuevo)
                if q in S or gasto > B or not cubre(nuevo):
                    continue
                acel = acelerar_con(inst, B - gasto)
                if acel["duracion_final"] < actual:
                    que = f"quita {e[p].id}" if q in S else f"audita {e[q].id} en vez de {e[p].id}"
                    cambios.append(f"{que} (sobra {B - gasto}): {actual} -> {acel['duracion_final']}")
                    S, X = nuevo, {pos[k] for k in acel["etapas_aceleradas"]}
                    actual, mejoro = acel["duracion_final"], True
                    break
            if mejoro:
                break
    return {
        "numero": 1,
        "descripcion": "búsqueda local sobre el plan del voraz: cambiar una etapa acelerada o una "
                       "interacción auditada por otra mientras la duración baje",
        "auditoria": [e[k].id for k in sorted(S)],
        "costo_auditoria": sum(costos[k] for k in S),
        "etapas_aceleradas": [e[k].id for k in sorted(X)],
        "costo_aceleracion": sum(c[k] for k in X),
        "duracion_final": actual,
        "detalle": [f"empieza en el plan del voraz: duración {plan['duracion_final']}"]
                   + (cambios or ["ningún cambio baja la duración"]),
    }


def regla2_dos_costos(exacto, voraz):
    """Regla 2: dos costos de auditoría (a* y a_g); con lo que sobra de B se acelera en cada uno.
    Se devuelve el de menor duración (empate: el de auditoría más barata)."""
    planes = [p for p in (exacto, voraz) if p.get("factible")]
    if not planes:
        return None
    mejor = min(planes, key=lambda p: (p["duracion_final"], p["auditoria"]["costo"]))
    return {
        "numero": 2,
        "descripcion": "dos costos de auditoría (a* y a_g), se acelera con lo que sobra en cada uno y gana "
                       "el de menor duración",
        "auditoria": mejor["auditoria"]["interacciones"],
        "costo_auditoria": mejor["auditoria"]["costo"],
        "etapas_aceleradas": mejor["aceleracion"]["etapas_aceleradas"],
        "costo_aceleracion": mejor["aceleracion"]["costo_usado"],
        "duracion_final": mejor["duracion_final"],
        "detalle": [f"auditoría {p['auditoria']['costo']}: sobra {p['presupuesto_aceleracion']} para acelerar, "
                    f"duración {p['duracion_final']}" for p in planes],
    }


def regla3_dos_mitades(inst, plan):
    """Regla 3: las etapas se parten en dos mitades (por el orden del flujo). Cada mitad se acelera,
    sola, con lo que sobra de B después de auditar; se devuelve la mitad de menor duración."""
    if not plan.get("factible"):
        return None
    presupuesto = plan["presupuesto_aceleracion"]
    n = len(inst.orden)
    mitades = [inst.orden[: n // 2], inst.orden[n // 2:]]
    resultados = []
    for numero, mitad in enumerate(mitades, start=1):
        dentro = set(mitad)
        # las etapas de la otra mitad cuestan más que el presupuesto: nunca se aceleran
        etapas = [e if k in dentro else replace(e, c=presupuesto + 1) for k, e in enumerate(inst.etapas)]
        acel = acelerar_con(replace(inst, etapas=etapas), presupuesto)
        resultados.append((acel["duracion_final"], numero, mitad, acel))
    duracion, numero, mitad, acel = min(resultados, key=lambda r: (r[0], r[1]))
    return {
        "numero": 3,
        "descripcion": "las etapas se parten en dos mitades; cada una se acelera con lo que sobra después de "
                       "auditar y gana la de menor duración",
        "auditoria": plan["auditoria"]["interacciones"],
        "costo_auditoria": plan["auditoria"]["costo"],
        "etapas_aceleradas": acel["etapas_aceleradas"],
        "costo_aceleracion": acel["costo_usado"],
        "duracion_final": duracion,
        "detalle": [f"mitad {k} ({[inst.etapas[i].id for i in m]}): acelera {a['etapas_aceleradas']}, "
                    f"duración {d}" for d, k, m, a in resultados] + [f"gana la mitad {numero}"],
    }


def _solo_voraz(inst, ids, elegidos_voraz, a_g, cadena, cobertura, limite_nodos):
    """Instancia grande (la cobertura exacta llegó al tope): solo el voraz, sin comparar contra a*."""
    B = inst.B_conjunto
    tabla = tabla_dp(inst, B - a_g) if cadena and a_g <= B else None
    voraz = combinar(inst, METODO_VORAZ, [ids[j] for j in elegidos_voraz], a_g, tabla)
    aviso = (f"la cobertura exacta llegó al tope de {limite_nodos} nodos sin probar el óptimo "
             f"(mejor costo hallado: {cobertura['costo']}); se reporta solo el voraz y la comparación "
             "contra a* no se hizo")
    return {
        "aplica": True,
        "factible": voraz["factible"],
        "presupuesto_conjunto": B,
        "exacto": {"metodo": METODO_EXACTO, "ejecutado": False, "factible": False, "mensaje": aviso},
        "voraz": voraz,
        "comparacion": {"a_estrella": None, "a_g": a_g, "diferencia_auditoria": None, "perdida_duracion": None,
                        "situacion": "comparación contra a* no hecha (la cobertura exacta no terminó)",
                        "cota_perdida": None},
    }


def _resumen_cota(inst, delta, perdida):
    cota, rho, d_max = cota_perdida(inst, delta)
    return {"rho_max": str(rho), "delta": delta, "d_max": d_max, "valor": round(float(cota), 4),
            "se_cumple": perdida <= cota}


def _traza_tabla(tabla, a_estrella, a_g, B):
    """Última fila DP[n][·] y la tabla de ahorro según lo que cueste auditar (de a* hacia arriba)."""
    fila = tabla[-1]
    costos = range(a_estrella, B + 1)
    return {
        "dimension": {"filas": len(tabla), "columnas": len(fila)},
        "ultima_fila": fila,
        "lectura": {"exacto": {"columna": B - a_estrella, "ahorro": fila[B - a_estrella]},
                    "voraz": {"columna": B - a_g, "ahorro": fila[B - a_g]} if a_g <= B else None},
        "ahorro_segun_costo_auditoria": [
            {"costo_auditoria": a, "presupuesto_aceleracion": B - a, "ahorro": fila[B - a]}
            for a in costos[:LIMITE_FILAS_TRAZA]
        ],
    }
