"""Verificadores independientes de las soluciones.

No usan los módulos de los algoritmos ni el lector de casos: releen el JSON original con su propio
código mínimo y recalculan todo desde cero. Si el algoritmo se equivoca en una cuenta, aquí aparece.
"""

import json
from itertools import combinations
from math import comb


def _cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        raw = json.load(f)
    etapas = raw.get("etapas", raw.get("estaciones"))
    flujo = raw.get("flujo", raw.get("caminos", []))
    aristas = []
    for a in flujo:
        if isinstance(a, dict):
            o = a.get("origen", a.get("desde"))
            de = a.get("destino", a.get("hasta"))
        else:
            o, de = a
        aristas.append((o, de))
    return raw, etapas, aristas


def _duracion(ids, t, aristas, pesos_extra=None):
    """Camino más largo por recursión con memoria (otra implementación distinta a la del algoritmo)."""
    preds = {i: [] for i in ids}
    for o, de in aristas:
        preds[de].append(o)
    memo = {}

    def fin(i):
        if i not in memo:
            memo[i] = pesos_extra[i] + max((fin(p) for p in preds[i]), default=0)
        return memo[i]

    import sys

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 4 * len(ids) + 1000))
    return max(fin(i) for i in ids)


def verificar_parte1(ruta_json, salida, exhaustivo_hasta=20):
    """Comprueba la salida de la Parte 1. Devuelve un diccionario con cada chequeo y un 'ok' global."""
    raw, etapas, aristas = _cargar(ruta_json)
    B = raw["parametros"]["presupuesto_aceleracion_B"]
    ids = [e["id"] for e in etapas]
    t = {e["id"]: e["duracion_normal"] for e in etapas}
    c = {e["id"]: e["costo_aceleracion"] for e in etapas}
    d = {e["id"]: e["reduccion_tiempo_si_acelera"] for e in etapas}

    acel = salida["etapas_aceleradas"]
    chequeos = {}
    chequeos["ids_validos_sin_repetidos"] = all(a in t for a in acel) and len(set(acel)) == len(acel)
    if not chequeos["ids_validos_sin_repetidos"]:
        return {"ok": False, "chequeos": chequeos}

    costo = sum(c[a] for a in acel)
    chequeos["costo_recalculado"] = costo
    chequeos["respeta_presupuesto"] = costo <= B
    chequeos["costo_coincide_con_la_salida"] = costo == salida["costo_usado"]

    normal = _duracion(ids, t, aristas, dict(t))
    final = _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in acel else 0) for i in ids})
    chequeos["duracion_sin_acelerar_recalculada"] = normal
    chequeos["duracion_final_recalculada"] = final
    chequeos["duraciones_coinciden_con_la_salida"] = (
        normal == salida["duracion_sin_acelerar"] and final == salida["duracion_final"]
    )
    chequeos["ahorro_coincide"] = normal - final == salida["ahorro"]

    # ¿es óptima? Enumeración exhaustiva solo cuando el tamaño lo permite.
    candidatas = [i for i in ids if d[i] > 0 and c[i] <= B]
    entradas = {i: 0 for i in ids}
    salidas = {i: 0 for i in ids}
    for o, de in aristas:
        salidas[o] += 1
        entradas[de] += 1
    cadena = len(aristas) == len(ids) - 1 and all(v <= 1 for v in entradas.values()) and all(
        v <= 1 for v in salidas.values()
    )
    optimo = None
    if cadena and len(candidatas) <= exhaustivo_hasta + 4:
        # código Gray: cada paso cambia una sola etapa, así que la actualización es O(1)
        m = len(candidatas)
        total = sum(t.values())
        mejor = total
        costo_a = ahorro_a = 0
        estado = [0] * m
        for paso in range(1, 1 << m):
            k = (paso & -paso).bit_length() - 1
            i = candidatas[k]
            if estado[k]:
                estado[k] = 0
                costo_a -= c[i]
                ahorro_a -= d[i]
            else:
                estado[k] = 1
                costo_a += c[i]
                ahorro_a += d[i]
            if costo_a <= B and total - ahorro_a < mejor:
                mejor = total - ahorro_a
        optimo = mejor
    elif len(candidatas) <= 14:
        mejor = normal
        for tam in range(1, len(candidatas) + 1):
            for sub in combinations(candidatas, tam):
                if sum(c[i] for i in sub) <= B:
                    dur = _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in sub else 0) for i in ids})
                    mejor = min(mejor, dur)
        optimo = mejor
    if optimo is None:
        chequeos["optimalidad"] = "no verificada (instancia demasiado grande para enumerar)"
        optima = True
    else:
        chequeos["duracion_optima_por_enumeracion"] = optimo
        chequeos["es_optima"] = optimo == final
        optima = optimo == final

    ok = (
        chequeos["respeta_presupuesto"]
        and chequeos["costo_coincide_con_la_salida"]
        and chequeos["duraciones_coinciden_con_la_salida"]
        and chequeos["ahorro_coincide"]
        and optima
    )
    return {"ok": bool(ok), "chequeos": chequeos}


