"""Pruebas de src/ada/dag.py (variante 3)."""

import random

import pytest

from ada import dag
from ada.entrada import leer_instancia
from ada.errores import ErrorDeEntrada
from ada.grafo import camino_mas_largo, orden_topologico
from ada.aceleracion import ramificar_y_acotar
from helpers import CASO_PROFE, cadena_aleatoria, dag_aleatorio, duracion_dag, optimo_fuerza_bruta


def _es_ruta_valida(ruta, sucesores):
    return all(ruta[k + 1] in sucesores[ruta[k]] for k in range(len(ruta) - 1))


# ------------------------------------------------------------------ casos pequeños hechos a mano
def test_cadena_la_duracion_es_la_suma():
    r = dag.ruta_mas_larga([5, 7, 3], [[1], [2], []])
    assert r.duracion == 15 and r.ruta == [0, 1, 2]
    assert r.fin == [5, 12, 15]


def test_diamante_gana_la_rama_mas_lenta():
    # diamante 0->1->3, 0->2->3
    r = dag.ruta_mas_larga([2, 4, 9, 1], [[1, 2], [3], [3], []])
    assert r.duracion == 2 + 9 + 1
    assert r.ruta == [0, 2, 3]


def test_ramas_independientes_sin_aristas():
    r = dag.ruta_mas_larga([3, 8, 5], [[], [], []])
    assert r.duracion == 8 and r.ruta == [1]


def test_empate_entre_ramas_se_queda_con_la_primera():
    r = dag.ruta_mas_larga([1, 5, 5, 1], [[1, 2], [3], [3], []])
    assert r.duracion == 7 and r.ruta == [0, 1, 3]


def test_pesos_cero_dan_una_ruta_valida():
    sucesores = [[1], [2], []]
    r = dag.ruta_mas_larga([0, 0, 0], sucesores)
    assert r.duracion == 0 and _es_ruta_valida(r.ruta, sucesores)


def test_grafo_vacio():
    r = dag.ruta_mas_larga([], [])
    assert r.duracion == 0 and r.ruta == [] and r.orden == []


def test_una_sola_etapa():
    r = dag.ruta_mas_larga([7], [[]])
    assert r.duracion == 7 and r.ruta == [0]


# ------------------------------------------------------------------ ciclos y errores
def test_ciclo_se_detecta_y_nombra_las_etapas():
    ids = ["A", "B", "C", "D"]
    sucesores = dag.listas_de_adyacencia(ids, [("A", "B"), ("B", "C"), ("C", "B"), ("C", "D")])
    with pytest.raises(ErrorDeEntrada, match="ciclo") as error:
        dag.ruta_mas_larga([1, 1, 1, 1], sucesores, ids)
    assert "'B'" in str(error.value) and "'C'" in str(error.value) and "'A'" not in str(error.value)


def test_autociclo_se_detecta():
    with pytest.raises(ErrorDeEntrada, match="ciclo"):
        dag.ruta_mas_larga([1], [[0]])


def test_arista_a_etapa_inexistente():
    with pytest.raises(ErrorDeEntrada, match="no existe"):
        dag.listas_de_adyacencia(["A", "B"], [("A", "Z")])


def test_tamanos_que_no_cuadran():
    with pytest.raises(ValueError):
        dag.ruta_mas_larga([1, 2], [[]])


# ------------------------------------------------------------------ contador: n + m
def test_contador_es_exactamente_n_mas_m():
    rng = random.Random(30)
    for _ in range(200):
        ids, t, _, _, _, aristas = dag_aleatorio(rng, n_max=15)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        r = dag.ruta_mas_larga(t, sucesores)
        assert r.operaciones == {"etapas_procesadas": len(ids), "aristas_relajadas": len(aristas)}


def test_el_orden_es_topologico():
    rng = random.Random(31)
    for _ in range(200):
        ids, t, _, _, _, aristas = dag_aleatorio(rng, n_max=12)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        posicion = {v: k for k, v in enumerate(dag.ruta_mas_larga(t, sucesores).orden)}
        assert all(posicion[u] < posicion[v] for u in range(len(ids)) for v in sucesores[u])


# ------------------------------------------------------------------ contra fuerza bruta
def test_coincide_con_fuerza_bruta_en_grafos_al_azar():
    rng = random.Random(2026)
    for _ in range(500):
        ids, t, _, d, _, aristas = dag_aleatorio(rng, n_max=10)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        x = [rng.randint(0, 1) for _ in ids]
        aceleradas = {ids[k] for k in range(len(ids)) if x[k]}
        r = dag.duracion_con_aceleracion(t, d, x, sucesores)
        assert r.duracion == duracion_dag(ids, dict(zip(ids, t)), aristas, aceleradas, dict(zip(ids, d)))
        assert _es_ruta_valida(r.ruta, sucesores)
        assert sum(t[i] - d[i] * x[i] for i in r.ruta) == r.duracion


