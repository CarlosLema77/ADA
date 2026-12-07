"""Pruebas de src/ada/conjunta.py (variante 2: un solo presupuesto para auditar y acelerar)."""

import random
from itertools import product

from ada import conjunta
from ada.entrada import leer_instancia
from helpers import CASO_PROFE, RAIZ, cadena_aleatoria, caso_dict, dag_aleatorio, duracion_dag


def _caso(t, c, d, a, completas, B_conjunto, aristas=None, ids=None):
    """Caso con costos de auditoría a_j y presupuesto conjunto."""
    caso = caso_dict(t, c, d, 0, aristas=aristas, completas=completas, ids=ids,
                     extra_params={"presupuesto_conjunto_aceleracion_y_auditoria": B_conjunto})
    for e, aj in zip(caso["etapas"], a):
        e["variaciones_auditoria"][0]["costo"] = aj
    return leer_instancia(caso)


def _monitor_v2():
    return leer_instancia(RAIZ / "casos_monitor" / "variante_2.json")


def _fuerza_bruta_conjunta(ids, t, c, d, a, completas, aristas, B):
    """Mínima duración probando todos los pares (qué auditar, qué acelerar) que caben en B."""
    todas = set().union(*map(set, completas))
    n = len(ids)
    mejor = None
    for auditar in product([0, 1], repeat=n):
        if set().union(*[set(completas[k]) for k in range(n) if auditar[k]]) != todas:
            continue
        costo_auditoria = sum(a[k] for k in range(n) if auditar[k])
        for acelerar in product([0, 1], repeat=n):
            if costo_auditoria + sum(c[k] for k in range(n) if acelerar[k]) <= B:
                sub = {ids[k] for k in range(n) if acelerar[k]}
                dur = duracion_dag(ids, dict(zip(ids, t)), aristas, sub, dict(zip(ids, d)))
                mejor = dur if mejor is None else min(mejor, dur)
    return mejor


# ------------------------------------------------------------------ casos de referencia
def test_monitor_variante_2_el_voraz_deja_menos_para_acelerar():
    s, _ = conjunta.resolver(_monitor_v2())
    ex, vz, comp = s["exacto"], s["voraz"], s["comparacion"]
    assert ex["auditoria"] == {"interacciones": ["E01", "E02"], "costo": 7, "optimo_probado": True}
    assert (ex["presupuesto_aceleracion"], ex["aceleracion"]["ahorro"], ex["duracion_final"]) == (23, 31, 89)
    assert vz["auditoria"]["costo"] == 10 and (vz["presupuesto_aceleracion"], vz["duracion_final"]) == (20, 93)
    assert comp["perdida_duracion"] == 4 and comp["situacion"].startswith("a_g <= B")


def test_caso_de_la_profesora():
    s, _ = conjunta.resolver(leer_instancia(CASO_PROFE))
    assert (s["comparacion"]["a_estrella"], s["comparacion"]["a_g"]) == (26, 27)
    assert (s["exacto"]["duracion_final"], s["voraz"]["duracion_final"]) == (445, 446)


def test_caso_propio_13_solo_el_exacto_alcanza_a_auditar():
    s, _ = conjunta.resolver(leer_instancia(RAIZ / "casos_propios" / "propio_13_auditoria_con_costos.json"))
    assert s["factible"] and s["exacto"]["factible"] and not s["voraz"]["factible"]
    assert s["comparacion"]["situacion"].startswith("a* <= B < a_g")
    assert s["comparacion"]["perdida_duracion"] is None and "50" in s["voraz"]["mensaje"]


def test_si_ni_la_cobertura_minima_cabe_es_infactible():
    inst = _caso([5, 6], [1, 1], [2, 2], [4, 4], [["R1"], ["R2"]], B_conjunto=7)
    s, _ = conjunta.resolver(inst)
    assert s["factible"] is False and not s["voraz"]["factible"]
    assert s["comparacion"]["situacion"].startswith("a* > B")


def test_presupuesto_justo_para_auditar_no_acelera_nada():
    inst = _caso([5, 6], [1, 1], [2, 2], [3, 4], [["R1"], ["R2"]], B_conjunto=7)
    s, _ = conjunta.resolver(inst)
    assert s["exacto"]["presupuesto_aceleracion"] == 0 and s["exacto"]["duracion_final"] == 11


# ------------------------------------------------------------------ no aplica / infactible
def test_sin_presupuesto_conjunto_no_aplica():
    s, traza = conjunta.resolver(leer_instancia(caso_dict([5], [1], [1], 1, completas=[["R1"]])))
    assert s["aplica"] is False and "presupuesto_conjunto" in s["motivo"] and traza == {}


