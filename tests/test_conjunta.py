"""Pruebas de src/ada/conjunta.py (variante 2: un solo presupuesto para auditar y acelerar)."""

import json
import random
from itertools import product

from ada import conjunta
from ada.entrada import leer_instancia
from helpers import CASO_PROFE, RAIZ, caso_dict, dag_aleatorio, duracion_dag


def _caso(t, c, d, a, completas, B_conjunto, aristas=None, ids=None):
    """Caso con costos de auditoría a_j y presupuesto conjunto."""
    caso = caso_dict(t, c, d, 0, aristas=aristas, completas=completas, ids=ids,
                     extra_params={"presupuesto_conjunto_aceleracion_y_auditoria": B_conjunto})
    for e, aj in zip(caso["etapas"], a):
        e["variaciones_auditoria"][0]["costo"] = aj
    return leer_instancia(caso)


def _monitor_v2():
    caso = json.loads((RAIZ / "casos_monitor" / "variante_2.json").read_text(encoding="utf-8"))
    caso["parametros"]["presupuesto_aceleracion_B"] = 0  # hasta el commit 7 el lector lo exige
    return leer_instancia(caso, "variante_2")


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
