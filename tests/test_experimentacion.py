"""Pruebas de las herramientas de experimentos y del script experimentos.py (E41, E45)."""

import gc
import json
import math
import random

import pytest

import experimentos
from ada import experimentacion as ex


# ---------------------------------------------------------------- ajustes


@pytest.mark.parametrize("p, c", [(1, 3.0), (2, 0.5), (3, 1e-6), (0.5, 7.0), (-1, 2.0)])
def test_ajuste_potencia_recupera_pendientes_exactas(p, c):
    xs = [10, 20, 40, 80, 160, 320]
    aj = ex.ajuste_potencia(xs, [c * x**p for x in xs])
    assert aj["pendiente"] == pytest.approx(p) and aj["constante"] == pytest.approx(c)
    assert aj["r2"] == pytest.approx(1.0) and aj["puntos"] == 6


def test_ajuste_potencia_con_ruido_queda_cerca():
    rng = random.Random(3)
    xs = [2**k for k in range(5, 16)]
    ys = [4e-9 * x**2 * (1 + rng.uniform(-0.1, 0.1)) for x in xs]
    aj = ex.ajuste_potencia(xs, ys)
    assert abs(aj["pendiente"] - 2) < 0.03 and aj["r2"] > 0.999


def test_n_log_n_da_pendiente_un_poco_mayor_que_1():
    xs = [2**k * 1000 for k in range(9)]
    aj = ex.ajuste_potencia(xs, [x * math.log(x) for x in xs])
    assert 1.0 < aj["pendiente"] < 1.2


def test_ajuste_lineal():
    aj = ex.ajuste_lineal([1, 2, 3, 4], [5, 7, 9, 11])
    assert (aj["a"], aj["b"], aj["r2"]) == (pytest.approx(2), pytest.approx(3), pytest.approx(1))
    assert ex.ajuste_lineal([1, 2, 3], [4, 4, 4])["r2"] == 1.0  # recta horizontal perfecta


@pytest.mark.parametrize("xs, ys", [([1], [1]), ([2, 2], [1, 3]), ([0, 1], [1, 2]), ([1, 2], [1, -1]), ([1, 2], [1])])
def test_ajustes_con_datos_invalidos(xs, ys):
    with pytest.raises(ValueError):
        ex.ajuste_potencia(xs, ys)


# ---------------------------------------------------------------- medición


def test_cronometrar_devuelve_tiempos_coherentes():
    t = ex.cronometrar(lambda: sum(range(1000)), repeticiones=4)
    assert t["repeticiones"] == 4 and 0 < t["minimo_s"] <= t["mediana_s"]


def test_cronometrar_repite_las_funciones_muy_rapidas():
    llamadas = []
    t = ex.cronometrar(lambda: llamadas.append(1), repeticiones=2, minimo_por_medicion_s=0.001)
    assert t["vueltas"] > 1 and len(llamadas) >= 2 * t["vueltas"]


def test_cronometrar_apaga_el_gc_y_lo_vuelve_a_prender_aunque_falle():
    estados = []
    ex.cronometrar(lambda: estados.append(gc.isenabled()), repeticiones=1, minimo_por_medicion_s=0)
    assert estados and not any(estados) and gc.isenabled()

    def falla():
        raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        ex.cronometrar(falla)
    assert gc.isenabled()


def test_cronometrar_no_prende_el_gc_si_estaba_apagado():
    gc.disable()
    try:
        ex.cronometrar(lambda: None, repeticiones=1, minimo_por_medicion_s=0)
        assert not gc.isenabled()
    finally:
        gc.enable()


# ---------------------------------------------------------------- registro y guardado


def test_registro_descubre_los_modulos_exp():
    registro = ex.descubrir()
    assert "e0" in registro and callable(registro["e0"][1])
    with pytest.raises(ValueError, match="ya está registrado"):
        ex.experimento("e0", "otro")(lambda cfg: None)


def test_orden_natural():
    assert sorted(["e10", "e2", "e0", "e1"], key=ex.orden_natural) == ["e0", "e1", "e2", "e10"]