def test_sin_costos_de_auditoria_no_aplica():
    caso = caso_dict([5], [1], [1], 1, completas=[["R1"]],
                     extra_params={"presupuesto_conjunto_aceleracion_y_auditoria": 10})
    caso["etapas"][0].pop("variaciones_auditoria")
    s, _ = conjunta.resolver(leer_instancia(caso))
    assert s["aplica"] is False and "costo de auditoría" in s["motivo"]


def test_categoria_que_nadie_cubre():
    caso = caso_dict([5, 6], [1, 1], [1, 1], 0, completas=[["R1"], ["R1"]], categorias=["R1", "R2"],
                     extra_params={"presupuesto_conjunto_aceleracion_y_auditoria": 50})
    s, _ = conjunta.resolver(leer_instancia(caso))
    assert s["aplica"] and s["factible"] is False and s["categorias_sin_cubrir"] == ["R2"]


# ------------------------------------------------------------------ propiedades y fuerza bruta
def _instancia_al_azar(rng, n_max=5):
    ids, t, c, d, _, aristas = dag_aleatorio(rng, n_max)
    n = len(ids)
    r = rng.randint(1, 4)
    completas = [[f"R{k + 1}" for k in range(r) if rng.random() < 0.5] for _ in range(n)]
    for k in range(r):  # que siempre haya cobertura
        completas[rng.randrange(n)].append(f"R{k + 1}")
    completas = [sorted(set(x)) for x in completas]
    a = [rng.randint(0, 8) for _ in range(n)]
    return ids, t, c, d, a, completas, aristas, rng.randint(0, 40)


def test_exacto_coincide_con_fuerza_bruta_conjunta():
    rng = random.Random(2050)
    for _ in range(150):
        ids, t, c, d, a, completas, aristas, B = _instancia_al_azar(rng)
        s, _ = conjunta.resolver(_caso(t, c, d, a, completas, B, aristas=aristas, ids=ids))
        esperado = _fuerza_bruta_conjunta(ids, t, c, d, a, completas, aristas, B)
        if esperado is None:
            assert s["factible"] is False
        else:
            assert s["exacto"]["duracion_final"] == esperado, (ids, t, c, d, a, completas, aristas, B)
            assert s["exacto"]["costo_total"] <= B


def test_el_voraz_nunca_gana_y_respeta_el_presupuesto():
    rng = random.Random(2051)
    for _ in range(200):
        ids, t, c, d, a, completas, aristas, B = _instancia_al_azar(rng, n_max=7)
        s, _ = conjunta.resolver(_caso(t, c, d, a, completas, B, aristas=aristas, ids=ids))
        comp = s["comparacion"]
        assert comp["a_g"] >= comp["a_estrella"]
        if s["voraz"]["factible"]:
            assert s["exacto"]["factible"] and comp["perdida_duracion"] >= 0
            assert s["voraz"]["costo_total"] <= B


# ==================================================================================================
# Una sola tabla: última fila DP[n][·] y cota de la pérdida
# ==================================================================================================
def test_monitor_v2_lee_las_dos_soluciones_de_una_tabla():
    s, traza = conjunta.resolver(_monitor_v2())
    tabla = traza["una_sola_tabla"]
    assert tabla["dimension"] == {"filas": 11, "columnas": 24}  # ancho B − a* + 1 = 30 − 7 + 1
    assert tabla["lectura"] == {"exacto": {"columna": 23, "ahorro": 31}, "voraz": {"columna": 20, "ahorro": 27}}
    assert s["exacto"]["aceleracion"]["metodo"] == conjunta.METODO_ULTIMA_FILA
    assert s["comparacion"]["cota_perdida"] == {"rho_max": "3/2", "delta": 3, "d_max": 9, "valor": 13.5,
                                                "se_cumple": True}
    filas = tabla["ahorro_segun_costo_auditoria"]
    assert filas[0] == {"costo_auditoria": 7, "presupuesto_aceleracion": 23, "ahorro": 31}
    assert filas[-1] == {"costo_auditoria": 30, "presupuesto_aceleracion": 0, "ahorro": 0}


