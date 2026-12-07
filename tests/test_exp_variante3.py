"""Pruebas de los experimentos e6 y e7 (variante 3)."""

import pytest

from ada import exp_variante3
from ada import experimentacion as ex


@pytest.fixture(scope="module")
def e6_rapido():
    return exp_variante3.e6(ex.Configuracion(rapido=True, repeticiones=1))


@pytest.fixture(scope="module")
def e7_rapido():
    return exp_variante3.e7(ex.Configuracion(rapido=True, repeticiones=1))


def test_e6_las_operaciones_son_exactamente_n_mas_m(e6_rapido):
    assert all(f["operaciones"] == f["n_mas_m"] == f["n"] + f["m"] for f in e6_rapido.filas)
    assert e6_rapido.ajustes["operaciones_igual_a_n_mas_m"] is True
    assert all(f["tiempo_min_s"] > 0 and f["tiempo_monticulo_min_s"] > 0 for f in e6_rapido.filas)
    assert e6_rapido.ajustes["cola_fifo"]["pendiente_esperada"] == 1


def test_e6_es_reproducible(e6_rapido):
    otra = exp_variante3.e6(ex.Configuracion(rapido=True, repeticiones=1))
    assert [(f["n"], f["m"], f["duracion"]) for f in otra.filas] == [(f["n"], f["m"], f["duracion"])
                                                                      for f in e6_rapido.filas]


def test_e7_gray_revisa_2_a_la_k_subconjuntos(e7_rapido):
    gray = [f for f in e7_rapido.filas if f["parte"] == "gray"]
    assert gray and all(f["subconjuntos"] == 2 ** f["k"] for f in gray)
    assert all(f["k"] == f["n"] for f in gray)  # todas las etapas son candidatas
    assert all(f["modelo"] == 2 ** f["k"] * (f["n"] + f["m"]) for f in gray)
    # con B enorme todos caben: una ruta más larga por subconjunto
    assert all(f["operaciones"] == f["subconjuntos"] * (f["n"] + f["m"]) for f in gray)


def test_e7_dp_por_ramas_en_los_dos_barridos(e7_rapido):
    filas = e7_rapido.filas
    contra_B = [f for f in filas if f["parte"] == "ramas_contra_B"]
    contra_n = [f for f in filas if f["parte"] == "ramas_contra_n"]
    assert len({f["n"] for f in contra_B}) == 1 and len({f["B"] for f in contra_n}) == 1
    assert all(f["k"] == exp_variante3.RAMAS for f in contra_B + contra_n)
    assert len({tuple(f) for f in filas}) == 1  # mismas columnas en todas las filas (CSV)
    assert {g.archivo for g in e7_rapido.graficas} == {"e7_gray", "e7_ramas"}


def test_e6_y_e7_estan_registrados():
    registro = ex.descubrir()
    assert "e6" in registro and "e7" in registro


# ---------------------------------------------------------------- e8


@pytest.fixture(scope="module")
def e8_rapido():
    return exp_variante3.e8(ex.Configuracion(rapido=True, repeticiones=1))


def test_e8_las_operaciones_son_ida_y_vuelta_por_cada_vuelta(e8_rapido):
    tiempo = [f for f in e8_rapido.filas if f["parte"] == "tiempo"]
    assert tiempo and all(f["operaciones"] == 2 * f["vueltas"] * (f["n"] + f["m"]) for f in tiempo)
    assert e8_rapido.ajustes["tiempo_contra_operaciones"]["pendiente_esperada"] == 1


def test_e8_la_heuristica_nunca_le_gana_al_exacto(e8_rapido):
    calidad = [f for f in e8_rapido.filas if f["parte"] == "calidad"]
    assert {f["familia"] for f in calidad} == {"capas_con_cruces", "ramas_sin_cruce", "cadena"}
    assert all(f["duracion_heuristica"] >= f["duracion_exacta"] for f in calidad)
    assert all(f["optima"] == (f["duracion_heuristica"] == f["duracion_exacta"]) for f in calidad)
    for familia in ("capas_con_cruces", "ramas_sin_cruce", "cadena"):
        aj = e8_rapido.ajustes[f"calidad_{familia}"]
        assert aj["instancias"] == 30 and aj["nunca_mejor_que_el_exacto"] is True
        assert 1 <= aj["razon_media"] <= aj["razon_maxima"]
    assert len({tuple(f) for f in e8_rapido.filas}) == 1  # mismas columnas (CSV)


def test_e8_esta_registrado():
    assert "e8" in ex.descubrir()
