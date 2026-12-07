"""Pruebas de src/ada/variante3.py: exacto por código Gray, heurística y DP por ramas."""

import random

import pytest

from ada import dag, variante3
from ada.aceleracion import ramificar_y_acotar
from ada.entrada import leer_instancia
from ada.errores import ErrorDeEntrada
from ada.grafo import orden_topologico
from helpers import (
    CASO_PROFE,
    armar_ramas,
    cadena_aleatoria,
    dag_aleatorio,
    duracion_dag,
    optimo_fuerza_bruta,
    ramas_al_azar,
)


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
    for bit in variante3.orden_gray(k):
        mascara ^= 1 << bit
        vistas.add(mascara)
    assert len(vistas) == 1 << k


def test_gray_de_tres_bits():
    assert list(variante3.orden_gray(3)) == [0, 1, 0, 2, 0, 1, 0]


# ------------------------------------------------------------------ casos pequeños hechos a mano
def test_diamante_hay_que_acelerar_la_rama_lenta():
    # diamante: solo sirve acelerar la rama lenta (2)
    t, c, d = [2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0]
    s = variante3.exacto_enumeracion(t, c, d, 4, [[1, 2], [3], [3], []])
    assert s.ejecutado and s.x == [0, 0, 1, 0]
    assert (s.duracion_sin_acelerar, s.duracion, s.costo) == (12, 9, 4)
    assert s.ruta_critica == [0, 1, 3] or s.ruta_critica == [0, 2, 3]


def test_empate_en_duracion_gana_la_menor_mascara_como_en_la_mochila():
    # acelerar 0 (costo 5) o 1 (costo 2) deja 7: la mochila evita la etapa de índice más alto
    s = variante3.exacto_enumeracion([5, 5], [5, 2], [3, 3], 5, [[1], []])
    assert s.x == [1, 0] and (s.duracion, s.costo) == (7, 5)


def test_presupuesto_cero_solo_acelera_etapas_gratis():
    s = variante3.exacto_enumeracion([5, 6, 7], [0, 3, 0], [2, 4, 1], 0, [[], [], []])
    assert s.candidatas == [0, 2] and s.x[1] == 0 and s.x[2] == 1
    assert s.duracion == 6 and s.costo == 0


def test_candidatas_descartan_sin_ahorro_y_las_que_no_caben():
    s = variante3.exacto_enumeracion([5, 6, 7], [1, 50, 1], [0, 3, 2], 10, [[1], [2], []])
    assert s.candidatas == [2]
    assert s.subconjuntos_revisados == 2 and s.x == [0, 0, 1]


def test_sin_candidatas_devuelve_la_duracion_normal():
    s = variante3.exacto_enumeracion([4, 3], [9, 9], [1, 1], 5, [[1], []])
    assert s.ejecutado and s.candidatas == [] and s.duracion == s.duracion_sin_acelerar == 7


def test_ciclo_se_detecta_tambien_en_el_exacto():
    with pytest.raises(ErrorDeEntrada, match="ciclo"):
        variante3.exacto_enumeracion([1, 1], [1, 1], [1, 1], 5, [[1], [0]])


# ------------------------------------------------------------------ tope de candidatas
def test_si_hay_demasiadas_candidatas_avisa_y_no_corre():
    n = 6
    s = variante3.exacto_enumeracion([5] * n, [1] * n, [2] * n, 100, [[] for _ in range(n)], limite_candidatas=4)
    assert s.ejecutado is False
    assert "6 etapas candidatas" in s.aviso and "2^6" in s.aviso
    assert s.subconjuntos_revisados == 0


def test_sin_tope_corre_igual():
    n = 6
    s = variante3.exacto_enumeracion([5] * n, [1] * n, [2] * n, 100, [[] for _ in range(n)], limite_candidatas=None)
    assert s.ejecutado and s.duracion == 3 and s.subconjuntos_revisados == 64


# ------------------------------------------------------------------ contadores
def test_contadores_de_subconjuntos_y_operaciones():
    rng = random.Random(33)
    for _ in range(100):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        s = variante3.exacto_enumeracion(t, c, d, B, sucesores)
        k = len(s.candidatas)
        assert s.subconjuntos_revisados == 2**k
        assert 1 <= s.subconjuntos_factibles <= 2**k
        assert s.operaciones == s.subconjuntos_factibles * (len(ids) + len(aristas))