def test_csv_ida_y_vuelta(tmp_path):
    filas = [{"n": 1, "t": 0.5, "nombre": "á"}, {"n": 2, "t": 1.25, "nombre": "b"}]
    ex.escribir_csv(tmp_path / "x.csv", filas)
    assert ex.leer_csv(tmp_path / "x.csv") == [{"n": "1", "t": "0.5", "nombre": "á"}, {"n": "2", "t": "1.25", "nombre": "b"}]


def test_guardar_sin_matplotlib_escribe_igual_los_datos(tmp_path, monkeypatch):
    monkeypatch.setattr(ex, "hay_matplotlib", lambda: False)
    g = ex.Grafica("fig", "t", "x", "y", [{"nombre": "s", "x": [1, 2], "y": [1, 2]}])
    r = ex.Resultado("eZ", "prueba", [{"n": 1}], {"a": {"pendiente": 1.23456789}}, [g])
    archivos = ex.guardar(r, tmp_path, ex.Configuracion())
    assert archivos == ["eZ.csv", "eZ.json"] and not (tmp_path / "fig.png").exists()
    datos = json.loads((tmp_path / "eZ.json").read_text(encoding="utf-8"))
    assert datos["ajustes"]["a"]["pendiente"] == 1.23457  # 6 cifras significativas
    assert any("matplotlib" in n for n in datos["notas"])
    assert datos["metadatos"]["python"] and datos["metadatos"]["configuracion"]["semilla"] == 2026


@pytest.mark.skipif(not ex.hay_matplotlib(), reason="matplotlib no está instalado")
def test_las_graficas_no_cambian_entre_corridas(tmp_path):
    g = ex.Grafica("fig", "t", "x", "y", [{"nombre": "s", "x": [1, 2, 4], "y": [1, 4, 16]},
                                         ex.serie_del_ajuste(ex.ajuste_potencia([1, 2, 4], [1, 4, 16]), [1, 2, 4])])
    ex.dibujar(g, tmp_path)
    primera = (tmp_path / "fig.pdf").read_bytes(), (tmp_path / "fig.png").read_bytes()
    ex.dibujar(g, tmp_path)
    assert ((tmp_path / "fig.pdf").read_bytes(), (tmp_path / "fig.png").read_bytes()) == primera


# ---------------------------------------------------------------- experimentos.py


def test_lista(capsys):
    assert experimentos.main(["--lista"]) == 0
    assert "e0" in capsys.readouterr().out


def test_experimento_desconocido(tmp_path, capsys):
    assert experimentos.main(["--solo", "e99", "--salida", str(tmp_path)]) == 2
    assert "e99" in capsys.readouterr().err


def test_corrida_rapida_de_la_calibracion(tmp_path):
    assert experimentos.main(["--solo", "e0", "--rapido", "--sin-graficas", "--salida", str(tmp_path)]) == 0
    filas = ex.leer_csv(tmp_path / "e0.csv")
    assert {f["funcion"] for f in filas} == {"lineal", "cuadratica", "ordenar"}
    assert all(float(f["tiempo_min_s"]) > 0 and f["repeticiones"] == "3" for f in filas)
    ajustes = json.loads((tmp_path / "e0.json").read_text(encoding="utf-8"))["ajustes"]
    # Es una medición real: con la máquina ocupada las pendientes se mueven. Aquí solo se exige lo que no
    # depende del reloj ajeno; que el ajuste dé la pendiente correcta lo prueban los tests con datos sintéticos.
    pendientes = {k: ajustes[k]["pendiente"] for k in ("lineal", "cuadratica", "ordenar")}
    assert all(math.isfinite(p) for p in pendientes.values())
    assert pendientes["cuadratica"] > pendientes["lineal"]
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["experimentos"]["e0"]["rapido"] is True


