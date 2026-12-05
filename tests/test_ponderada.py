"""Pruebas de la variante 1 (cobertura de auditoría con costos a_j)."""

import random
from itertools import combinations

import pytest

from ada import auditoria, ponderada
from ada.entrada import leer_instancia
from ada.errores import InstanciaInfactible
from helpers import CASO_PROFE, caso_dict


def inst_con_costos(conjuntos, costos, r=None):
    """Instancia donde la etapa j cubre conjuntos[j] (índices de categoría) y cuesta costos[j]."""
    r = r if r is not None else max((max(s) for s in conjuntos if s), default=-1) + 1
    cats = [f"R{k + 1}" for k in range(r)]
    completas = [[cats[k] for k in s] for s in conjuntos]
    n = len(conjuntos)
    d = caso_dict([1] * n, [1] * n, [0] * n, 0, completas=completas, categorias=cats)
    for e, a in zip(d["etapas"], costos):
        e["variaciones_auditoria"][0]["costo"] = a
    return leer_instancia(d)


# ---------------------------------------------------------------- caso de la profesora


def test_caso_de_la_profesora():
    s, traza = ponderada.resolver(leer_instancia(CASO_PROFE))
    assert s["aplica"] and s["factible"] and s["cubre_todas_las_categorias"]
    assert s["interacciones_elegidas"] == ["E01", "E16", "E06", "E13"]
    assert s["costo_total"] == 27 and s["tamano"] == 4
    assert [v["costo_por_categoria_nueva"] for v in traza["vueltas"]] == ["3/2", "7/4", "8/3", "6"]
    assert traza["vueltas"][0]["empatadas_que_perdieron_por_desempate"] == ["E18"]  # E18 también da 6/4


def test_la_traza_de_cada_vuelta_es_consistente():
    inst = leer_instancia(CASO_PROFE)
    _, traza = ponderada.resolver(inst)
    costo = cubiertas = 0
    a = dict(zip([e.id for e in inst.etapas], inst.costos_auditoria))
    for v in traza["vueltas"]:
        costo += a[v["elegida"]]
        cubiertas += v["ganancia"]
        assert v["costo"] == a[v["elegida"]] and v["costo_acumulado"] == costo
        assert v["cubiertas_acumuladas"] == cubiertas == inst.r - v["faltan"]
        assert len(v["categorias_nuevas"]) == v["ganancia"]
        assert v["mejores_candidatos_de_la_vuelta"][0]["candidato"] == v["elegida"]
    assert traza["vueltas"][-1]["faltan"] == 0


# ---------------------------------------------------------------- C04: la Parte 2 no cambia


def test_el_voraz_de_la_parte_2_sigue_igual():
    s, traza = auditoria.resolver(leer_instancia(CASO_PROFE))
    assert s["interacciones_elegidas"] == ["E01", "E16", "E06", "E03"]
    assert [v["ganancia"] for v in traza["vueltas"]] == [4, 4, 3, 1]
    assert s["metodo"] == "voraz_mayor_ganancia" and "costo_total" not in s


@pytest.mark.parametrize("semilla", range(3))
def test_con_costos_iguales_elige_lo_mismo_que_el_voraz_de_la_parte_2(semilla):
    """Si todos cuestan lo mismo (a > 0), menor a/g es lo mismo que mayor g, y el desempate es el mismo.

    Con a = 0 no vale: todas las razones son 0 y gana el primero que aporte algo.
    """
    rng = random.Random(700 + semilla)
    for _ in range(300):
        r = rng.randint(1, 10)
        conj = [rng.sample(range(r), rng.randint(0, r)) for _ in range(rng.randint(1, 9))]
        if auditoria.categorias_sin_cubrir(r, conj):
            continue
        a = rng.randint(1, 9)
        assert ponderada.voraz_ponderado(r, conj, [a] * len(conj))[0] == auditoria.voraz(r, conj)[0]


# ---------------------------------------------------------------- comportamiento del voraz