def test_con_presupuesto_de_sobra_todos_los_subconjuntos_son_factibles():
    s = variante3.exacto_enumeracion([5, 6, 7, 8], [1, 2, 3, 4], [1, 1, 1, 1], 100, [[1], [2], [3], []])
    assert s.subconjuntos_factibles == s.subconjuntos_revisados == 16
    assert s.operaciones == 16 * (4 + 3)


# ------------------------------------------------------------------ contra fuerza bruta y la Parte 1
def test_exacto_coincide_con_fuerza_bruta_en_grafos_al_azar():
    rng = random.Random(2031)
    for _ in range(300):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        td, cd, dd = dict(zip(ids, t)), dict(zip(ids, c)), dict(zip(ids, d))
        s = variante3.exacto_enumeracion(t, c, d, B, dag.listas_de_adyacencia(ids, aristas))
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
        s = variante3.exacto_enumeracion(t, c, d, B, dag.listas_de_adyacencia(ids, aristas))
        assert probado and s.duracion == duracion_ba


def test_en_cadenas_coincide_con_la_mochila():
    rng = random.Random(2033)
    for _ in range(200):
        t, c, d, B = cadena_aleatoria(rng)
        n = len(t)
        s = variante3.exacto_enumeracion(t, c, d, B, [[k + 1] for k in range(n - 1)] + [[]])
        mejor = min(
            sum(t) - sum(d[k] for k in range(n) if m >> k & 1)
            for m in range(1 << n)
            if sum(c[k] for k in range(n) if m >> k & 1) <= B
        )
        assert s.duracion == mejor


def test_caso_de_la_profesora_exacto_da_446_con_costo_72():
    ids, t, c, d, B, sucesores = _datos_profe()
    s = variante3.exacto_enumeracion(t, c, d, B, sucesores)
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
    return variante3.heuristica_ruta_critica(*datos), variante3.exacto_enumeracion(*datos)


def _aceleradas(x, ids):
    return [ids[k] for k in range(len(ids)) if x[k]]


def test_diamante_acelera_la_rama_lenta():
    h = variante3.heuristica_ruta_critica([2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0], 4, [[1, 2], [3], [3], []])
    assert h.x == [0, 0, 1, 0] and (h.duracion_sin_acelerar, h.duracion, h.costo) == (12, 9, 4)


def test_elige_la_mejor_razon_sin_decimales():
    # razones 3/2 = 1.5 y 4/3 = 1.33: gana la primera aunque ahorre menos
    h = variante3.heuristica_ruta_critica([5, 5], [2, 3], [3, 4], 3, [[1], []])
    assert h.pasos[0]["elegida"] == 0 and h.x == [1, 0]


def test_costo_cero_tiene_la_mejor_razon():
    h = variante3.heuristica_ruta_critica([5, 5], [4, 0], [4, 1], 4, [[1], []])
    assert h.pasos[0]["elegida"] == 1 and h.x == [1, 1] and h.duracion == 5


def test_traza_por_paso():
    h = variante3.heuristica_ruta_critica([5, 12, 7], [1, 5, 3], [3, 10, 2], 5, [[1], [2], []], ["E01", "E02", "E03"])
    assert [p["elegida"] for p in h.pasos] == ["E01", "E03", None]
    assert [p["duracion"] for p in h.pasos] == [24, 21, 19]
    assert [p["costo_acumulado"] for p in h.pasos] == [1, 4, 4]
    assert h.pasos[0]["ruta_critica"] == ["E01", "E02", "E03"]
    assert h.pasos[2]["opciones"] == []


def test_presupuesto_cero_no_acelera_nada_que_cueste():
    h = variante3.heuristica_ruta_critica([5, 6], [2, 3], [1, 2], 0, [[1], []])
    assert h.x == [0, 0] and h.duracion == 11 and len(h.pasos) == 1


def test_ciclo_se_detecta_en_la_heuristica():
    with pytest.raises(ErrorDeEntrada, match="ciclo"):
        variante3.heuristica_ruta_critica([1, 1], [1, 1], [1, 1], 5, [[1], [0]])