def verificar_parte2(ruta_json, salida, exhaustivo_hasta=22):
    """Comprueba la salida de la Parte 2: cada etapa es un candidato con su lista de riesgos."""
    raw, etapas, _ = _cargar(ruta_json)
    universo = [x["id"] if isinstance(x, dict) else x for x in raw.get("categorias_riesgo", [])]
    por_id = {e["id"]: set(e.get("riesgos_cubiertos_auditoria_completa", [])) for e in etapas}
    chequeos = {}
    elegidos = salida["interacciones_elegidas"]
    if not universo:
        universo = sorted(set().union(*por_id.values()))
    chequeos["ids_validos_sin_repetidos"] = all(e in por_id for e in elegidos) and len(set(elegidos)) == len(elegidos)
    if not chequeos["ids_validos_sin_repetidos"]:
        return {"ok": False, "chequeos": chequeos}
    cubiertas = set().union(*[por_id[e] for e in elegidos]) if elegidos else set()
    faltan = [u for u in universo if u not in cubiertas]
    chequeos["categorias_sin_cubrir"] = faltan
    chequeos["cubre_todas"] = not faltan
    chequeos["tamano_coincide"] = len(elegidos) == salida["tamano"]

    ids = [e["id"] for e in etapas]
    optimo = None
    if len(ids) <= exhaustivo_hasta and not faltan:
        for k in range(1, len(ids) + 1):
            if any(set().union(*[por_id[i] for i in sub]) >= set(universo) for sub in combinations(ids, k)):
                optimo = k
                break
    if optimo is not None:
        chequeos["optimo_por_enumeracion"] = optimo
        chequeos["brecha_voraz_menos_optimo"] = len(elegidos) - optimo
        d = max((len(s) for s in por_id.values()), default=1) or 1
        H = sum(1 / i for i in range(1, d + 1))
        chequeos["cota_H(d)*optimo"] = round(H * optimo, 4)
        chequeos["cumple_la_cota_de_aproximacion"] = len(elegidos) <= H * optimo + 1e-9
    else:
        chequeos["optimo_por_enumeracion"] = "no calculado (instancia grande o infactible)"
    ok = chequeos["cubre_todas"] and chequeos["tamano_coincide"]
    if optimo is not None:
        ok = ok and chequeos["cumple_la_cota_de_aproximacion"]
    return {"ok": bool(ok), "chequeos": chequeos}


def _costos_auditoria(etapas):
    """a_j de cada etapa leído aparte: variación 'completa' o, si no está, 'costo_auditoria'."""
    costos = {}
    for e in etapas:
        a = None
        variaciones = e.get("variaciones_auditoria")
        for v in variaciones if isinstance(variaciones, list) else []:
            if isinstance(v, dict) and v.get("id") == "completa" and "costo" in v:
                a = v["costo"]
                break
        if a is None:
            a = e.get("costo_auditoria")
        costos[e["id"]] = a
    return costos


def _costo_minimo_por_mascaras(r, mascaras, costos):
    """Óptimo por programación dinámica sobre las categorías cubiertas: O(2^r · n).

    mejor[S] = costo mínimo para cubrir al menos las categorías de S. Es un método distinto a la
    ramificación y acotamiento del algoritmo, así que sirve para contrastarla.
    """
    mejor = [None] * (1 << r)
    mejor[0] = 0
    for S in range(1 << r):
        b = mejor[S]
        if b is None:
            continue
        for m, a in zip(mascaras, costos):
            T = S | m
            if T != S and (mejor[T] is None or b + a < mejor[T]):
                mejor[T] = b + a
    return mejor[(1 << r) - 1]