def test_prefiere_lo_barato_por_categoria_aunque_cubra_menos():
    # E01 cubre las 3 categorías pero cuesta 6 (2 por categoría); E02 + E03 cubren todo por 2
    inst = inst_con_costos([[0, 1, 2], [0, 1], [2]], [6, 1, 1])
    s, traza = ponderada.resolver(inst)
    assert s["interacciones_elegidas"] == ["E02", "E03"] and s["costo_total"] == 2
    assert auditoria.resolver(inst)[0]["interacciones_elegidas"] == ["E01"]  # la Parte 2 elige otra cosa


def test_empate_de_razones_lo_gana_el_primero_en_la_entrada():
    # 4/2 y 2/1 valen lo mismo: gana E01
    s, traza = ponderada.resolver(inst_con_costos([[0, 1], [0], [1]], [4, 2, 2]))
    assert s["interacciones_elegidas"] == ["E01"]
    assert traza["vueltas"][0]["empatadas_que_perdieron_por_desempate"] == ["E02", "E03"]


def test_razones_casi_iguales_se_distinguen_sin_decimales():
    # 1000001/1000000 contra 1000000/999999: difieren en ~1e-12; con productos cruzados gana E02
    s, _ = ponderada.resolver(inst_con_costos([[0], [0]], [1000001, 1000000]))
    assert s["interacciones_elegidas"] == ["E02"]
    elegidos, _ = ponderada.voraz_ponderado(1, [[0], [0]], [10**18 + 1, 10**18])
    assert elegidos == [1]


def test_costo_cero_se_elige_primero():
    s, _ = ponderada.resolver(inst_con_costos([[0, 1, 2], [0]], [5, 0]))
    assert s["interacciones_elegidas"] == ["E02", "E01"] and s["costo_total"] == 5


def test_todo_gratis_cuesta_cero():
    s, _ = ponderada.resolver(inst_con_costos([[0], [1], [0, 1]], [0, 0, 0]))
    assert s["costo_total"] == 0 and s["interacciones_elegidas"] == ["E01", "E02"]


def test_candidato_que_no_aporta_nada_nunca_se_elige_aunque_sea_gratis():
    s, _ = ponderada.resolver(inst_con_costos([[], [0, 1]], [0, 9]))
    assert s["interacciones_elegidas"] == ["E02"]


def test_infactible_nombra_las_categorias_sin_cubrir():
    with pytest.raises(InstanciaInfactible) as e:
        ponderada.resolver(inst_con_costos([[0], [1]], [1, 1], r=4))
    assert e.value.categorias_sin_cubrir == ["R3", "R4"]


def test_sin_traza_elige_lo_mismo():
    inst = leer_instancia(CASO_PROFE)
    con, _ = ponderada.resolver(inst)
    sin, traza = ponderada.resolver(inst, con_traza=False)
    assert traza is None and sin == con


def test_sin_costos_la_variante_no_aplica():
    d = caso_dict([1, 1], [1, 1], [0, 0], 0, completas=[["R1"], ["R2"]])
    for e in d["etapas"]:
        e.pop("variaciones_auditoria")
    s, traza = ponderada.resolver(leer_instancia(d))
    assert s["aplica"] is False and "ninguna etapa" in s["motivo"] and traza is None


def test_cantidad_de_costos_distinta_es_un_error():
    with pytest.raises(ValueError, match="costos"):
        ponderada.voraz_ponderado(1, [[0], [0]], [1])


def test_numero_armonico():
    assert ponderada.numero_armonico(1) == 1
    assert str(ponderada.numero_armonico(4)) == "25/12"


# ---------------------------------------------------------------- E12 + E13: exacto y fuerza bruta


def costo_minimo_fuerza_bruta(r, conjuntos, costos):
    """Costo mínimo probando todos los subconjuntos (código aparte del algoritmo). None si es infactible."""
    todo = set(range(r))
    mejor = None
    for k in range(0, len(conjuntos) + 1):
        for sub in combinations(range(len(conjuntos)), k):
            if set().union(*[set(conjuntos[j]) for j in sub]) >= todo:
                c = sum(costos[j] for j in sub)
                if mejor is None or c < mejor:
                    mejor = c
    return mejor


