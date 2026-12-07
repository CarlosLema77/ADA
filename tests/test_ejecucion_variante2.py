"""Variante 2 dentro del programa principal y su verificador; la Parte 1 no cambia."""

import json

import pytest

import ejecutar_casos
from ada import conjunta, verificadores
from ada.entrada import leer_instancia
from ada.errores import ErrorDeEntrada
from helpers import CASO_PROFE, RAIZ, caso_dict

MONITOR_V2 = RAIZ / "casos_monitor" / "variante_2.json"


def _leer(carpeta, nombre):
    return json.loads((carpeta / nombre).read_text(encoding="utf-8"))


def _correr(ruta, tmp_path):
    assert ejecutar_casos.main([str(ruta), "--salida", str(tmp_path), "--repeticiones", "2"]) == 0
    return tmp_path / f"caso_01_{ruta.stem}"


# ------------------------------------------------------------------ lectura sin presupuesto de aceleración
def test_sin_B_pero_con_presupuesto_conjunto_se_lee():
    inst = leer_instancia(MONITOR_V2)
    assert inst.B is None and inst.B_conjunto == 30


def test_sin_ninguno_de_los_dos_presupuestos_sigue_siendo_error():
    caso = caso_dict([5], [1], [1], 1)
    del caso["parametros"]["presupuesto_aceleracion_B"]
    with pytest.raises(ErrorDeEntrada, match="presupuesto_aceleracion_B"):
        leer_instancia(caso)


# ------------------------------------------------------------------ corrida completa
def test_monitor_variante_2_en_el_programa(tmp_path):
    carpeta = _correr(MONITOR_V2, tmp_path)
    assert _leer(carpeta, "parte1_salida.json")["aplica"] is False
    assert _leer(carpeta, "variante3_salida.json")["aplica"] is False
    v2 = _leer(carpeta, "variante2_salida.json")
    assert (v2["exacto"]["duracion_final"], v2["voraz"]["duracion_final"]) == (89, 93)
    assert _leer(carpeta, "variante2_traza.json")["una_sola_tabla"]["dimension"] == {"filas": 11, "columnas": 24}
    ver = _leer(carpeta, "verificacion.json")["variante2"]
    assert ver["ok"] and ver["chequeos"]["a_estrella"] == 7 and ver["chequeos"]["duracion_optima"] == 89
    texto = (carpeta / "traza_legible.txt").read_text(encoding="utf-8")
    assert "VARIANTE 2" in texto and "NO APLICA" in texto
    resumen = (tmp_path / "resumen.md").read_text(encoding="utf-8")
    assert "93 → 89" in resumen and "| no aplica | — |" in resumen
    assert _leer(carpeta, "tiempos.json")["parte1"] is None


def test_la_parte_1_no_cambia_y_la_variante_2_corre_en_el_caso_de_la_profe(tmp_path):
    carpeta = _correr(CASO_PROFE, tmp_path)
    p1 = _leer(carpeta, "parte1_salida.json")
    assert p1["metodo"] == "programacion_dinamica_cadena" and "aplica" not in p1
    assert (p1["duracion_sin_acelerar"], p1["duracion_final"], p1["costo_usado"]) == (501, 446, 72)
    assert _leer(carpeta, "parte1_traza.json")["dimension_tabla"] == {"filas": 21, "columnas": 73}
    v2 = _leer(carpeta, "variante2_salida.json")
    assert (v2["exacto"]["duracion_final"], v2["voraz"]["duracion_final"]) == (445, 446)
    assert _leer(carpeta, "verificacion.json")["variante2"]["ok"] is True
    assert _leer(carpeta, "tiempos.json")["variante2"]["repeticiones"] == 2


def test_caso_propio_13_el_voraz_no_alcanza(tmp_path):
    _correr(RAIZ / "casos_propios" / "propio_13_auditoria_con_costos.json", tmp_path)
    assert "no alcanza → 45" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


def test_caso_propio_08_infactible(tmp_path):
    carpeta = _correr(RAIZ / "casos_propios" / "propio_08_infactible.json", tmp_path)
    assert _leer(carpeta, "variante2_salida.json")["factible"] is False
    assert "infactible" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ verificador
def test_el_verificador_de_la_variante_2_detecta_soluciones_malas():
    buena, _ = conjunta.resolver(leer_instancia(MONITOR_V2))
    assert verificadores.verificar_variante2(MONITOR_V2, buena)["ok"] is True

    def con(nombre, auditoria=None, **cambios):
        sol = dict(buena[nombre], **cambios)
        if auditoria:
            sol["auditoria"] = dict(sol["auditoria"], **auditoria)
        return dict(buena, **{nombre: sol})

    # no cubre todas las categorías
    assert verificadores.verificar_variante2(MONITOR_V2, con("exacto", auditoria={"interacciones": ["E01"]}))[
        "ok"] is False
    # miente en la duración
    assert verificadores.verificar_variante2(MONITOR_V2, con("voraz", duracion_final=80))["ok"] is False
    # se pasa del presupuesto conjunto
    acel = dict(buena["exacto"]["aceleracion"], etapas_aceleradas=["E01", "E02", "E03", "E04", "E05", "E06", "E07"])
    assert verificadores.verificar_variante2(MONITOR_V2, con("exacto", aceleracion=acel))["ok"] is False
    # el "exacto" usa la solución del voraz: no es óptimo
    ver = verificadores.verificar_variante2(MONITOR_V2, dict(buena, exacto=buena["voraz"]))
    assert ver["ok"] is False and ver["chequeos"]["exacto_es_optimo"] is False
    # dice que el voraz no alcanza cuando sí alcanza
    falso = dict(buena, voraz=dict(buena["voraz"], factible=False, mensaje="no"))
    assert verificadores.verificar_variante2(MONITOR_V2, falso)["ok"] is False


def test_si_falla_la_verificacion_de_v2_el_programa_lo_reporta(tmp_path, monkeypatch):
    monkeypatch.setattr(verificadores, "verificar_variante2", lambda ruta, salida: {"ok": False, "chequeos": {}})
    assert ejecutar_casos.main([str(CASO_PROFE), "--salida", str(tmp_path), "--repeticiones", "1"]) == 1
    assert "FALLA" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


def test_instancia_grande_el_programa_dice_que_la_comparacion_no_se_hizo(tmp_path):
    argumentos = [str(MONITOR_V2), "--salida", str(tmp_path), "--repeticiones", "1", "--limite-nodos-cobertura", "1"]
    assert ejecutar_casos.main(argumentos) == 0
    carpeta = tmp_path / "caso_01_variante_2"
    assert _leer(carpeta, "variante2_salida.json")["exacto"]["ejecutado"] is False
    assert _leer(carpeta, "verificacion.json")["variante2"]["ok"] is True
    assert "NO SE HIZO" in (carpeta / "traza_legible.txt").read_text(encoding="utf-8")
    assert "93 → no se hizo" in (tmp_path / "resumen.md").read_text(encoding="utf-8")
