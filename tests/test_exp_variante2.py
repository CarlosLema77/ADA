"""Pruebas del experimento e5 (variante 2: pérdida del voraz según la holgura)."""

import pytest

from ada import exp_variante2
from ada import experimentacion as ex


@pytest.fixture(scope="module")
def e5_rapido():
    return exp_variante2.e5(ex.Configuracion(rapido=True, repeticiones=1))


def test_e5_nunca_viola_la_cota(e5_rapido):
    assert e5_rapido.ajustes["violaciones_totales"] == 0
    assert all(f["dentro_de_la_cota"] for f in e5_rapido.filas if f["voraz_alcanza"])


def test_e5_el_presupuesto_es_a_estrella_mas_la_holgura(e5_rapido):
    filas = e5_rapido.filas
    assert all(f["B_conjunto"] == f["a_estrella"] + f["holgura"] for f in filas)
    assert all(f["a_g"] >= f["a_estrella"] for f in filas)
    # el voraz no alcanza justo cuando a_g > B
    assert all(f["voraz_alcanza"] == (f["a_g"] <= f["B_conjunto"]) for f in filas)
    assert all(f["perdida"] >= 0 for f in filas if f["voraz_alcanza"])
    assert len({tuple(f) for f in filas}) == 1  # mismas columnas (CSV)


def test_e5_con_holgura_cero_el_voraz_casi_nunca_alcanza(e5_rapido):
    h0 = e5_rapido.ajustes["holgura_0"]
    assert h0["instancias"] == 20 and h0["voraz_no_alcanza_porcentaje"] > 0
    # si alcanza con holgura 0, a_g = a* y no hay pérdida
    assert h0["perdida_maxima"] in (None, 0)
    assert {g.archivo for g in e5_rapido.graficas} == {"e5_perdida", "e5_alcanza"}


def test_e5_es_reproducible(e5_rapido):
    otra = exp_variante2.e5(ex.Configuracion(rapido=True, repeticiones=1))
    assert otra.filas == e5_rapido.filas


def test_resumen_sin_instancias_que_alcancen():
    filas = [{"voraz_alcanza": False, "perdida": "", "cota": "", "dentro_de_la_cota": ""}]
    r = exp_variante2.resumen(filas)
    assert r["voraz_no_alcanza_porcentaje"] == 100 and r["perdida_media"] is None
    assert r["violaciones_de_la_cota"] == 0


def test_e5_esta_registrado():
    assert "e5" in ex.descubrir()


# ---------------------------------------------------------------- e9


@pytest.fixture(scope="module")
def e9_rapido():
    return exp_variante2.e9(ex.Configuracion(rapido=True, repeticiones=1))


def test_e9_mide_las_piezas_de_T_en_los_dos_barridos(e9_rapido):
    filas = e9_rapido.filas
    assert {f["barrido"] for f in filas} == {"contra_n", "contra_holgura"}
    assert all(f["celdas_dp"] == (f["n"] + 1) * (f["holgura"] + 1) for f in filas)
    assert all(f[f"tiempo_{p}_s"] > 0 for f in filas for p in ("total", "dp", "voraz", "cobertura"))
    assert all(f["holgura"] == exp_variante2.HOLGURA_FIJA for f in filas if f["barrido"] == "contra_n")
    assert all(f["n"] == exp_variante2.N_FIJO for f in filas if f["barrido"] == "contra_holgura")
    assert len({tuple(f) for f in filas}) == 1  # mismas columnas (CSV)


def test_e9_ajustes_y_graficas(e9_rapido):
    aj = e9_rapido.ajustes
    assert aj["contra_n_dp"]["pendiente_esperada"] == 1 and aj["contra_holgura_voraz"]["pendiente_esperada"] == 0
    assert aj["dp_contra_celdas"]["pendiente_esperada"] == 1 and aj["todas_probadas"] is True
    assert {g.archivo for g in e9_rapido.graficas} == {"e9_contra_n", "e9_contra_holgura"}


def test_e9_esta_registrado():
    assert "e9" in ex.descubrir()