def test_coincide_con_el_camino_mas_largo_de_grafo():
    rng = random.Random(7)
    for _ in range(300):
        ids, t, _, _, _, aristas = dag_aleatorio(rng, n_max=12)
        orden, _, predecesores = orden_topologico(ids, aristas)
        assert dag.ruta_mas_larga(t, dag.listas_de_adyacencia(ids, aristas)).duracion == (
            camino_mas_largo(orden, predecesores, t)[0]
        )


# ------------------------------------------------------------------ caso de la profesora
def test_caso_de_la_profesora_es_una_cadena_de_501():
    inst = leer_instancia(CASO_PROFE)
    t = [e.t for e in inst.etapas]
    r = dag.ruta_mas_larga(t, inst.sucesores)
    assert r.duracion == 501 and len(r.ruta) == 20
    assert r.operaciones == {"etapas_procesadas": 20, "aristas_relajadas": 19}


def test_caso_de_la_profesora_con_su_solucion_da_446():
    inst = leer_instancia(CASO_PROFE)
    ids = [e.id for e in inst.etapas]
    aceleradas = {"E02", "E03", "E04", "E06", "E08", "E12"}
    x = [1 if i in aceleradas else 0 for i in ids]
    r = dag.duracion_con_aceleracion([e.t for e in inst.etapas], [e.d for e in inst.etapas], x, inst.sucesores)
    assert r.duracion == 446


# ==================================================================================================
# Solución exacta (código Gray)
# ==================================================================================================
def _datos_profe():
    inst = leer_instancia(CASO_PROFE)
    e = inst.etapas
    return [x.id for x in e], [x.t for x in e], [x.c for x in e], [x.d for x in e], inst.B, inst.sucesores


# ------------------------------------------------------------------ el código Gray en sí
@pytest.mark.parametrize("k", [0, 1, 2, 3, 5, 10])
def test_gray_visita_cada_subconjunto_una_sola_vez(k):
    mascara, vistas = 0, {0}
    for bit in dag.orden_gray(k):
        mascara ^= 1 << bit
        vistas.add(mascara)
    assert len(vistas) == 1 << k


def test_gray_de_tres_bits():
    assert list(dag.orden_gray(3)) == [0, 1, 0, 2, 0, 1, 0]


# ------------------------------------------------------------------ casos pequeños hechos a mano
def test_diamante_hay_que_acelerar_la_rama_lenta():
    # diamante: solo sirve acelerar la rama lenta (2)
    t, c, d = [2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0]
    s = dag.exacto_enumeracion(t, c, d, 4, [[1, 2], [3], [3], []])
    assert s.ejecutado and s.x == [0, 0, 1, 0]
    assert (s.duracion_sin_acelerar, s.duracion, s.costo) == (12, 9, 4)
    assert s.ruta_critica == [0, 1, 3] or s.ruta_critica == [0, 2, 3]


def test_empate_en_duracion_se_queda_con_el_mas_barato():
    s = dag.exacto_enumeracion([5, 5], [5, 2], [3, 3], 5, [[1], []])
    assert s.x == [0, 1] and (s.duracion, s.costo) == (7, 2)


def test_presupuesto_cero_solo_acelera_etapas_gratis():
    s = dag.exacto_enumeracion([5, 6, 7], [0, 3, 0], [2, 4, 1], 0, [[], [], []])
    assert s.candidatas == [0, 2] and s.x[1] == 0 and s.x[2] == 1
    assert s.duracion == 6 and s.costo == 0


def test_candidatas_descartan_sin_ahorro_y_las_que_no_caben():
    s = dag.exacto_enumeracion([5, 6, 7], [1, 50, 1], [0, 3, 2], 10, [[1], [2], []])
    assert s.candidatas == [2]
    assert s.subconjuntos_revisados == 2 and s.x == [0, 0, 1]


def test_sin_candidatas_devuelve_la_duracion_normal():
    s = dag.exacto_enumeracion([4, 3], [9, 9], [1, 1], 5, [[1], []])
    assert s.ejecutado and s.candidatas == [] and s.duracion == s.duracion_sin_acelerar == 7


