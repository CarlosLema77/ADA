"""Pruebas de los experimentos e1 y e2 (Parte 1: programación dinámica)."""

import pytest

from ada import exp_aceleracion
from ada import experimentacion as ex


@pytest.fixture(scope="module")
def e1_rapido():
    return exp_aceleracion.e1(ex.Configuracion(rapido=True, repeticiones=1))


@pytest.fixture(scope="module")
def e2_rapido():
    return exp_aceleracion.e2(ex.Configuracion(rapido=True, repeticiones=1))


def test_e1_tiene_los_dos_barridos_y_las_celdas(e1_rapido):
    filas = e1_rapido.filas
    assert {f["barrido"] for f in filas} == {"n_con_B_fijo", "B_con_n_fijo"}
    assert all(f["celdas"] == (f["n"] + 1) * (f["B"] + 1) for f in filas)
    assert all(f["B"] == exp_aceleracion.B_FIJO for f in filas if f["barrido"] == "n_con_B_fijo")
    assert all(f["n"] == exp_aceleracion.N_FIJO for f in filas if f["barrido"] == "B_con_n_fijo")
    assert all(f["tiempo_min_s"] > 0 for f in filas)
    assert len({tuple(f) for f in filas}) == 1  # mismas columnas en todas las filas (CSV)


def test_e1_ajustes_y_graficas(e1_rapido):
    aj = e1_rapido.ajustes
    for clave in ("n_con_B_fijo", "B_con_n_fijo", "contra_celdas"):
        assert aj[clave]["pendiente_esperada"] == 1 and aj[clave]["puntos"] >= 3
    assert {g.archivo for g in e1_rapido.graficas} == {"e1_barridos", "e1_celdas"}


def test_e2_sube_B_por_bits_y_c_max_con_el(e2_rapido):
    filas = e2_rapido.filas
    assert [f["B"] for f in filas] == [2 ** f["bits_de_B"] for f in filas]
    assert all(f["c_max"] == max(1, f["B"] // 10) for f in filas)
    aj = e2_rapido.ajustes["contra_B"]
    assert aj["factor_por_bit"] == pytest.approx(2 ** aj["pendiente"])
    assert e2_rapido.graficas[0].log_x is False and e2_rapido.graficas[0].log_y is True


def test_el_ahorro_no_depende_del_reloj():
    a = exp_aceleracion.e2(ex.Configuracion(rapido=True, repeticiones=1)).filas
    b = exp_aceleracion.e2(ex.Configuracion(rapido=True, repeticiones=1)).filas
    assert [f["ahorro"] for f in a] == [f["ahorro"] for f in b]


def test_ajuste_con_cola():
    aj = exp_aceleracion.ajuste_con_cola([1, 2, 4, 8], [1, 4, 16, 64], 2)
    assert aj["pendiente"] == pytest.approx(2) and aj["pendiente_ultimos_3"] == pytest.approx(2)
    assert "pendiente_ultimos_3" not in exp_aceleracion.ajuste_con_cola([1, 2], [1, 2], 1)


def test_e1_y_e2_estan_registrados():
    registro = ex.descubrir()
    assert "e1" in registro and "e2" in registro
