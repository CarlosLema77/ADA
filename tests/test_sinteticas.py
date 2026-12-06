"""Pruebas de los generadores de instancias sintéticas (E40)."""

import json

import pytest

from ada import aceleracion, auditoria, conjunta, dag, ponderada, sinteticas, variante3
from ada.entrada import leer_instancia


def candidatos(caso):
    inst = leer_instancia(caso)
    ids, conjuntos = auditoria.construir_candidatos(inst)
    return inst, conjuntos


# ---------------------------------------------------------------- reproducibilidad


@pytest.mark.parametrize(
    "generar",
    [
        lambda s: sinteticas.cadena(30, 100, s),
        lambda s: sinteticas.capas(30, 4, s),
        lambda s: sinteticas.cobertura_al_azar(30, 12, s),
        lambda s: sinteticas.ramas(30, 4, s),
        lambda s: sinteticas.cadena_con_cobertura(30, 12, s, 60),
    ],
)
def test_misma_semilla_misma_instancia_y_otra_semilla_otra(generar):
    assert json.dumps(generar(7)) == json.dumps(generar(7))
    assert json.dumps(generar(7)) != json.dumps(generar(8))


def test_la_semilla_no_depende_del_azar_global():
    import random

    random.seed(1)
    a = sinteticas.cobertura_al_azar(20, 10, 3)
    random.seed(999)
    random.random()
    assert sinteticas.cobertura_al_azar(20, 10, 3) == a


# ---------------------------------------------------------------- todas se leen sin errores ni advertencias


@pytest.mark.parametrize(
    "caso",
    [
        sinteticas.cadena(1, 0, 1),
        sinteticas.cadena(50, 300, 2, r=5),
        sinteticas.capas(1, 3, 1),
        sinteticas.capas(40, 5, 3),
        sinteticas.cobertura_al_azar(1, 1, 1),
        sinteticas.cobertura_al_azar(3, 40, 2),
        sinteticas.cobertura_al_azar(60, 25, 4, d=7),
        sinteticas.peor_caso_voraz(1, 1),
        sinteticas.peor_caso_voraz(9, 30),
        sinteticas.familia_adversa_cardinal(5),
        sinteticas.familia_adversa_ponderada(5),
        sinteticas.ramas(3, 1, 1),
        sinteticas.ramas(40, 6, 2),
        sinteticas.cadena_con_cobertura(1, 1, 1, 5),
        sinteticas.cadena_con_cobertura(40, 15, 3, 80, B=20),
    ],
)
def test_toda_instancia_generada_es_valida_y_factible(caso):
    inst, conjuntos = candidatos(caso)
    assert inst.advertencias == []
    assert inst.costos_auditoria is not None
    assert auditoria.categorias_sin_cubrir(inst.r, conjuntos) == []
    json.dumps(caso)  # se puede guardar como archivo


# ---------------------------------------------------------------- forma de cada familia


def test_cadena():
    inst = leer_instancia(sinteticas.cadena(40, 120, 5, t_max=30, c_max=9))
    assert inst.n == 40 and len(inst.aristas) == 39 and inst.B == 120
    assert all(0 <= e.d <= e.t <= 30 and 1 <= e.c <= 9 for e in inst.etapas)
    salida, _ = aceleracion.resolver(inst, traza_completa=False)
    assert salida["metodo"] == "programacion_dinamica_cadena"