def test_ciclo_se_detecta_tambien_en_el_exacto():
    with pytest.raises(ErrorDeEntrada, match="ciclo"):
        dag.exacto_enumeracion([1, 1], [1, 1], [1, 1], 5, [[1], [0]])


# ------------------------------------------------------------------ tope de candidatas
def test_si_hay_demasiadas_candidatas_avisa_y_no_corre():
    n = 6
    s = dag.exacto_enumeracion([5] * n, [1] * n, [2] * n, 100, [[] for _ in range(n)], limite_candidatas=4)
    assert s.ejecutado is False
    assert "6 etapas candidatas" in s.aviso and "2^6" in s.aviso
    assert s.subconjuntos_revisados == 0


def test_sin_tope_corre_igual():
    n = 6
    s = dag.exacto_enumeracion([5] * n, [1] * n, [2] * n, 100, [[] for _ in range(n)], limite_candidatas=None)
    assert s.ejecutado and s.duracion == 3 and s.subconjuntos_revisados == 64


# ------------------------------------------------------------------ contadores
def test_contadores_de_subconjuntos_y_operaciones():
    rng = random.Random(33)
    for _ in range(100):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        s = dag.exacto_enumeracion(t, c, d, B, sucesores)
        k = len(s.candidatas)
        assert s.subconjuntos_revisados == 2**k
        assert 1 <= s.subconjuntos_factibles <= 2**k
        assert s.operaciones == s.subconjuntos_factibles * (len(ids) + len(aristas))


def test_con_presupuesto_de_sobra_todos_los_subconjuntos_son_factibles():
    s = dag.exacto_enumeracion([5, 6, 7, 8], [1, 2, 3, 4], [1, 1, 1, 1], 100, [[1], [2], [3], []])
    assert s.subconjuntos_factibles == s.subconjuntos_revisados == 16
    assert s.operaciones == 16 * (4 + 3)


# ------------------------------------------------------------------ contra fuerza bruta y la Parte 1
def test_exacto_coincide_con_fuerza_bruta_en_grafos_al_azar():
    rng = random.Random(2031)
    for _ in range(300):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        td, cd, dd = dict(zip(ids, t)), dict(zip(ids, c)), dict(zip(ids, d))
        s = dag.exacto_enumeracion(t, c, d, B, dag.listas_de_adyacencia(ids, aristas))
        aceleradas = {ids[k] for k in range(len(ids)) if s.x[k]}
        assert s.duracion == optimo_fuerza_bruta(ids, td, cd, dd, B, aristas), (ids, t, c, d, B, aristas)
        assert s.costo == sum(c[k] for k in range(len(ids)) if s.x[k]) <= B
        assert s.duracion == duracion_dag(ids, td, aristas, aceleradas, dd)


def test_exacto_coincide_con_ramificacion_y_acotamiento_de_la_parte_1():
    rng = random.Random(2032)
    for _ in range(200):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=10)
        orden, _, predecesores = orden_topologico(ids, aristas)
        _, duracion_ba, _, _, probado, _ = ramificar_y_acotar(t, c, d, B, orden, predecesores)
        s = dag.exacto_enumeracion(t, c, d, B, dag.listas_de_adyacencia(ids, aristas))
        assert probado and s.duracion == duracion_ba


def test_en_cadenas_coincide_con_la_mochila():
    rng = random.Random(2033)
    for _ in range(200):
        t, c, d, B = cadena_aleatoria(rng)
        n = len(t)
        s = dag.exacto_enumeracion(t, c, d, B, [[k + 1] for k in range(n - 1)] + [[]])
        mejor = min(
            sum(t) - sum(d[k] for k in range(n) if m >> k & 1)
            for m in range(1 << n)
            if sum(c[k] for k in range(n) if m >> k & 1) <= B
        )
        assert s.duracion == mejor


def test_caso_de_la_profesora_exacto_da_446_con_costo_72():
    ids, t, c, d, B, sucesores = _datos_profe()
    s = dag.exacto_enumeracion(t, c, d, B, sucesores)
    assert s.ejecutado and len(s.candidatas) == 20
    assert (s.duracion_sin_acelerar, s.duracion, s.costo) == (501, 446, 72)


# ==================================================================================================
# Heurística de la ruta crítica
# ==================================================================================================
CASOS_PROPIOS = CASO_PROFE.parents[1] / "casos_propios"


def _resolver_caso(ruta):
    inst = leer_instancia(ruta)
    e = inst.etapas
    datos = ([x.t for x in e], [x.c for x in e], [x.d for x in e], inst.B, inst.sucesores, [x.id for x in e])
    return dag.heuristica_ruta_critica(*datos), dag.exacto_enumeracion(*datos)


