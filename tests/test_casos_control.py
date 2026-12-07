"""Casos de control de la guía (Segunda_Entrega_2026B.pdf, Tablas 4.1 y 4.3).

Variante 3 (la del G3 de dos personas): aristas A→B, A→C, B→C, C→D, B = 4. La heurística devuelve
{B} con duración 35; la enumeración devuelve {C} con duración 28. La variante 4 (cruces) es para
equipos de tres; se deja como prueba extra del exacto general y de los desempates.
"""

import json

import ejecutar_casos
from ada import variante3
from ada.entrada import leer_instancia
from helpers import RAIZ

CONTROL = RAIZ / "casos_control"


def _acel(sol, inst):
    return [inst.etapas[k].id for k in range(inst.n) if sol.x[k]]


# ------------------------------------------------------------------ variante 3 (Tabla 4.1)
def test_control_v3_heuristica_devuelve_B_con_35():
    inst = leer_instancia(CONTROL / "control_variante_3_guia.json")
    h = variante3.heuristica(inst)
    assert _acel(h, inst) == ["B"] and (h.duracion_sin_acelerar, h.costo, h.duracion) == (39, 1, 35)
    assert [p["elegida"] for p in h.pasos] == ["B", None]  # después de B ya no cabe nada de la ruta


def test_control_v3_enumeracion_devuelve_C_con_28():
    inst = leer_instancia(CONTROL / "control_variante_3_guia.json")
    e = variante3.exacto_enumeracion(*variante3._datos(inst))
    assert _acel(e, inst) == ["C"] and (e.costo, e.duracion) == (4, 28)
    _, dp = variante3.exacto(inst)
    assert _acel(dp, inst) == ["C"] and dp.duracion == 28


def test_control_v3_en_el_programa(tmp_path):
    ruta = CONTROL / "control_variante_3_guia.json"
    assert ejecutar_casos.main([str(ruta), "--salida", str(tmp_path), "--repeticiones", "1"]) == 0
    carpeta = tmp_path / "caso_01_control_variante_3_guia"
    s = json.loads((carpeta / "variante3_salida.json").read_text(encoding="utf-8"))
    assert (s["heuristica"]["etapas_aceleradas"], s["heuristica"]["duracion_final"]) == (["B"], 35)
    assert (s["exacto"]["etapas_aceleradas"], s["exacto"]["duracion_final"]) == (["C"], 28)
    assert (s["enumeracion"]["etapas_aceleradas"], s["enumeracion"]["duracion_final"]) == (["C"], 28)
    assert json.loads((carpeta / "verificacion.json").read_text(encoding="utf-8"))["variante3"]["ok"] is True
    texto = (carpeta / "traza_legible.txt").read_text(encoding="utf-8")
    assert "elige B" in texto and "enumeración (código Gray): acelera ['C']" in texto


# ------------------------------------------------------------------ variante 4 (Tablas 4.2 y 4.3), extra
def test_control_v4_heuristica_B_F_con_22_y_ruta_final_A_C_E_F():
    inst = leer_instancia(CONTROL / "control_variante_4_guia.json")
    h = variante3.heuristica(inst)
    assert [p["elegida"] for p in h.pasos] == ["F", "B", None]
    assert sorted(_acel(h, inst)) == ["B", "F"] and h.duracion == 22
    assert [inst.etapas[k].id for k in h.ruta_critica] == ["A", "C", "E", "F"]
    assert h.pasos[0]["ruta_critica"] == ["A", "B", "E", "F"]  # empata con A→C→E→F: gana la lexicográfica


def test_control_v4_optimo_A_E_F_costo_7_duracion_15_ruta_A_B_E_F():
    inst = leer_instancia(CONTROL / "control_variante_4_guia.json")
    metodo, e = variante3.exacto(inst)
    assert metodo == variante3.METODO_GRAY
    assert _acel(e, inst) == ["A", "E", "F"] and (e.costo, e.duracion) == (7, 15)
    assert [inst.etapas[k].id for k in e.ruta_critica] == ["A", "B", "E", "F"]


def test_control_v4_la_mochila_sobre_una_sola_rama_engana():
    # la guía: la mochila sobre A→C→E→F puede devolver {A, C, F} y esa cadena bajaría a 14,
    # pero el flujo completo mide 20. La DP elige {C, E} (empata en ahorro 11) y pasa lo mismo.
    from ada import aceleracion, dag

    inst = leer_instancia(CONTROL / "control_variante_4_guia.json")
    idx = {e.id: k for k, e in enumerate(inst.etapas)}
    rama = [idx[x] for x in "ACEF"]
    t, c, d = ([getattr(inst.etapas[k], f) for k in rama] for f in "tcd")
    ahorro, decisiones, _ = aceleracion.dp_cadena(t, c, d, inst.B)
    assert ahorro == 11 and sum(t) - ahorro == 14
    de_la_dp = [inst.etapas[rama[x["posicion"] - 1]].id for x in decisiones if x["acelerar"]]
    for elegidas in (["A", "C", "F"], de_la_dp):
        assert sum(inst.etapas[idx[e]].d for e in elegidas) == 11
        assert sum(inst.etapas[idx[e]].c for e in elegidas) <= inst.B
        x = [1 if e.id in elegidas else 0 for e in inst.etapas]
        flujo = dag.duracion_con_aceleracion([e.t for e in inst.etapas], [e.d for e in inst.etapas], x,
                                             inst.sucesores)
        assert flujo.duracion == 20