# ------------------------------------------------------------------ contra el exacto
def test_heuristica_nunca_mejora_al_exacto_y_respeta_el_presupuesto():
    rng = random.Random(2034)
    for _ in range(400):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=9)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        h = variante3.heuristica_ruta_critica(t, c, d, B, sucesores)
        e = variante3.exacto_enumeracion(t, c, d, B, sucesores)
        assert h.duracion >= e.duracion
        assert h.costo == sum(c[k] for k in range(len(ids)) if h.x[k]) <= B
        assert h.duracion == dag.duracion_con_aceleracion(t, d, h.x, sucesores).duracion
        assert len(h.pasos) <= len(ids) + 1
        assert h.operaciones == 2 * len(h.pasos) * (len(ids) + len(aristas))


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
    h = variante3.heuristica_ruta_critica(t, c, d, B, sucesores, ids)
    assert (h.duracion, h.costo) == (446, 72)


# ==================================================================================================
# DP por ramas
# ==================================================================================================
# ------------------------------------------------------------------ DP por ramas
def test_dp_ramas_en_un_grafo_que_no_es_la_forma_devuelve_none():
    assert variante3.exacto_ramas([1] * 7, [1] * 7, [1] * 7, 3, [[1, 2], [3], [3], [4, 5], [6], [6], []]) is None


def test_dp_ramas_diamante():
    s = variante3.exacto_ramas([2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0], 4, [[1, 2], [3], [3], []])
    assert s.x == [0, 0, 1, 0] and (s.duracion_sin_acelerar, s.duracion, s.costo) == (12, 9, 4)


def test_dp_ramas_reparte_el_presupuesto_entre_ramas_gemelas():
    # caso propio 12: hay que acelerar C (la serie), no una sola gemela
    s = variante3.exacto_ramas([10, 10, 10], [4, 4, 6], [5, 5, 4], 7, [[2], [2], []], ["A", "B", "C"])
    assert s.x == [0, 0, 1] and (s.duracion, s.costo) == (16, 6)
    assert s.forma == {"inicio": [], "ramas": [["A"], ["B"]], "fin": ["C"]}


def test_dp_ramas_gemelas_con_plata_para_las_dos():
    s = variante3.exacto_ramas([10, 10, 10], [4, 4, 6], [5, 5, 4], 8, [[2], [2], []])
    assert s.x == [1, 1, 0] and s.duracion == 15 and s.presupuestos == {"serie": 0, "ramas": [4, 4]}


def test_dp_ramas_presupuesto_cero():
    sucesores, _ = armar_ramas(1, [2, 2], 1)
    s = variante3.exacto_ramas([3, 4, 5, 6, 7, 8], [0, 1, 1, 1, 1, 0], [1, 1, 1, 1, 1, 2], 0, sucesores)
    assert s.costo == 0 and s.duracion == 3 + 13 + 8 - 1 - 2


def test_dp_ramas_coincide_con_el_gray_en_formas_al_azar():
    rng = random.Random(41)
    for _ in range(400):
        sucesores, _ = armar_ramas(*ramas_al_azar(rng))
        n = len(sucesores)
        t = [rng.randint(1, 20) for _ in range(n)]
        d = [rng.randint(0, t[i]) for i in range(n)]
        c = [rng.randint(0, 10) for _ in range(n)]
        B = rng.randint(0, 30)
        s = variante3.exacto_ramas(t, c, d, B, sucesores)
        e = variante3.exacto_enumeracion(t, c, d, B, sucesores)
        assert s.duracion == e.duracion, (t, c, d, B, sucesores)
        assert s.costo == sum(c[i] for i in range(n) if s.x[i]) <= B
        assert sum(s.presupuestos["ramas"]) + s.presupuestos["serie"] <= B


def test_dp_ramas_coincide_con_el_gray_en_grafos_al_azar_con_esa_forma():
    rng = random.Random(42)
    revisados = 0
    for _ in range(600):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        s = variante3.exacto_ramas(t, c, d, B, sucesores)
        if s is not None:
            revisados += 1
            assert s.duracion == variante3.exacto_enumeracion(t, c, d, B, sucesores).duracion
    assert revisados > 50


