"""Pruebas de docs/generar_tablas_variantes.py: las tablas y cifras de las variantes salen de los resultados."""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def _modulo():
    spec = importlib.util.spec_from_file_location("generar_tablas_variantes", RAIZ / "docs" / "generar_tablas_variantes.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _correr(raiz):
    """Corre el generador sobre otra raíz y devuelve las definiciones {nombre: valor}."""
    gen = _modulo()
    gen.RAIZ = raiz
    (raiz / "docs").mkdir(exist_ok=True)
    assert gen.main() == 0
    texto = (raiz / "docs" / "tablas_variantes.tex").read_text(encoding="utf-8")
    definiciones = dict.fromkeys(re.findall(r"\\newcommand\{\\(\w+)\}", texto))
    definiciones.update(re.findall(r"^\\newcommand\{\\(\w+)\}\{(.*)\}$", texto, re.M))
    return texto, definiciones


def _ejecutar(origen, salida):
    r = subprocess.run([sys.executable, str(RAIZ / "ejecutar_casos.py"), *map(str, origen), "--salida", str(salida),
                        "--repeticiones", "1"], capture_output=True, text=True, cwd=RAIZ)
    assert r.returncode == 0, r.stderr


@pytest.fixture(scope="module")
def raiz_con_resultados(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("raiz")
    shutil.copytree(RAIZ / "casos", raiz / "casos")
    _ejecutar([RAIZ / "casos"], raiz / "resultados")
    propios = [RAIZ / "casos_propios" / f for f in ("propio_01_ejemplo_informe_n4.json", "propio_08_infactible.json",
                                                    "propio_13_auditoria_con_costos.json")]
    _ejecutar(propios, raiz / "resultados_propios")
    _ejecutar([RAIZ / "casos_monitor"], raiz / "resultados_monitor")
    for k in (3, 4):
        _ejecutar([RAIZ / "casos_control" / f"control_variante_{k}_guia.json"], raiz / f"resultados_control_v{k}")
    return raiz


def test_sin_resultados_no_define_nada(tmp_path):
    texto, definiciones = _correr(tmp_path)
    assert definiciones == {}
    assert texto.startswith("% Archivo generado")


def test_resumen_de_antes_de_las_variantes_no_rompe(tmp_path):
    (tmp_path / "resultados_propios").mkdir()
    viejo = {"casos": [{"caso": "propio_01", "carpeta": "x", "verifica_parte1": True}]}
    (tmp_path / "resultados_propios" / "resumen.json").write_text(json.dumps(viejo), encoding="utf-8")
    _, definiciones = _correr(tmp_path)
    assert "TablaVariantesPropios" not in definiciones


def test_cifras_del_caso_de_la_profesora(raiz_con_resultados):
    _, d = _correr(raiz_con_resultados)
    assert d["VUnoProfeVoraz"] == "27" and d["VUnoProfeExacto"] == "26"
    assert d["VUnoProfeD"] == "4" and d["VUnoProfeHd"] == "2{,}083" and d["VUnoProfeRazon"] == "1{,}038"
    assert d["VDosProfePresupuesto"] == "100" and d["VDosProfeExacto"] == "445" and d["VDosProfeVoraz"] == "446"
    assert d["VTresProfeExacto"] == "446" and d["VTresProfeHeuristica"] == "446"


def test_tabla_de_la_profesora(raiz_con_resultados):
    texto, _ = _correr(raiz_con_resultados)
    assert "E01, E16, E06, E13 · costo 27" in texto
    assert "E11, E12, E13, E14 · costo 26 · óptimo probado en 88 nodos" in texto
    assert "acelera con 74: duración 445" in texto and "acelera con 73: duración 446" in texto
    assert "Exacto: programación dinámica por ramas" in texto


def _fila(texto, caso):
    linea = next(l for l in texto.splitlines() if l.startswith(f"\\texttt{{{caso}}}"))
    return [c.strip() for c in linea.rstrip("\\ ").split("&")][1:]


def test_tabla_de_casos_propios(raiz_con_resultados):
    texto, d = _correr(raiz_con_resultados)
    assert d["NumCasosPropios"] == "3"
    assert _fila(texto, "01\\_ejemplo\\_informe\\_n4") == ["12", "12", "17", "17", "26", "26", "sí"]
    assert _fila(texto, "08\\_infactible") == ["infact."] * 4 + ["15", "15", "sí"]
    assert _fila(texto, "13\\_auditoria\\_con\\_costos") == ["50", "25", "no alcanza", "45", "52", "52", "sí"]


def test_tabla_del_monitor(raiz_con_resultados):
    texto, d = _correr(raiz_con_resultados)
    assert d["NumCasosMonitor"] == "4"
    assert _fila(texto, "variante\\_1") == ["14", "13", "--", "--", "90", "90", "sí"]
    assert _fila(texto, "variante\\_2") == ["10", "7", "93", "89", "--", "--", "sí"]
    assert _fila(texto, "variante\\_4") == ["1", "1", "--", "--", "52", "49", "sí"]


def test_exacto_no_probado_lleva_asterisco():
    gen = _modulo()
    fila = {"aplica_v1": True, "factible_v1": True, "costo_v1_voraz": 61, "costo_v1_exacto": 61, "optimo_probado_v1": False}
    assert gen._celda_v1(fila, "exacto") == "61$^{*}$"
    assert gen._verifica({"verifica_parte1": True, "verifica_v1": False}) == "NO"


def test_tabla_de_los_controles_de_la_guia(raiz_con_resultados):
    texto, d = _correr(raiz_con_resultados)
    assert "TablaVariantesControl" in d
    assert _fila(texto, "control\\_variante\\_3\\_guia")[-3:] == ["35", "28", "sí"]
    assert _fila(texto, "control\\_variante\\_4\\_guia")[-3:] == ["22", "15", "sí"]


def test_sin_resultados_de_control_no_hay_tabla_de_control(tmp_path):
    _, d = _correr(tmp_path)
    assert "TablaVariantesControl" not in d
