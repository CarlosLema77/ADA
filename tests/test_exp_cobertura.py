"""Pruebas de los experimentos e3 y e4 (E42)."""

import sys
from fractions import Fraction

import pytest

from ada import auditoria, exp_cobertura, sinteticas
from ada import experimentacion as ex


@pytest.fixture(scope="module")
def e3_rapido():
    return exp_cobertura.e3(ex.Configuracion(rapido=True, repeticiones=1))


@pytest.fixture(scope="module")
def e4_rapido():
    return exp_cobertura.e4(ex.Configuracion(rapido=True, repeticiones=1))


# ---------------------------------------------------------------- conteos


@pytest.mark.parametrize("n, r", [(1, 1), (10, 6), (4, 10), (30, 20), (17, 9)])
def test_el_ciclo_interno_contado_es_el_de_la_formula(n, r):
    R, conjuntos, _ = exp_cobertura._candidatos(sinteticas.peor_caso_voraz(n, r))
    assert exp_cobertura.ciclo_interno_contado(R, conjuntos) == sinteticas.trabajo_voraz_peor_caso(n, r)["total"]


def test_lineas_ejecutadas_cuenta_solo_los_algoritmos_y_devuelve_el_rastreo():
    R, conjuntos, costos = exp_cobertura._candidatos(sinteticas.peor_caso_voraz(12, 8))
    antes = sys.gettrace()
    cardinal = exp_cobertura.lineas_ejecutadas(lambda: auditoria.voraz(R, conjuntos, con_traza=False))
    assert cardinal > 0 and sys.gettrace() is antes
    assert exp_cobertura.lineas_ejecutadas(lambda: sum(range(1000))) == 0  # código de este archivo: no cuenta
    # es determinista y crece con el tamaño
    assert exp_cobertura.lineas_ejecutadas(lambda: auditoria.voraz(R, conjuntos, con_traza=False)) == cardinal
    R2, c2, _ = exp_cobertura._candidatos(sinteticas.peor_caso_voraz(24, 16))
    assert exp_cobertura.lineas_ejecutadas(lambda: auditoria.voraz(R2, c2, con_traza=False)) > 4 * cardinal


def test_pendientes_locales():
    assert exp_cobertura._pendientes_locales([1, 2, 4], [1, 4, 16]) == [2.0, 2.0]


def test_optimo_usa_el_metodo_que_cabe():
    # familia adversa con r = 60: la DP sobre categorías necesitaría 2^60 casillas; se enumeran subconjuntos
    R, conjuntos, costos = exp_cobertura._candidatos(sinteticas.familia_adversa_cardinal(5))
    assert R == 60 and exp_cobertura._optimo(R, conjuntos, costos) == 2
    assert exp_cobertura._optimo(3, [[0], [1], [2], [0, 1, 2]], [1, 1, 1, 5]) == 3


# ---------------------------------------------------------------- e3


