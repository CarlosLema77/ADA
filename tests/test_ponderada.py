"""Pruebas de la variante 1 (cobertura de auditoría con costos a_j)."""

import random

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