def test_leer_de_la_tabla_es_lo_mismo_que_correr_la_parte_1():
    rng = random.Random(2052)
    for _ in range(150):
        t, c, d, B = cadena_aleatoria(rng)
        inst = leer_instancia(caso_dict(t, c, d, B))
        tabla = conjunta.tabla_dp(inst, B)
        for b in range(B + 1):
            leida = conjunta.leer_de_la_tabla(inst, tabla, b)
            corrida = conjunta.acelerar_con(inst, b)
            assert leida["ahorro"] == tabla[-1][b]
            assert {k: leida[k] for k in leida if k != "metodo"} == {k: corrida[k] for k in corrida if k != "metodo"}


def test_la_cota_se_cumple_en_cadenas_al_azar():
    # OPT(b) − OPT(b − Δ) <= ρ_max·Δ + d_max para todo b y todo Δ
    rng = random.Random(2053)
    for _ in range(300):
        t, c, d, B = cadena_aleatoria(rng)
        inst = leer_instancia(caso_dict(t, c, d, B))
        fila = conjunta.tabla_dp(inst, B)[-1]
        for b in range(B + 1):
            for delta in range(b + 1):
                cota, _, _ = conjunta.cota_perdida(inst, delta)
                assert 0 <= fila[b] - fila[b - delta] <= cota


def test_la_ultima_fila_nunca_baja_si_auditar_cuesta_menos():
    s, traza = conjunta.resolver(leer_instancia(CASO_PROFE))
    ahorros = [f["ahorro"] for f in traza["una_sola_tabla"]["ahorro_segun_costo_auditoria"]]
    assert ahorros == sorted(ahorros, reverse=True)
    assert s["comparacion"]["cota_perdida"]["se_cumple"]


def test_perdida_dentro_de_la_cota_en_instancias_conjuntas_al_azar():
    rng = random.Random(2054)
    revisadas = 0
    for _ in range(300):
        n = rng.randint(1, 7)
        t = [rng.randint(1, 20) for _ in range(n)]
        d = [rng.randint(0, x) for x in t]
        c = [rng.randint(0, 10) for _ in range(n)]
        a = [rng.randint(0, 9) for _ in range(n)]
        completas = [[f"R{k + 1}" for k in range(3) if rng.random() < 0.5] or ["R1"] for _ in range(n)]
        s, _ = conjunta.resolver(_caso(t, c, d, a, completas, rng.randint(0, 50)))
        cota = s.get("comparacion", {}).get("cota_perdida")
        if cota is not None:
            revisadas += 1
            assert cota["se_cumple"] and s["comparacion"]["perdida_duracion"] >= 0
    assert revisadas > 100


def test_en_un_dag_no_hay_tabla_ni_cota():
    inst = _caso([2, 6, 9, 1], [5, 1, 4, 5], [1, 5, 5, 0], [1, 1, 1, 1], [["R1"], ["R2"], ["R1"], ["R2"]],
                 B_conjunto=8, aristas=[("E01", "E02"), ("E01", "E03"), ("E02", "E04"), ("E03", "E04")])
    s, traza = conjunta.resolver(inst)
    assert traza["una_sola_tabla"] is None and s["comparacion"]["cota_perdida"] is None
    assert s["exacto"]["aceleracion"]["metodo"] != conjunta.METODO_ULTIMA_FILA
    assert s["exacto"]["duracion_final"] == 7  # a* = 2; con 6 acelera E02 y E03: 2 + max(1, 4) + 1


def test_si_a_estrella_no_cabe_no_se_arma_la_tabla():
    inst = _caso([5, 6], [1, 1], [2, 2], [4, 4], [["R1"], ["R2"]], B_conjunto=7)
    _, traza = conjunta.resolver(inst)
    assert traza["una_sola_tabla"] is None


# ==================================================================================================
# Instancias grandes: si la cobertura exacta no termina, solo el voraz (§4.2 del enunciado)
# ==================================================================================================
def test_si_la_cobertura_exacta_no_termina_se_reporta_solo_el_voraz():
    s, traza = conjunta.resolver(_monitor_v2(), limite_nodos=1)
    assert traza["cobertura_exacta"]["optimo_probado"] is False
    assert s["exacto"]["ejecutado"] is False and "no se hizo" in s["exacto"]["mensaje"]
    assert s["factible"] is True and s["voraz"]["duracion_final"] == 93  # el voraz sale igual
    comp = s["comparacion"]
    assert comp["a_estrella"] is None and comp["perdida_duracion"] is None and comp["cota_perdida"] is None
    assert comp["a_g"] == 10 and "no hecha" in comp["situacion"]


def test_con_cobertura_probada_el_exacto_dice_que_se_ejecuto():
    s, _ = conjunta.resolver(_monitor_v2())
    assert s["exacto"]["ejecutado"] is True and s["voraz"]["ejecutado"] is True