def cubre(r, conjuntos, elegidos):
    return set().union(*[set(conjuntos[j]) for j in elegidos]) >= set(range(r))


def aleatorio_con_costos(rng):
    r = rng.randint(1, 10)
    n = rng.randint(1, 9)
    conj = [rng.sample(range(r), rng.randint(0, r)) for _ in range(n)]
    costos = [rng.randint(0, 12) for _ in range(n)]
    return r, conj, costos


def test_exacto_en_el_caso_de_la_profesora():
    s, traza = ponderada.resolver_exacto(leer_instancia(CASO_PROFE))
    assert s["costo_total"] == 26 and s["optimo_probado"]
    assert s["interacciones_elegidas"] == ["E11", "E12", "E13", "E14"]
    assert traza["costo_inicial_voraz"] == 27
    assert traza["mejoras_de_la_mejor_solucion"][-1]["costo"] == 26


@pytest.mark.parametrize("semilla", range(4))
def test_exacto_y_voraz_contra_fuerza_bruta(semilla):
    """Cientos de instancias al azar: el exacto da el óptimo y el voraz cumple la cota H(d)."""
    rng = random.Random(900 + semilla)
    revisadas = 0
    for _ in range(300):
        r, conj, costos = aleatorio_con_costos(rng)
        opt = costo_minimo_fuerza_bruta(r, conj, costos)
        if opt is None:
            with pytest.raises(InstanciaInfactible):
                ponderada.cobertura_exacta(r, conj, costos)
            with pytest.raises(InstanciaInfactible):
                ponderada.voraz_ponderado(r, conj, costos)
            continue
        ex = ponderada.cobertura_exacta(r, conj, costos)
        assert ex["optimo_probado"] and ex["costo"] == opt
        assert cubre(r, conj, ex["elegidos"]) and sum(costos[j] for j in ex["elegidos"]) == opt
        elegidos, _ = ponderada.voraz_ponderado(r, conj, costos)
        costo_voraz = sum(costos[j] for j in elegidos)
        d = max(len(set(S)) for S in conj)
        assert cubre(r, conj, elegidos)
        assert opt <= costo_voraz <= ponderada.numero_armonico(d) * opt  # cota exacta, sin decimales
        assert ex["costo_inicial_voraz"] == costo_voraz
        revisadas += 1
    assert revisadas > 150