def _costo_minimo_por_subconjuntos(r, mascaras, costos):
    """Óptimo probando los 2^n subconjuntos de candidatos (unión y costo incrementales)."""
    n = len(mascaras)
    todo = (1 << r) - 1
    union = [0] * (1 << n)
    costo = [0] * (1 << n)
    mejor = None
    for s in range(1, 1 << n):
        bajo = s & -s
        j = bajo.bit_length() - 1
        union[s] = union[s ^ bajo] | mascaras[j]
        costo[s] = costo[s ^ bajo] + costos[j]
        if union[s] == todo and (mejor is None or costo[s] < mejor):
            mejor = costo[s]
    return mejor


def verificar_variante1(ruta_json, salida, limite_operaciones=3_000_000):
    """Comprueba la salida de la variante 1 (voraz ponderado y cobertura exacta de costo mínimo).

    Para cada solución: ids válidos, cubre todas las categorías y el costo coincide. Si el tamaño lo
    permite calcula el óptimo por su cuenta y revisa que el exacto lo alcance (si dice estar probado)
    y que el voraz cumpla costo <= H(d) · óptimo (con fracciones exactas).
    """
    from fractions import Fraction

    raw, etapas, _ = _cargar(ruta_json)
    universo = [x["id"] if isinstance(x, dict) else x for x in raw.get("categorias_riesgo", [])]
    por_id = {e["id"]: set(e.get("riesgos_cubiertos_auditoria_completa", [])) for e in etapas}
    if not universo:
        universo = sorted(set().union(*por_id.values()))
    costos = _costos_auditoria(etapas)
    chequeos = {}
    ok = True
    for nombre in ("voraz", "exacto"):
        sol = salida[nombre]
        elegidos = sol["interacciones_elegidas"]
        c = {}
        c["ids_validos_sin_repetidos"] = all(e in por_id for e in elegidos) and len(set(elegidos)) == len(elegidos)
        if not c["ids_validos_sin_repetidos"]:
            chequeos[nombre] = c
            ok = False
            continue
        cubiertas = set().union(*[por_id[e] for e in elegidos]) if elegidos else set()
        c["categorias_sin_cubrir"] = [u for u in universo if u not in cubiertas]
        c["cubre_todas"] = not c["categorias_sin_cubrir"]
        c["costo_recalculado"] = sum(costos[e] for e in elegidos)
        c["costo_coincide_con_la_salida"] = c["costo_recalculado"] == sol["costo_total"]
        c["tamano_coincide"] = len(elegidos) == sol["tamano"]
        ok = ok and c["cubre_todas"] and c["costo_coincide_con_la_salida"] and c["tamano_coincide"]
        chequeos[nombre] = c
    if not all(chequeos[x]["ids_validos_sin_repetidos"] for x in ("voraz", "exacto")):
        return {"ok": False, "chequeos": chequeos}

    # óptimo calculado aparte, por el método más barato que quepa en el límite
    indice = {u: k for k, u in enumerate(universo)}
    ids = [e["id"] for e in etapas]
    mascaras = [sum(1 << indice[x] for x in por_id[i] if x in indice) for i in ids]
    a = [costos[i] for i in ids]
    r, n = len(universo), len(ids)
    optimo, metodo = None, None
    if (1 << r) * n <= limite_operaciones:
        optimo, metodo = _costo_minimo_por_mascaras(r, mascaras, a), "programacion_dinamica_sobre_categorias"
    elif n <= 20:
        optimo, metodo = _costo_minimo_por_subconjuntos(r, mascaras, a), "enumeracion_de_subconjuntos"
    if optimo is None:
        chequeos["optimo"] = "no calculado (instancia demasiado grande para un método exhaustivo)"
        return {"ok": bool(ok), "chequeos": chequeos}

    chequeos["optimo"] = optimo
    chequeos["metodo_del_optimo"] = metodo
    exacto = salida["exacto"]
    chequeos["exacto"]["no_baja_del_optimo"] = chequeos["exacto"]["costo_recalculado"] >= optimo
    if exacto.get("optimo_probado"):
        chequeos["exacto"]["es_optimo"] = chequeos["exacto"]["costo_recalculado"] == optimo
    else:
        chequeos["exacto"]["es_optimo"] = "el algoritmo no lo declara probado (llegó al tope de nodos)"
    d = max((len(s) for s in por_id.values()), default=1) or 1
    H = sum((Fraction(1, i) for i in range(1, d + 1)), Fraction(0))
    costo_voraz = chequeos["voraz"]["costo_recalculado"]
    chequeos["voraz"]["cota_H(d)*optimo"] = round(float(H * optimo), 4)
    chequeos["voraz"]["cumple_la_cota_de_aproximacion"] = optimo <= costo_voraz <= H * optimo
    ok = (
        ok
        and chequeos["exacto"]["no_baja_del_optimo"]
        and chequeos["exacto"]["es_optimo"] is not False
        and chequeos["voraz"]["cumple_la_cota_de_aproximacion"]
    )
    return {"ok": bool(ok), "chequeos": chequeos}