def test_e3_mide_los_dos_voraces_en_todos_los_barridos(e3_rapido):
    filas = e3_rapido.filas
    assert {f["algoritmo"] for f in filas} == {"cardinal", "ponderado"}
    assert {f["barrido"] for f in filas if f["parte"] == "peor_caso"} == {"n_con_r_fijo", "r_con_n_fijo", "n_igual_r"}
    assert all(f["tiempo_min_s"] > 0 for f in filas)
    assert all(f["vueltas_del_voraz"] == min(f["n"], f["r"] - f["r"] // 2) for f in filas if f["parte"] == "peor_caso")
    assert len({tuple(f) for f in filas}) == 1  # todas las filas tienen las mismas columnas (CSV)


def test_e3_el_conteo_coincide_con_la_formula_y_hay_ajustes(e3_rapido):
    aj = e3_rapido.ajustes
    assert aj["ciclo_interno_igual_a_la_formula"]["todos_iguales"] is True
    assert aj["ciclo_interno_igual_a_la_formula"]["puntos_revisados"] > 0
    for algoritmo in ("cardinal", "ponderado"):
        for barrido, esperada in (("n_con_r_fijo", 1), ("r_con_n_fijo", 2), ("n_igual_r", 3)):
            assert aj[f"{algoritmo}_{barrido}"]["pendiente_esperada"] == esperada
        assert 0.5 < aj[f"{algoritmo}_lineas_vs_modelo"]["pendiente"] < 1.2  # el conteo no depende del reloj
    assert {g.archivo for g in e3_rapido.graficas} == {"e3_barridos_cardinal", "e3_barridos_ponderado",
                                                       "e3_modelo", "e3_lineas", "e3_azar"}


def test_e3_las_lineas_no_dependen_del_reloj():
    a = exp_cobertura.e3(ex.Configuracion(rapido=True, repeticiones=1)).filas
    b = exp_cobertura.e3(ex.Configuracion(rapido=True, repeticiones=1)).filas
    assert [f["lineas_ejecutadas"] for f in a] == [f["lineas_ejecutadas"] for f in b]


# ---------------------------------------------------------------- e4


def test_e4_no_hay_violaciones_de_la_cota(e4_rapido):
    aj = e4_rapido.ajustes
    assert aj["violaciones_totales"] == 0
    for grupo in ("sin_costos", "con_costos"):
        assert aj[grupo]["instancias"] == 150 and aj[grupo]["violaciones_de_la_cota"] == 0
        assert 1 <= aj[grupo]["razon_media"] <= aj[grupo]["razon_maxima"]
    assert all(f["dentro_de_la_cota"] for f in e4_rapido.filas)


def test_e4_las_familias_adversas_muestran_que_la_cota_es_ajustada(e4_rapido):
    for f in e4_rapido.ajustes["adversa_ponderada"]:
        k = f["d"]
        L = Fraction(sinteticas.familia_adversa_ponderada(k)["etapas"][-1]["variaciones_auditoria"][0]["costo"] - 1)
        assert f["razon"] == pytest.approx(float(L * sinteticas.H(k) / (L + 1)), abs=1e-6)
    for f, m in zip(e4_rapido.ajustes["adversa_cardinal"], range(3, 6)):
        assert (f["costo_voraz"], f["optimo"]) == (m - 1, 2)


def test_e4_es_reproducible_con_la_misma_semilla(e4_rapido):
    otra = exp_cobertura.e4(ex.Configuracion(rapido=True, repeticiones=1))
    assert otra.filas == e4_rapido.filas
    distinta = exp_cobertura.e4(ex.Configuracion(rapido=True, repeticiones=1, semilla=1))
    assert distinta.filas != e4_rapido.filas


def test_e3_y_e4_estan_registrados():
    registro = ex.descubrir()
    assert "e3" in registro and "e4" in registro


@pytest.mark.skipif(not ex.hay_matplotlib(), reason="matplotlib no está instalado")
def test_linea_de_referencia_se_dibuja(tmp_path):
    g = ex.Grafica("ref", "t", "x", "y", [{"nombre": "p", "x": [1, 2], "y": [1, 2]},
                                         {"nombre": "cota", "x": [1, 2], "y": [2, 3], "estilo": "linea",
                                          "referencia": True}], log_x=False, log_y=False)
    assert ex.dibujar(g, tmp_path) == ["ref.pdf", "ref.png"]


def test_e3_la_columna_del_modelo_es_n_r_min(e3_rapido):
    assert all(f["modelo_n_r_min"] == f["n"] * f["r"] * min(f["n"], f["r"]) for f in e3_rapido.filas)


def test_e4_cuenta_las_violaciones_cuando_las_hay():
    filas = [{"costo_voraz": 3, "optimo": 1, "dentro_de_la_cota": False},
             {"costo_voraz": 2, "optimo": 2, "dentro_de_la_cota": True}]
    resumen = exp_cobertura._resumen(filas)
    assert resumen["violaciones_de_la_cota"] == 1 and resumen["voraz_optimo_porcentaje"] == 50
    assert resumen["razon_maxima"] == 3 and resumen["razon_media"] == 2