def test_familia_donde_el_voraz_llega_casi_a_la_cota():
    """Ejemplo clásico: el voraz paga H(k) cuando el óptimo paga 1 + epsilon."""
    k = 6
    # candidato j < k cubre solo la categoría j y cuesta 1/(k - j) (escalado por k! para que sea entero)
    escala = 720
    conj = [[j] for j in range(k)] + [list(range(k))]
    costos = [escala // (k - j) for j in range(k)] + [escala + 1]
    elegidos, _ = ponderada.voraz_ponderado(k, conj, costos)
    assert elegidos == list(range(k))  # nunca elige el candidato grande
    costo_voraz = sum(costos[j] for j in elegidos)
    assert costo_voraz == escala * ponderada.numero_armonico(k)
    assert ponderada.cobertura_exacta(k, conj, costos)["costo"] == escala + 1
    assert costo_voraz <= ponderada.numero_armonico(k) * (escala + 1)


def test_exacto_con_empate_devuelve_la_primera_en_la_entrada():
    res = ponderada.cobertura_exacta(2, [[0, 1], [0], [1], [0, 1]], [4, 2, 2, 4])
    assert res["costo"] == 4 and res["elegidos"] == [0]


def test_exacto_con_costos_cero():
    res = ponderada.cobertura_exacta(3, [[0], [1], [2], [0, 1, 2]], [0, 0, 0, 5])
    assert res["costo"] == 0 and res["elegidos"] == [0, 1, 2]


def test_exacto_infactible_nombra_las_categorias():
    with pytest.raises(InstanciaInfactible) as e:
        ponderada.cobertura_exacta(3, [[0], [1]], [1, 1])
    assert e.value.categorias_sin_cubrir == ["2"]


def test_con_tope_de_nodos_avisa_que_no_esta_probado():
    s, traza = ponderada.resolver_exacto(leer_instancia(CASO_PROFE), limite_nodos=3)
    assert s["optimo_probado"] is False and traza["nodos_explorados"] == 3
    assert s["costo_total"] >= 26  # lo mejor que alcanzó a ver, que es válido pero no certificado


def test_exacto_nunca_es_peor_que_el_voraz_en_instancias_medianas():
    rng = random.Random(77)
    for _ in range(20):
        r, n = 18, 25
        conj = [rng.sample(range(r), rng.randint(1, 6)) for _ in range(n)]
        conj.append(list(range(r)))  # garantiza factibilidad
        costos = [rng.randint(1, 30) for _ in range(n)] + [200]
        ex = ponderada.cobertura_exacta(r, conj, costos)
        voraz = sum(costos[j] for j in ponderada.voraz_ponderado(r, conj, costos)[0])
        assert ex["optimo_probado"] and ex["costo"] <= voraz and cubre(r, conj, ex["elegidos"])


def test_exacto_sin_costos_no_aplica():
    d = caso_dict([1], [1], [0], 0, completas=[["R1"]])
    d["etapas"][0].pop("variaciones_auditoria")
    s, traza = ponderada.resolver_exacto(leer_instancia(d))
    assert s["aplica"] is False and traza is None


def test_dominancia_quita_candidatos_que_nunca_hacen_falta():
    # E01 cubre menos que E02 y cuesta más: sobra. E03 y E04 son iguales: se queda E03 (el primero)
    res = ponderada.cobertura_exacta(2, [[0], [0, 1], [1], [1]], [5, 3, 1, 1])
    assert res["candidatos_tras_dominancia"] == 2 and res["costo"] == 3 and res["elegidos"] == [1]


def test_dominancia_no_cambia_el_optimo_con_copias_y_subconjuntos():
    rng = random.Random(31)
    for _ in range(200):
        r = rng.randint(1, 6)
        base = [rng.sample(range(r), rng.randint(1, r)) for _ in range(rng.randint(1, 4))]
        conj = base + [S[: rng.randint(0, len(S))] for S in base] + [list(S) for S in base]  # subconjuntos y copias
        costos = [rng.randint(0, 6) for _ in conj]
        opt = costo_minimo_fuerza_bruta(r, conj, costos)
        if opt is None:
            continue
        res = ponderada.cobertura_exacta(r, conj, costos)
        assert res["costo"] == opt and cubre(r, conj, res["elegidos"])
        assert sum(costos[j] for j in res["elegidos"]) == opt


def test_poda_cuando_una_categoria_se_queda_sin_candidatos_permitidos():
    # Encontrada en la batería masiva: en alguna rama todos los candidatos de una categoría quedan prohibidos
    r, conj, costos = 6, [[2, 3, 0], [3, 1, 4, 0], [5, 0, 1], [5, 4, 2]], [9, 9, 4, 7]
    res = ponderada.cobertura_exacta(r, conj, costos)
    assert res["optimo_probado"] and res["costo"] == costo_minimo_fuerza_bruta(r, conj, costos)


def test_categoria_repetida_en_la_lista_no_cuenta_doble():
    # Encontrada en la batería masiva: [0, 1, 1] cubre 2 categorías, no 3
    elegidos, traza = ponderada.voraz_ponderado(2, [[0, 1, 1], [0, 1]], [5, 4])
    assert traza["vueltas"][0]["ganancia"] == 2 and elegidos == [1]  # 4/2 < 5/2


def test_con_candidatos_identicos_el_exacto_se_queda_con_el_primero():
    # E05 y E06 son iguales; el voraz paga 50 y el exacto debe mejorar con E05, no con E06
    conj = [[0], [1], [2], [3], [0, 1, 2, 3], [0, 1, 2, 3]]
    res = ponderada.cobertura_exacta(4, conj, [6, 8, 12, 24, 25, 25])
    assert res["costo_inicial_voraz"] == 50 and res["costo"] == 25 and res["elegidos"] == [4]