def _aceleradas(x, ids):
    return [ids[k] for k in range(len(ids)) if x[k]]


def test_diamante_acelera_la_rama_lenta():
    h = dag.heuristica_ruta_critica([2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0], 4, [[1, 2], [3], [3], []])
    assert h.x == [0, 0, 1, 0] and (h.duracion_sin_acelerar, h.duracion, h.costo) == (12, 9, 4)


def test_elige_la_mejor_razon_sin_decimales():
    # razones 3/2 = 1.5 y 4/3 = 1.33: gana la primera aunque ahorre menos
    h = dag.heuristica_ruta_critica([5, 5], [2, 3], [3, 4], 3, [[1], []])
    assert h.pasos[0]["elegida"] == 0 and h.x == [1, 0]


def test_costo_cero_tiene_la_mejor_razon():
    h = dag.heuristica_ruta_critica([5, 5], [4, 0], [4, 1], 4, [[1], []])
    assert h.pasos[0]["elegida"] == 1 and h.x == [1, 1] and h.duracion == 5


def test_empate_de_razon_se_queda_con_la_primera_de_la_ruta():
    h = dag.heuristica_ruta_critica([5, 5], [2, 2], [3, 3], 2, [[1], []])
    assert h.x == [1, 0]


def test_traza_por_paso():
    h = dag.heuristica_ruta_critica([5, 12, 7], [1, 5, 3], [3, 10, 2], 5, [[1], [2], []], ["E01", "E02", "E03"])
    assert [p["elegida"] for p in h.pasos] == ["E01", "E03", None]
    assert [p["duracion"] for p in h.pasos] == [24, 21, 19]
    assert [p["costo_acumulado"] for p in h.pasos] == [1, 4, 4]
    assert h.pasos[0]["ruta_critica"] == ["E01", "E02", "E03"]
    assert h.pasos[2]["opciones"] == []


def test_presupuesto_cero_no_acelera_nada_que_cueste():
    h = dag.heuristica_ruta_critica([5, 6], [2, 3], [1, 2], 0, [[1], []])
    assert h.x == [0, 0] and h.duracion == 11 and len(h.pasos) == 1


def test_ciclo_se_detecta_en_la_heuristica():
    with pytest.raises(ErrorDeEntrada, match="ciclo"):
        dag.heuristica_ruta_critica([1, 1], [1, 1], [1, 1], 5, [[1], [0]])


# ------------------------------------------------------------------ contra el exacto
def test_heuristica_nunca_mejora_al_exacto_y_respeta_el_presupuesto():
    rng = random.Random(2034)
    for _ in range(400):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=9)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        h = dag.heuristica_ruta_critica(t, c, d, B, sucesores)
        e = dag.exacto_enumeracion(t, c, d, B, sucesores)
        assert h.duracion >= e.duracion
        assert h.costo == sum(c[k] for k in range(len(ids)) if h.x[k]) <= B
        assert h.duracion == dag.duracion_con_aceleracion(t, d, h.x, sucesores).duracion
        assert len(h.pasos) <= len(ids) + 1
        assert h.operaciones == len(h.pasos) * (len(ids) + len(aristas))


# ------------------------------------------------------------------ casos propios donde falla
def test_caso_12_ramas_gemelas_la_heuristica_falla():
    h, e = _resolver_caso(CASOS_PROPIOS / "propio_12_heuristica_ramas_gemelas.json")
    ids = ["A", "B", "C"]
    assert _aceleradas(h.x, ids) == ["A"] and (h.duracion, h.costo) == (20, 4)
    assert _aceleradas(e.x, ids) == ["C"] and (e.duracion, e.costo) == (16, 6)


def test_caso_14_cadena_la_heuristica_falla():
    h, e = _resolver_caso(CASOS_PROPIOS / "propio_14_heuristica_cadena.json")
    ids = ["E01", "E02", "E03"]
    assert _aceleradas(h.x, ids) == ["E01", "E03"] and (h.duracion, h.costo) == (19, 4)
    assert _aceleradas(e.x, ids) == ["E02"] and (e.duracion, e.costo) == (14, 5)


def test_caso_de_la_profesora_la_heuristica_tambien_da_446():
    ids, t, c, d, B, sucesores = _datos_profe()
    h = dag.heuristica_ruta_critica(t, c, d, B, sucesores, ids)
    assert (h.duracion, h.costo) == (446, 72)