def test_dp_ramas_en_una_cadena_es_la_mochila_de_la_parte_1():
    ids, t, c, d, B, sucesores = _datos_profe()
    s = variante3.exacto_ramas(t, c, d, B, sucesores, ids)
    assert (s.duracion, s.costo) == (446, 72)
    assert s.forma["ramas"] == [] and len(s.forma["inicio"]) == 20


def test_dp_ramas_contadores():
    sucesores, _ = armar_ramas(1, [3, 3, 2], 1)
    s = variante3.exacto_ramas([5] * 10, [1] * 10, [1] * 10, 20, sucesores)
    assert s.celdas_mochila == (2 + 1 + 4 + 4 + 3) * 21
    assert s.pares_combinacion == 2 * sum(b + 1 for b in range(21))


def test_dp_ramas_con_presupuesto_grande_es_rapida():
    sucesores, _ = armar_ramas(2, [30, 30, 30], 2)
    n = len(sucesores)
    s = variante3.exacto_ramas([20] * n, [7] * n, [5] * n, 600, sucesores)
    assert s.costo <= 600 and s.duracion < s.duracion_sin_acelerar


# ==================================================================================================
# Punto de entrada (resolver)
# ==================================================================================================
def test_ultima_fila_es_la_de_la_mochila_de_la_parte_1():
    from ada.aceleracion import dp_cadena

    rng = random.Random(43)
    for _ in range(200):
        t, c, d, B = cadena_aleatoria(rng)
        assert variante3._ultima_fila(c, d, B) == dp_cadena(t, c, d, B)[2][-1]


def test_resolver_usa_la_dp_por_ramas_si_hay_forma():
    salida, traza = variante3.resolver(leer_instancia(CASOS_PROPIOS / "propio_12_heuristica_ramas_gemelas.json"))
    assert salida["exacto"]["metodo"] == variante3.METODO_RAMAS and traza["exacto"]["forma"]["fin"] == ["C"]
    assert (salida["exacto"]["duracion_final"], salida["heuristica"]["duracion_final"]) == (16, 20)
    assert salida["comparacion"] == {"diferencia": 4, "heuristica_es_optima": False,
                                     "enumeracion_misma_duracion": True}
    assert salida["enumeracion"]["etapas_aceleradas"] == ["C"]
    assert len(traza["heuristica"]["pasos"]) == 2


def test_resolver_usa_el_gray_si_no_hay_forma():
    salida, traza = variante3.resolver(leer_instancia(CASOS_PROPIOS / "propio_03_diamante.json"))
    assert salida["exacto"]["metodo"] == variante3.METODO_RAMAS  # el diamante sí es ramas sin cruce
    salida, traza = variante3.resolver(leer_instancia(CASOS_PROPIOS / "propio_04_rutas_paralelas_20.json"))
    assert salida["exacto"]["metodo"] == variante3.METODO_GRAY and salida["exacto"]["ejecutado"]
    assert salida["exacto"]["duracion_final"] <= salida["heuristica"]["duracion_final"]


def test_resolver_avisa_si_el_gray_no_se_ejecuta():
    salida, traza = variante3.resolver(leer_instancia(CASOS_PROPIOS / "propio_10_paralelo_40_ancho8.json"))
    assert salida["exacto"]["ejecutado"] is False and "2^40" in salida["exacto"]["aviso"]
    assert salida["comparacion"]["diferencia"] is None and salida["heuristica"]["ejecutado"]


def test_resolver_con_presupuesto_enorme_no_usa_la_dp_por_ramas(monkeypatch):
    monkeypatch.setattr(variante3, "LIMITE_PARES_RAMAS", 0)
    salida, _ = variante3.resolver(leer_instancia(CASOS_PROPIOS / "propio_12_heuristica_ramas_gemelas.json"))
    assert salida["exacto"]["metodo"] == variante3.METODO_GRAY and salida["exacto"]["duracion_final"] == 16


def test_resolver_sin_presupuesto_no_aplica():
    inst = leer_instancia(CASO_PROFE)
    inst.B = None
    salida, traza = variante3.resolver(inst)
    assert salida["aplica"] is False and traza == {}


# ==================================================================================================
# Reglas de desempate de la guía para la heurística
# ==================================================================================================
def test_empate_de_razon_gana_el_mayor_ahorro():
    # razones 4/2 = 2/1: empatan; gana la de mayor d (la segunda), aunque vaya después en la ruta
    h = variante3.heuristica_ruta_critica([5, 5], [1, 2], [2, 4], 2, [[1], []])
    assert h.pasos[0]["elegida"] == 1