def verificar_variante3(ruta_json, salida, exhaustivo_hasta=16):
    """Comprueba la salida de la variante 3 (exacto y heurística sobre un DAG).

    Para cada solución: ids válidos, costo <= B y coincide, duración recalculada con la ruta más
    larga propia del verificador. La heurística no puede ganarle al exacto. Con pocas candidatas
    (d > 0 y c <= B) calcula el óptimo probando todos los subconjuntos.
    """
    raw, etapas, aristas = _cargar(ruta_json)
    B = raw["parametros"]["presupuesto_aceleracion_B"]
    ids = [e["id"] for e in etapas]
    t = {e["id"]: e["duracion_normal"] for e in etapas}
    c = {e["id"]: e["costo_aceleracion"] for e in etapas}
    d = {e["id"]: e["reduccion_tiempo_si_acelera"] for e in etapas}

    normal = _duracion(ids, t, aristas, dict(t))
    chequeos = {"duracion_sin_acelerar_recalculada": normal}
    ok = normal == salida["duracion_sin_acelerar"]
    for nombre in ("exacto", "heuristica"):
        sol = salida[nombre]
        if not sol["ejecutado"]:
            chequeos[nombre] = {"nota": "no se ejecutó: " + sol.get("aviso", "")}
            continue
        acel = sol["etapas_aceleradas"]
        ch = {"ids_validos_sin_repetidos": all(a in t for a in acel) and len(set(acel)) == len(acel)}
        chequeos[nombre] = ch
        if not ch["ids_validos_sin_repetidos"]:
            ok = False
            continue
        ch["costo_recalculado"] = sum(c[a] for a in acel)
        ch["respeta_presupuesto"] = ch["costo_recalculado"] <= B
        ch["costo_coincide_con_la_salida"] = ch["costo_recalculado"] == sol["costo_usado"]
        ch["duracion_final_recalculada"] = _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in acel else 0) for i in ids})
        ch["duracion_coincide_con_la_salida"] = ch["duracion_final_recalculada"] == sol["duracion_final"]
        ok = ok and ch["respeta_presupuesto"] and ch["costo_coincide_con_la_salida"] and ch["duracion_coincide_con_la_salida"]

    ex = salida["exacto"]
    if not ex["ejecutado"] or not all(chequeos[x].get("ids_validos_sin_repetidos") for x in ("exacto", "heuristica")):
        chequeos["optimalidad"] = "no verificada (el exacto no se ejecutó o hay ids inválidos)"
        return {"ok": bool(ok), "chequeos": chequeos}

    chequeos["heuristica_no_mejora_al_exacto"] = (
        chequeos["heuristica"]["duracion_final_recalculada"] >= chequeos["exacto"]["duracion_final_recalculada"]
    )
    ok = ok and chequeos["heuristica_no_mejora_al_exacto"]
    if "enumeracion" in salida:  # la enumeración de respaldo debe dar la misma duración que el exacto
        enum = salida["enumeracion"]
        acel = enum["etapas_aceleradas"]
        validos = all(a in t for a in acel) and len(set(acel)) == len(acel)
        duracion = _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in acel else 0) for i in ids}) if validos else None
        chequeos["enumeracion"] = {
            "respeta_presupuesto": validos and sum(c[a] for a in acel) <= B,
            "duracion_final_recalculada": duracion,
            "misma_duracion_que_el_exacto": duracion == chequeos["exacto"]["duracion_final_recalculada"],
        }
        ok = ok and all(chequeos["enumeracion"][k] for k in ("respeta_presupuesto", "misma_duracion_que_el_exacto"))
    candidatas = [i for i in ids if d[i] > 0 and c[i] <= B]
    if len(candidatas) > exhaustivo_hasta:
        chequeos["optimalidad"] = "no verificada (demasiadas etapas candidatas para enumerar)"
        return {"ok": bool(ok), "chequeos": chequeos}
    mejor = normal
    for tam in range(1, len(candidatas) + 1):
        for sub in combinations(candidatas, tam):
            if sum(c[i] for i in sub) <= B:
                mejor = min(mejor, _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in sub else 0) for i in ids}))
    chequeos["duracion_optima_por_enumeracion"] = mejor
    chequeos["exacto_es_optimo"] = mejor == chequeos["exacto"]["duracion_final_recalculada"]
    ok = ok and chequeos["exacto_es_optimo"]
    return {"ok": bool(ok), "chequeos": chequeos}


