"""Pruebas de las macros que docs/generar_tablas.py saca de los experimentos y de los ejemplos de A."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "docs"))

import macros_ejemplos_a  # noqa: E402
import macros_experimentos  # noqa: E402


def _definiciones(lineas):
    texto = "\n".join(lineas)
    nombres = dict.fromkeys(re.findall(r"\\newcommand\{\\(\w+)\}", texto))
    nombres.update(re.findall(r"^\\newcommand\{\\(\w+)\}\{(.*)\}$", texto, re.M))
    return nombres


def _provistas(archivo):
    texto = (RAIZ / "docs" / archivo).read_text(encoding="utf-8")
    return set(re.findall(r"\\providecommand\{\\(\w+)\}", texto)) - {"FiguraExp"}


def _experimento(carpeta, exp, ajustes, meta=None):
    datos = {"experimento": exp, "ajustes": ajustes,
             "metadatos": meta or {"configuracion": {"repeticiones": 7, "semilla": 2026}}}
    (carpeta / f"{exp}.json").write_text(json.dumps(datos), encoding="utf-8")


# ---------------------------------------------------------------- experimentos


def test_carpeta_vacia_no_define_nada(tmp_path):
    assert macros_experimentos.macros_experimentos(tmp_path) == []


def test_define_todas_las_macros_de_la_seccion_de_b():
    """Cada \\providecommand de seccion_experimentos.tex debe tener su macro generada (mismo nombre)."""
    generadas = _definiciones(macros_experimentos.macros_experimentos(RAIZ / "resultados_experimentos"))
    assert _provistas("seccion_experimentos.tex") <= set(generadas)


def test_clave_que_falta_solo_quita_esa_macro(tmp_path):
    _experimento(tmp_path, "e6", {"cola_fifo": {"pendiente": 1.0123, "pendiente_ultimos_3": 0.98}})
    d = _definiciones(macros_experimentos.macros_experimentos(tmp_path))
    assert d["EseisFifo"] == "1{,}01" and d["EseisFifoUlt"] == "0{,}98"
    assert "EseisHeap" not in d and "EseisOperaciones" not in d
    assert d["EseisRepeticiones"] == "7"


def test_menos_cero_sale_como_cero(tmp_path):
    _experimento(tmp_path, "e9", {"contra_holgura_cobertura": {"pendiente": -0.0001, "pendiente_ultimos_3": 0.2}})
    assert _definiciones(macros_experimentos.macros_experimentos(tmp_path))["EnueveHCob"] == "0{,}00"


def test_si_no_y_segundos(tmp_path):
    _experimento(tmp_path, "e9", {"todas_probadas": False})
    (tmp_path / "resumen.json").write_text(json.dumps({"experimentos": {"e9": {"segundos": 59.9}}}), encoding="utf-8")
    d = _definiciones(macros_experimentos.macros_experimentos(tmp_path))
    assert d["EnueveProbadas"] == "no" and d["EnueveSegundos"] == "60"


def test_maquina_legible():
    meta = {"sistema": "Windows 11", "python": "3.12.9", "implementacion": "CPython",
            "procesador": "AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD"}
    assert macros_experimentos.maquina(meta) == ("Windows~11, Python~3.12.9 (CPython), procesador "
                                                 "AMD Ryzen serie 6000 (familia~25, modelo~68)")
    meta["procesador"] = "Intel64 Family 6 Model 999 Stepping 1, GenuineIntel"
    assert macros_experimentos.maquina(meta).endswith("procesador Intel (familia~6, modelo~999)")
    meta["procesador"] = "arm_64"
    assert macros_experimentos.maquina(meta).endswith("procesador arm\\_64")


def test_maquina_de_b_y_de_a(tmp_path):
    meta_b = {"sistema": "Windows 11", "python": "3.13.0", "implementacion": "CPython",
              "procesador": "Intel64 Family 6 Model 154 Stepping 3, GenuineIntel", "configuracion": {"repeticiones": 7}}
    _experimento(tmp_path, "e0", {}, meta_b)
    d = _definiciones(macros_experimentos.macros_experimentos(tmp_path))
    assert d["ExpMaquina"].endswith("Intel de 12.ª generación (familia~6, modelo~154)")
    assert "ExpMaquinaA" not in d


def test_tablas_e5_y_e8(tmp_path):
    h = {"instancias": 200, "voraz_no_alcanza_porcentaje": 73.0, "voraz_optimo_porcentaje": 100.0, "perdida_media": 0.0,
         "perdida_maxima": 0, "cota_media": 39.0, "perdida_sobre_cota_maxima": 0.0, "violaciones_de_la_cota": 0}
    _experimento(tmp_path, "e5", {"holgura_10": h, "holgura_0": h, "violaciones_totales": 0})
    c = {"instancias": 300, "optima_porcentaje": 77.0, "razon_media": 1.01, "razon_maxima": 1.25,
         "nunca_mejor_que_el_exacto": True}
    _experimento(tmp_path, "e8", {"calidad_cadena": c})
    texto = "\n".join(macros_experimentos.macros_experimentos(tmp_path))
    filas_e5 = re.findall(r"^(\d+) & 73\{,\}0", texto, re.M)
    assert filas_e5 == ["0", "10"]  # ordenadas por holgura
    assert "Cadena ($n=30$) & DP por ramas & 300 & 77{,}0" in texto
    assert _definiciones(texto.splitlines())["EcincoInstancias"] == "400"


# ---------------------------------------------------------------- ejemplos de A


@pytest.fixture(scope="module")
def raiz_ejemplos(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("raiz")
    for origen, salida in ((RAIZ / "casos_monitor" / "variante_2.json", "resultados_monitor"),
                           (RAIZ / "casos_control" / "control_variante_3_guia.json", "resultados_control_v3")):
        r = subprocess.run([sys.executable, str(RAIZ / "ejecutar_casos.py"), str(origen), "--salida",
                            str(raiz / salida), "--repeticiones", "1"], capture_output=True, text=True, cwd=RAIZ)
        assert r.returncode == 0, r.stderr
    return raiz


def test_ejemplos_sin_carpetas(tmp_path):
    assert macros_ejemplos_a.macros_ejemplos_a(tmp_path) == []


def test_ejemplo_del_monitor_variante2(raiz_ejemplos):
    d = _definiciones(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos))
    assert (d["EjVDosMonAEstrella"], d["EjVDosMonAg"], d["EjVDosMonPerdida"]) == ("7", "10", "4")
    assert d["EjVDosMonAuditExacto"] == "E01, E02" and d["EjVDosMonAuditVoraz"] == "E03, E01, E02"
    assert (d["EjVDosMonRho"], d["EjVDosMonCota"], d["EjVDosMonHdA"]) == ("3/2", "13{,}5", "14{,}6")
    assert (d["EjVDosMonN"], d["EjVDosMonFilas"], d["EjVDosMonColumnas"]) == ("10", "11", "24")
    assert d["EjVDosMonVueltas"].startswith("E03 (razón $3/4$), luego E01")
    tabla = "\n".join(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos))
    assert "$7=a^*$ & 23 & 31 & 89 & exacto" in tabla and "$10=a_g$ & 20 & 27 & 93 & voraz" in tabla


def test_control_de_la_guia_variante3(raiz_ejemplos):
    d = _definiciones(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos))
    assert (d["EjCtlTresHeurEtapas"], d["EjCtlTresHeurCosto"], d["EjCtlTresHeurDur"]) == ("B", "1", "35")
    assert (d["EjCtlTresExEtapas"], d["EjCtlTresExCosto"], d["EjCtlTresExDur"]) == ("C", "4", "28")
    assert d["EjCtlTresDurSin"] == "39" and d["EjCtlTresEnumEtapas"] == "C"


def test_traza_de_la_heuristica_en_el_control(raiz_ejemplos):
    texto = "\n".join(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos))
    assert "1 & 39 & A$\\to$B$\\to$C$\\to$D & B ($4/1$), C ($11/4$) & B & 1" in texto
    assert "2 & 35 & A$\\to$B$\\to$C$\\to$D & ninguna & se detiene & 1" in texto


def test_seccion_variante3_solo_usa_macros_que_se_generan(raiz_ejemplos):
    generadas = set(_definiciones(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos)))
    assert _provistas("seccion_variante3.tex") <= generadas


def test_seccion_experimentos_a_solo_usa_macros_que_se_generan():
    """Cada macro de experimentos que usa seccion_experimentos_a.tex sale de resultados_experimentos/."""
    texto = (RAIZ / "docs" / "seccion_experimentos_a.tex").read_text(encoding="utf-8")
    usadas = set(re.findall(r"\\((?:E(?:uno|dos|cinco|seis|siete|ocho|nueve)|ExpMaquina|ExpSemilla|ExpRepeticiones"
                            r"|TablaE)\w*)", texto))
    generadas = set(_definiciones(macros_experimentos.macros_experimentos(RAIZ / "resultados_experimentos")))
    assert usadas and usadas <= generadas, usadas - generadas


def test_seccion_variante2_solo_usa_macros_que_se_generan(raiz_ejemplos):
    """Lo que seccion_variante2.tex provee por defecto lo debe poder sobrescribir el generador."""
    provistas = _provistas("seccion_variante2.tex")
    caso_profe = raiz_ejemplos / "resultados"  # el caso del monitor hace de caso de la profesora
    shutil.copytree(raiz_ejemplos / "resultados_monitor", caso_profe)
    generadas = set(_definiciones(macros_ejemplos_a.macros_ejemplos_a(raiz_ejemplos)))
    shutil.rmtree(caso_profe)
    assert provistas <= generadas