def test_capas_es_aciclico_y_cada_etapa_tiene_quien_la_preceda():
    inst = leer_instancia(sinteticas.capas(23, 4, 9, densidad=0.2))  # leer ya revisa que no haya ciclos
    assert inst.n == 23 and len(inst.orden) == 23
    capa = {e.id: k // 4 for k, e in enumerate(inst.etapas)}
    assert {b for _, b in inst.aristas} == {e.id for e in inst.etapas[4:]}  # todas menos la primera capa
    assert all(capa[b] == capa[a] + 1 for a, b in inst.aristas)  # solo entre capas vecinas


def test_cobertura_al_azar_respeta_d():
    inst, conjuntos = candidatos(sinteticas.cobertura_al_azar(200, 30, 11, d=4, costo_max=7))
    assert inst.n == 200 and inst.r == 30
    assert all(1 <= len(S) <= 4 for S in conjuntos)  # con 200 candidatos siempre hay espacio
    assert all(1 <= a <= 7 for a in inst.costos_auditoria)


@pytest.mark.parametrize("n, r", [(1, 1), (1, 9), (5, 2), (10, 6), (4, 10), (30, 20), (7, 7)])
def test_peor_caso_hace_min_n_u_vueltas_en_los_dos_voraces(n, r):
    inst, conjuntos = candidatos(sinteticas.peor_caso_voraz(n, r))
    vueltas = min(n, r - r // 2)
    assert len(auditoria.voraz(r, conjuntos)[0]) == vueltas
    assert ponderada.voraz_ponderado(r, conjuntos, inst.costos_auditoria)[0] == list(range(vueltas))


class ListaQueCuenta(list):
    """Lista que cuenta cuántas veces se recorre cada elemento (para contar el ciclo interno)."""

    contador = 0

    def __iter__(self):
        for x in list.__iter__(self):
            ListaQueCuenta.contador += 1
            yield x


@pytest.mark.parametrize("n, r", [(10, 6), (4, 10), (30, 20), (1, 1)])
def test_el_trabajo_del_peor_caso_coincide_con_la_formula(n, r):
    _, conjuntos = candidatos(sinteticas.peor_caso_voraz(n, r))
    contados = [ListaQueCuenta(S) for S in conjuntos]
    ListaQueCuenta.contador = 0
    auditoria.voraz(r, contados, con_traza=False)
    partes = sinteticas.trabajo_voraz_peor_caso(n, r)
    assert ListaQueCuenta.contador == partes["total"]
    assert partes["total"] == partes["factibilidad"] + partes["revision"] + partes["marcado"]


def test_el_trabajo_del_peor_caso_crece_como_n_r_min_n_r():
    for n, r in [(40, 20), (80, 20), (20, 40), (20, 80), (60, 60)]:
        trabajo = sinteticas.trabajo_voraz_peor_caso(n, r)["revision"]
        cota = n * r * min(n, r)
        assert cota / 16 <= trabajo <= cota  # Θ(n·r·min(n,r)) con constantes chicas


@pytest.mark.parametrize("m", [3, 4, 5, 6])
def test_familia_adversa_cardinal(m):
    inst, conjuntos = candidatos(sinteticas.familia_adversa_cardinal(m))
    assert len(auditoria.voraz(inst.r, conjuntos)[0]) == m - 1
    assert auditoria.optimo_exacto(inst.r, conjuntos)[0] == 2
    d = max(len(S) for S in conjuntos)
    assert m - 1 <= sinteticas.H(d) * 2  # la cota se cumple, pero la razón crece con m


@pytest.mark.parametrize("k", [2, 3, 6, 8])
def test_familia_adversa_ponderada_paga_H_k_veces_el_optimo(k):
    inst, conjuntos = candidatos(sinteticas.familia_adversa_ponderada(k))
    a = inst.costos_auditoria
    elegidos, _ = ponderada.voraz_ponderado(inst.r, conjuntos, a)
    L = a[-1] - 1
    assert elegidos == list(range(k)) and sum(a[j] for j in elegidos) == L * sinteticas.H(k)
    assert ponderada.cobertura_exacta(inst.r, conjuntos, a)["costo"] == L + 1


@pytest.mark.parametrize("n, k", [(3, 1), (7, 2), (12, 5), (40, 6)])
def test_ramas_tiene_la_forma_que_resuelve_la_dp_por_ramas(n, k):
    inst = leer_instancia(sinteticas.ramas(n, k, 4))
    forma = dag.ramas_sin_cruce(inst.sucesores)
    if k == 1:  # una sola rama es una cadena: así la reconoce dag.ramas_sin_cruce
        assert forma == {"inicio": list(range(n)), "ramas": [], "fin": []}
        return
    assert len(forma["inicio"]) == 1 and len(forma["fin"]) == 1 and len(forma["ramas"]) == k
    assert sorted(len(r) for r in forma["ramas"]) == sorted(len(range(i, n - 2, k)) for i in range(k))
    if n <= 12:
        metodo, _ = variante3.exacto(inst)
        assert metodo == variante3.METODO_RAMAS


def test_ramas_y_gray_dan_el_mismo_optimo():
    for semilla in range(5):
        inst = leer_instancia(sinteticas.ramas(12, 3, semilla))
        t, c, d, B, suc, ids = variante3._datos(inst)
        por_ramas = variante3.exacto_ramas(t, c, d, B, suc, ids)
        por_gray = variante3.exacto_enumeracion(t, c, d, B, suc, ids)
        assert por_ramas.duracion == por_gray.duracion


def test_cadena_con_cobertura_es_un_caso_de_la_variante_2():
    caso = sinteticas.cadena_con_cobertura(25, 10, 6, 70)
    assert "presupuesto_aceleracion_B" not in caso["parametros"]
    inst = leer_instancia(caso)
    assert inst.B is None and inst.B_conjunto == 70 and inst.n == 25 and inst.r == 10
    salida, _ = conjunta.resolver(inst)
    assert salida["aplica"] and salida["comparacion"]["a_estrella"] <= salida["comparacion"]["a_g"]
    con_B = leer_instancia(sinteticas.cadena_con_cobertura(25, 10, 6, 70, B=15))
    assert con_B.B == 15 and con_B.B_conjunto == 70
    assert [e.completa for e in con_B.etapas] == [e.completa for e in inst.etapas]  # B no cambia lo demás


def test_cadena_con_cobertura_comparte_la_cobertura_con_cobertura_al_azar():
    """Las dos usan el mismo generador interno de coberturas: mismas reglas (factible, tamaño 1..d)."""
    inst = leer_instancia(sinteticas.cadena_con_cobertura(200, 30, 11, 50, d=4, costo_max=7))
    _, conjuntos = auditoria.construir_candidatos(inst)
    assert auditoria.categorias_sin_cubrir(inst.r, conjuntos) == []
    assert all(1 <= len(S) <= 4 for S in conjuntos) and all(1 <= a <= 7 for a in inst.costos_auditoria)


@pytest.mark.parametrize("llamada", [
    lambda: sinteticas.peor_caso_voraz(0, 3),
    lambda: sinteticas.familia_adversa_cardinal(2),
    lambda: sinteticas.familia_adversa_ponderada(1),
    lambda: sinteticas.ramas(3, 2, 1),
    lambda: sinteticas.ramas(5, 0, 1),
    lambda: sinteticas._caso("x", [1], [1], [0], None, [], [[0]], 1),
])
def test_parametros_fuera_de_rango(llamada):
    with pytest.raises(ValueError):
        llamada()


# ---------------------------------------------------------------- hallazgos de la batería del bloque 2


def test_cadena_con_mas_categorias_que_etapas_sigue_siendo_factible():
    inst, conjuntos = candidatos(sinteticas.cadena(3, 10, 5, r=8))
    assert inst.r == 8 and auditoria.categorias_sin_cubrir(inst.r, conjuntos) == []


@pytest.mark.parametrize("llamada", [
    lambda: sinteticas.cadena(0, 5, 1),
    lambda: sinteticas.cadena(3, -1, 1),
    lambda: sinteticas.cadena(3, 5, 1, r=0),
    lambda: sinteticas.capas(0, 3, 1),
    lambda: sinteticas.capas(5, 0, 1),
    lambda: sinteticas.capas(5, 2, 1, densidad=1.5),
    lambda: sinteticas.ramas(6, 2, 1, B=-1),
    lambda: sinteticas.cobertura_al_azar(0, 3, 1),
    lambda: sinteticas.cobertura_al_azar(3, 0, 1),
    lambda: sinteticas.cobertura_al_azar(3, 3, 1, d=0),
    lambda: sinteticas.cobertura_al_azar(3, 3, 1, costo_max=0),
    lambda: sinteticas.cadena_con_cobertura(0, 3, 1, 10),
    lambda: sinteticas.cadena_con_cobertura(3, 3, 1, -1),
])
def test_parametros_invalidos_dan_value_error_claro(llamada):
    with pytest.raises(ValueError, match="fuera de rango"):
        llamada()


@pytest.mark.parametrize("semilla", range(20))
def test_al_rellenar_cobertura_al_azar_solo_se_pasa_de_d_si_todos_estan_llenos(semilla):
    # al principio varios candidatos pueden repetir categoría y gastar cupo: a veces hay que pasarse de d,
    # pero solo cuando ya no queda ningún candidato con espacio
    for n, r, d in ((10, 20, 2), (6, 30, 3), (25, 40, 2)):
        _, conjuntos = candidatos(sinteticas.cobertura_al_azar(n, r, semilla, d=d))
        tamanos = [len(S) for S in conjuntos]
        assert max(tamanos) <= d or min(tamanos) >= d