def test_misma_semilla_mismos_tamanos_y_datos(tmp_path):
    for k in (1, 2):
        experimentos.main(["--solo", "e0", "--rapido", "--sin-graficas", "--salida", str(tmp_path / str(k))])
    filas = [ex.leer_csv(tmp_path / str(k) / "e0.csv") for k in (1, 2)]
    sin_tiempos = [[(f["funcion"], f["n"]) for f in fs] for fs in filas]
    assert sin_tiempos[0] == sin_tiempos[1]


def test_solo_conserva_en_el_resumen_lo_ya_corrido(tmp_path, monkeypatch):
    monkeypatch.setitem(ex.REGISTRO, "e98", ("falso", lambda cfg: ex.Resultado("e98", "falso", [{"n": 1}])))
    experimentos.main(["--solo", "e0", "--rapido", "--sin-graficas", "--salida", str(tmp_path)])
    experimentos.main(["--solo", "e98", "--salida", str(tmp_path)])
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert list(resumen["experimentos"]) == ["e0", "e98"]


# ---------------------------------------------------------------- hallazgos de la batería del bloque 2


@pytest.mark.parametrize("xs, ys", [([1, 2, float("nan")], [1, 2, 3]), ([1, 2, 3], [1, float("inf"), 3])])
def test_ajustes_rechazan_valores_no_finitos(xs, ys):
    with pytest.raises(ValueError, match="finitos"):
        ex.ajuste_lineal(xs, ys)
    with pytest.raises(ValueError, match="finitos"):
        ex.ajuste_potencia(xs, ys)


@pytest.mark.parametrize("xs, ys", [([1e-300, 1e300], [1, 2]), ([1, 1e300, 2], [1e300, 1, 3])])
def test_valores_gigantes_desbordan_el_lineal_pero_no_el_log_log(xs, ys):
    with pytest.raises(ValueError, match="grandes"):
        ex.ajuste_lineal(xs, ys)
    aj = ex.ajuste_potencia(xs, ys)  # en log son números normales (log 1e300 ≈ 690)
    assert all(math.isfinite(aj[k]) for k in ("pendiente", "constante", "r2"))


def test_el_json_siempre_es_estandar(tmp_path):
    from fractions import Fraction

    r = ex.Resultado("eX", "t", [{"n": 1}], {"a": float("nan"), "b": float("inf"), "c": Fraction(1, 3), "d": [2.0]})
    ex.guardar(r, tmp_path, ex.Configuracion())
    texto = (tmp_path / "eX.json").read_text(encoding="utf-8")
    assert "NaN" not in texto and "Infinity" not in texto
    assert json.loads(texto)["ajustes"] == {"a": None, "b": None, "c": 0.333333, "d": [2.0]}


@pytest.mark.parametrize("contenido", ["{", "[]", "null", '"texto"', '{"experimentos": 5}'])
def test_resumen_danado_no_tumba_la_corrida(tmp_path, contenido):
    (tmp_path / "resumen.json").write_text(contenido, encoding="utf-8")
    assert experimentos.main(["--solo", "e0", "--rapido", "--sin-graficas", "--salida", str(tmp_path)]) == 0
    assert list(json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))["experimentos"]) == ["e0"]


def test_salida_que_es_un_archivo(tmp_path, capsys):
    (tmp_path / "x").write_text("no soy carpeta", encoding="utf-8")
    assert experimentos.main(["--solo", "e0", "--salida", str(tmp_path / "x")]) == 2
    assert "no una carpeta" in capsys.readouterr().err


def test_descubrir_importa_todo_modulo_exp_y_nada_mas(monkeypatch):
    import importlib
    import pkgutil
    from collections import namedtuple

    Modulo = namedtuple("Modulo", "name")
    monkeypatch.setattr(pkgutil, "iter_modules",
                        lambda ruta: [Modulo("exp_zeta"), Modulo("exp_alfa"), Modulo("experimentacion"), Modulo("dag")])
    importados = []
    monkeypatch.setattr(importlib, "import_module", lambda nombre: importados.append(nombre))
    ex.descubrir()
    assert importados == ["ada.exp_alfa", "ada.exp_zeta"]