def test_empate_total_gana_el_menor_indice():
    h = variante3.heuristica_ruta_critica([5, 5], [2, 2], [3, 3], 2, [[1], []])
    assert h.pasos[0]["elegida"] == 0


def test_costo_cero_empatado_gana_el_mayor_ahorro():
    h = variante3.heuristica_ruta_critica([5, 5], [0, 0], [1, 3], 0, [[1], []])
    assert h.pasos[0]["elegida"] == 1


def test_con_dos_rutas_criticas_usa_la_lexicografica():
    # 0 -> {1, 2} -> 3, ramas de 10 y 10; la rama 2 es mejor negocio pero la ruta [0, 1, 3] va primero
    h = variante3.heuristica_ruta_critica([1, 10, 10, 1], [9, 5, 1, 9], [0, 2, 8, 0], 5, [[2, 1], [3], [3], []])
    assert h.pasos[0]["ruta_critica"] == [0, 1, 3] and h.pasos[0]["elegida"] == 1


def _heuristica_literal(t, c, d, B, sucesores):
    """La regla de la guía escrita aparte, con fracciones y enumerando todas las rutas."""
    from fractions import Fraction

    n = len(t)
    con_pred = {s for u in range(n) for s in sucesores[u]}
    rutas = []

    def seguir(r):
        if not sucesores[r[-1]]:
            rutas.append(r)
        for s in sucesores[r[-1]]:
            seguir(r + [s])

    for v in range(n):
        if v not in con_pred:
            seguir([v])
    x, costo = [0] * n, 0
    while True:
        pesos = [t[i] - d[i] * x[i] for i in range(n)]
        largo = max(sum(pesos[i] for i in r) for r in rutas)
        ruta = min(r for r in rutas if sum(pesos[i] for i in r) == largo)
        opciones = [i for i in ruta if not x[i] and d[i] > 0 and costo + c[i] <= B]
        if not opciones:
            return x, largo
        clave = lambda i: (Fraction(d[i], c[i]) if c[i] else Fraction(10**18), d[i], -i)  # noqa: E731
        elegida = max(opciones, key=clave)
        x[elegida] = 1
        costo += c[elegida]


def test_la_heuristica_sigue_la_regla_literal_de_la_guia():
    rng = random.Random(2061)
    for _ in range(500):
        ids, t, c, d, B, aristas = dag_aleatorio(rng, n_max=8)
        c = [rng.choice([x, 2, 4]) for x in c]  # fuerza empates de razón
        sucesores = dag.listas_de_adyacencia(ids, aristas)
        h = variante3.heuristica_ruta_critica(t, c, d, B, sucesores)
        x, largo = _heuristica_literal(t, c, d, B, sucesores)
        assert (h.x, h.duracion) == (x, largo), (t, c, d, B, aristas)


# ==================================================================================================
# En una cadena, el subconjunto coincide con la mochila de la Parte 1 (lo exige la guía)
# ==================================================================================================
def test_en_cadenas_el_subconjunto_coincide_con_la_mochila():
    from ada import aceleracion

    rng = random.Random(2070)
    for _ in range(300):
        t, c, d, B = cadena_aleatoria(rng)
        c = [rng.choice([x, 1, 2]) for x in c]  # muchos empates
        n = len(t)
        sucesores = [[k + 1] for k in range(n - 1)] + [[]]
        mochila = [dec["acelerar"] for dec in aceleracion.dp_cadena(t, c, d, B)[1]]
        mochila = [1 if a else 0 for a in mochila]
        assert variante3.exacto_enumeracion(t, c, d, B, sucesores).x == mochila, (t, c, d, B)
        assert variante3.exacto_ramas(t, c, d, B, sucesores).x == mochila, (t, c, d, B)


def test_caso_de_la_profesora_el_exacto_elige_lo_mismo_que_la_mochila():
    ids, t, c, d, B, sucesores = _datos_profe()
    s = variante3.exacto_enumeracion(t, c, d, B, sucesores, ids)
    assert [ids[k] for k in range(len(ids)) if s.x[k]] == ["E02", "E03", "E04", "E06", "E08", "E12"]