def _ahorro_maximo_cadena(c, d, presupuesto):
    """Mochila 0/1 en una dimensión (independiente de la DP de la Parte 1)."""
    mejor = [0] * (presupuesto + 1)
    for ci, di in zip(c, d):
        for b in range(presupuesto, ci - 1, -1):
            mejor[b] = max(mejor[b], mejor[b - ci] + di)
    return mejor[presupuesto]


def verificar_variante2(ruta_json, salida, limite_operaciones=3_000_000, exhaustivo_hasta=16):
    """Comprueba la salida de la variante 2 (un solo presupuesto para auditar y acelerar).

    Para cada solución factible: la auditoría cubre todo y su costo coincide; lo acelerado cabe en
    B − costo de auditoría; el costo total cabe en B y la duración recalculada coincide. El voraz no
    le gana al exacto. Si el tamaño lo permite calcula el óptimo aparte: a* por máscaras de categorías
    y la mejor aceleración con B − a* (mochila si es cadena, enumeración si hay pocas candidatas).
    """
    raw, etapas, aristas = _cargar(ruta_json)
    B = raw["parametros"]["presupuesto_conjunto_aceleracion_y_auditoria"]
    universo = [x["id"] if isinstance(x, dict) else x for x in raw.get("categorias_riesgo", [])]
    cubre = {e["id"]: set(e.get("riesgos_cubiertos_auditoria_completa", [])) for e in etapas}
    if not universo:
        universo = sorted(set().union(*cubre.values()))
    a = _costos_auditoria(etapas)
    ids = [e["id"] for e in etapas]
    t = {e["id"]: e["duracion_normal"] for e in etapas}
    c = {e["id"]: e["costo_aceleracion"] for e in etapas}
    d = {e["id"]: e["reduccion_tiempo_si_acelera"] for e in etapas}

    chequeos, ok = {}, True
    for nombre in ("exacto", "voraz"):
        sol = salida[nombre]
        if sol.get("ejecutado") is False:
            chequeos[nombre] = {"nota": sol.get("mensaje", "no se hizo")}
            continue
        if not sol["factible"]:
            ch = {"costo_auditoria_recalculado": sum(a.get(i, 0) for i in sol["auditoria"]["interacciones"])}
            ch["de_verdad_no_cabe"] = ch["costo_auditoria_recalculado"] > B
            ok = ok and ch["de_verdad_no_cabe"]
            chequeos[nombre] = ch
            continue
        auditadas = sol["auditoria"]["interacciones"]
        aceleradas = sol["aceleracion"]["etapas_aceleradas"]
        ch = {"ids_validos_sin_repetidos": all(i in t for i in auditadas + aceleradas)
              and len(set(auditadas)) == len(auditadas) and len(set(aceleradas)) == len(aceleradas)}
        chequeos[nombre] = ch
        if not ch["ids_validos_sin_repetidos"]:
            ok = False
            continue
        cubiertas = set().union(*[cubre[i] for i in auditadas]) if auditadas else set()
        ch["cubre_todas"] = all(u in cubiertas for u in universo)
        ch["costo_auditoria_recalculado"] = sum(a[i] for i in auditadas)
        ch["costo_aceleracion_recalculado"] = sum(c[i] for i in aceleradas)
        ch["costo_total_recalculado"] = ch["costo_auditoria_recalculado"] + ch["costo_aceleracion_recalculado"]
        ch["costos_coinciden_con_la_salida"] = (
            ch["costo_auditoria_recalculado"] == sol["auditoria"]["costo"]
            and ch["costo_total_recalculado"] == sol["costo_total"]
            and sol["presupuesto_aceleracion"] == B - ch["costo_auditoria_recalculado"]
        )
        ch["respeta_presupuesto"] = ch["costo_total_recalculado"] <= B
        ch["duracion_final_recalculada"] = _duracion(ids, t, aristas,
                                                     {i: t[i] - (d[i] if i in aceleradas else 0) for i in ids})
        ch["duracion_coincide_con_la_salida"] = ch["duracion_final_recalculada"] == sol["duracion_final"]
        ok = ok and all(ch[k] for k in ("cubre_todas", "costos_coinciden_con_la_salida", "respeta_presupuesto",
                                        "duracion_coincide_con_la_salida"))
    if not ok or not salida["exacto"]["factible"]:
        return {"ok": bool(ok), "chequeos": chequeos}
    if salida["voraz"]["factible"]:
        chequeos["voraz_no_le_gana_al_exacto"] = (
            chequeos["voraz"]["duracion_final_recalculada"] >= chequeos["exacto"]["duracion_final_recalculada"]
        )
        ok = ok and chequeos["voraz_no_le_gana_al_exacto"]

    # óptimo calculado aparte
    indice = {u: k for k, u in enumerate(universo)}
    mascaras = [sum(1 << indice[x] for x in cubre[i] if x in indice) for i in ids]
    if (1 << len(universo)) * len(ids) > limite_operaciones:
        chequeos["optimo"] = "no calculado (demasiadas categorías)"
        return {"ok": bool(ok), "chequeos": chequeos}
    a_estrella = _costo_minimo_por_mascaras(len(universo), mascaras, [a[i] for i in ids])
    resto = B - a_estrella
    normal = _duracion(ids, t, aristas, dict(t))
    cadena = len(aristas) == len(ids) - 1 and all(
        sum(1 for o, _ in aristas if o == i) <= 1 and sum(1 for _, x in aristas if x == i) <= 1 for i in ids
    )
    candidatas = [i for i in ids if d[i] > 0 and c[i] <= resto]
    if cadena:
        optimo = normal - _ahorro_maximo_cadena([c[i] for i in ids], [d[i] for i in ids], resto)
    elif len(candidatas) <= exhaustivo_hasta:
        optimo = normal
        for tam in range(1, len(candidatas) + 1):
            for sub in combinations(candidatas, tam):
                if sum(c[i] for i in sub) <= resto:
                    optimo = min(optimo, _duracion(ids, t, aristas, {i: t[i] - (d[i] if i in sub else 0) for i in ids}))
    else:
        chequeos["optimo"] = "no calculado (demasiadas etapas candidatas para enumerar)"
        return {"ok": bool(ok), "chequeos": chequeos}
    chequeos["a_estrella"] = a_estrella
    chequeos["duracion_optima"] = optimo
    exacto = salida["exacto"]
    if exacto["auditoria"].get("optimo_probado") is not False and exacto["aceleracion"].get("optimo_probado") is not False:
        chequeos["exacto_es_optimo"] = (chequeos["exacto"]["duracion_final_recalculada"] == optimo
                                        and chequeos["exacto"]["costo_auditoria_recalculado"] == a_estrella)
        ok = ok and chequeos["exacto_es_optimo"]
    else:
        chequeos["exacto_es_optimo"] = "el algoritmo no lo declara probado (llegó a un tope)"
        ok = ok and chequeos["exacto"]["duracion_final_recalculada"] >= optimo
    return {"ok": bool(ok), "chequeos": chequeos}
