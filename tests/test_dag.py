"""Pruebas de src/ada/dag.py: ruta más larga y forma de ramas sin cruce."""

import random

import pytest

from ada import dag
from ada.entrada import leer_instancia
from ada.errores import ErrorDeEntrada
from ada.grafo import camino_mas_largo, orden_topologico
from helpers import CASO_PROFE, armar_ramas, dag_aleatorio, duracion_dag, ramas_al_azar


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
# Forma «ramas sin cruce»
# ==================================================================================================
# ------------------------------------------------------------------ reconocer la forma
def test_forma_del_monitor_inicio_tres_ramas_fin():
    sucesores, forma = armar_ramas(1, [3, 3, 2], 1)
    assert dag.ramas_sin_cruce(sucesores) == forma


def test_una_cadena_es_todo_inicio():
    assert dag.ramas_sin_cruce([[1], [2], []]) == {"inicio": [0, 1, 2], "ramas": [], "fin": []}


def test_rama_vacia_es_una_arista_directa():
    # 0 -> 1 -> 2 y 0 -> 2
    assert dag.ramas_sin_cruce([[1, 2], [2], []]) == {"inicio": [0], "ramas": [[1], []], "fin": [2]}


def test_sin_inicio_ni_fin_comunes():
    assert dag.ramas_sin_cruce([[1], [], [3], []]) == {"inicio": [], "ramas": [[0, 1], [2, 3]], "fin": []}


def test_arista_que_cruza_de_rama_no_es_la_forma():
    sucesores, _ = armar_ramas(1, [2, 2], 1)
    sucesores[1].append(4)  # de la rama 1 a la rama 2
    assert dag.ramas_sin_cruce(sucesores) is None


def test_dos_bloques_de_ramas_seguidos_no_es_la_forma():
    # diamante 0->{1,2}->3 y luego 3->{4,5}->6
    assert dag.ramas_sin_cruce([[1, 2], [3], [3], [4, 5], [6], [6], []]) is None


def test_ramas_que_se_juntan_en_lugares_distintos():
    # 0 -> {1, 2, 3}; 1 y 2 se juntan en 4, y 3 llega directo a 5
    assert dag.ramas_sin_cruce([[1, 2, 3], [4], [4], [5], [5], []]) is None


def test_ciclo_no_es_la_forma():
    assert dag.ramas_sin_cruce([[1], [0]]) is None
    assert dag.ramas_sin_cruce([]) is None


def test_reconoce_todas_las_formas_al_azar():
    rng = random.Random(40)
    for _ in range(300):
        sucesores, forma = armar_ramas(*ramas_al_azar(rng))
        assert dag.ramas_sin_cruce(sucesores) == forma


# ==================================================================================================
# Ruta crítica lexicográficamente menor (regla de la guía)
# ==================================================================================================
def _rutas_completas(sucesores):
    """Todas las rutas de una fuente a un sumidero (fuerza bruta, grafos chicos)."""
    n = len(sucesores)
    con_pred = {s for u in range(n) for s in sucesores[u]}
    rutas = []

    def seguir(ruta):
        if not sucesores[ruta[-1]]:
            rutas.append(ruta)
        for s in sucesores[ruta[-1]]:
            seguir(ruta + [s])

    for v in range(n):
        if v not in con_pred:
            seguir([v])
    return rutas


def _lexicografica(pesos, sucesores):
    r = dag.ruta_mas_larga(pesos, sucesores)
    return dag.ruta_critica_lexicografica(pesos, sucesores, r.orden)


def test_dos_rutas_criticas_gana_la_lexicografica():
    # 0 -> 1 -> 3 y 0 -> 2 -> 3, las dos de 7: gana [0, 1, 3]
    assert _lexicografica([1, 5, 5, 1], [[2, 1], [3], [3], []]) == [0, 1, 3]


def test_la_ruta_va_de_una_fuente_a_un_sumidero_aunque_haya_pesos_cero():
    # 0 (peso 0) -> 1 -> 2 (peso 0): la ruta completa es [0, 1, 2]
    assert _lexicografica([0, 4, 0], [[1], [2], []]) == [0, 1, 2]


def test_fuentes_empatadas_gana_la_de_menor_indice():
    assert _lexicografica([3, 3, 1], [[2], [2], []]) == [0, 2]


def test_lexicografica_contra_fuerza_bruta():
    rng = random.Random(77)
    for _ in range(400):
        ids, t, _, d, _, aristas = dag_aleatorio(rng, n_max=8)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        pesos = [rng.choice([t[i], t[i] - d[i], 0, 2]) for i in range(len(ids))]  # muchos empates
        rutas = _rutas_completas(sucesores)
        mejor = max(sum(pesos[i] for i in ruta) for ruta in rutas)
        esperada = min(ruta for ruta in rutas if sum(pesos[i] for i in ruta) == mejor)
        assert _lexicografica(pesos, sucesores) == esperada, (pesos, sucesores)
