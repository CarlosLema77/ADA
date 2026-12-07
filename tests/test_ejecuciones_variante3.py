"""Variante 3 dentro del programa principal y su verificador, con los casos del monitor."""

import json

import ejecutar_casos
from ada import variante3, verificadores
from ada.entrada import leer_instancia
from helpers import CASO_PROFE, RAIZ

MONITOR = RAIZ / "casos_monitor"


def _leer(carpeta, nombre):
    return json.loads((carpeta / nombre).read_text(encoding="utf-8"))


def _correr(ruta, tmp_path):
    assert ejecutar_casos.main([str(ruta), "--salida", str(tmp_path), "--repeticiones", "2"]) == 0
    return tmp_path / f"caso_01_{ruta.stem}"


def test_la_corrida_escribe_y_verifica_la_variante_3(tmp_path):
    carpeta = _correr(CASO_PROFE, tmp_path)
    v3 = _leer(carpeta, "variante3_salida.json")
    assert v3["exacto"]["metodo"] == variante3.METODO_RAMAS
    assert (v3["duracion_sin_acelerar"], v3["exacto"]["duracion_final"], v3["exacto"]["costo_usado"]) == (501, 446, 72)
    assert v3["heuristica"]["duracion_final"] == 446
    assert "pasos" in _leer(carpeta, "variante3_traza.json")["heuristica"]
    tiempos = _leer(carpeta, "tiempos.json")
    assert tiempos["variante3_exacto"]["repeticiones"] == 2 and tiempos["variante3_heuristica"]["mediana_ms"] >= 0
    assert _leer(carpeta, "verificacion.json")["variante3"]["ok"] is True
    assert "VARIANTE 3" in (carpeta / "traza_legible.txt").read_text(encoding="utf-8")
    assert "446 → 446" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ casos del monitor (G3)
def test_monitor_variante_3_ramas_sin_cruce(tmp_path):
    carpeta = _correr(MONITOR / "variante_3.json", tmp_path)
    v3 = _leer(carpeta, "variante3_salida.json")
    assert v3["exacto"]["metodo"] == variante3.METODO_RAMAS
    assert (v3["duracion_sin_acelerar"], v3["exacto"]["duracion_final"], v3["exacto"]["costo_usado"]) == (69, 48, 19)
    assert v3["exacto"]["etapas_aceleradas"] == ["E01", "E02", "E07", "E10"]
    assert (v3["heuristica"]["duracion_final"], v3["heuristica"]["costo_usado"]) == (57, 17)
    forma = _leer(carpeta, "variante3_traza.json")["exacto"]["forma"]
    assert forma == {"inicio": ["E01"], "ramas": [["E02", "E03", "E04"], ["E05", "E06", "E07"], ["E08", "E09"]],
                     "fin": ["E10"]}
    ver = _leer(carpeta, "verificacion.json")["variante3"]
    assert ver["ok"] and ver["chequeos"]["duracion_optima_por_enumeracion"] == 48


def test_monitor_variante_4_con_cruces_usa_el_gray(tmp_path):
    # no le toca a G3 (es para equipos de tres), pero prueba el exacto general
    v3 = _leer(_correr(MONITOR / "variante_4.json", tmp_path), "variante3_salida.json")
    assert v3["exacto"]["metodo"] == variante3.METODO_GRAY
    assert (v3["duracion_sin_acelerar"], v3["exacto"]["duracion_final"], v3["exacto"]["costo_usado"]) == (75, 49, 23)
    assert v3["heuristica"]["duracion_final"] == 52


def test_monitor_variante_1_auditoria_ponderada(tmp_path):
    v1 = _leer(_correr(MONITOR / "variante_1.json", tmp_path), "variante1_salida.json")
    assert v1["exacto"]["costo_total"] == 13 and sorted(v1["exacto"]["interacciones_elegidas"]) == ["E01", "E05", "E06"]
    assert v1["voraz"]["costo_total"] == 14


# ------------------------------------------------------------------ verificador
def test_el_verificador_de_la_variante_3_detecta_soluciones_malas():
    ruta = MONITOR / "variante_3.json"
    buena, _ = variante3.resolver(leer_instancia(ruta))
    assert verificadores.verificar_variante3(ruta, buena)["ok"] is True

    def con(nombre, **cambios):
        return dict(buena, **{nombre: dict(buena[nombre], **cambios)})

    # se pasa del presupuesto (20)
    caro = con("exacto", etapas_aceleradas=["E01", "E02", "E06", "E10"], costo_usado=24)
    assert verificadores.verificar_variante3(ruta, caro)["ok"] is False
    # miente en la duración
    assert verificadores.verificar_variante3(ruta, con("heuristica", duracion_final=40))["ok"] is False
    # el "exacto" entrega la solución de la heurística: no es óptimo
    flojo = con("exacto", etapas_aceleradas=["E02", "E03", "E06", "E07"], costo_usado=17, duracion_final=57)
    ver = verificadores.verificar_variante3(ruta, flojo)
    assert ver["ok"] is False and ver["chequeos"]["exacto_es_optimo"] is False
    # la heurística "le gana" al exacto
    trampa = con("heuristica", etapas_aceleradas=["E01", "E02", "E07", "E10"], costo_usado=19, duracion_final=48)
    trampa = dict(trampa, exacto=dict(buena["exacto"], etapas_aceleradas=[], costo_usado=0, duracion_final=69))
    assert verificadores.verificar_variante3(ruta, trampa)["chequeos"]["heuristica_no_mejora_al_exacto"] is False
    # id que no existe
    assert verificadores.verificar_variante3(ruta, con("exacto", etapas_aceleradas=["E99"]))["ok"] is False


def test_verificador_v3_cuando_el_gray_no_se_ejecuta():
    ruta = RAIZ / "casos_propios" / "propio_10_paralelo_40_ancho8.json"
    salida, _ = variante3.resolver(leer_instancia(ruta))
    ver = verificadores.verificar_variante3(ruta, salida)
    assert ver["ok"] is True and "no se ejecutó" in ver["chequeos"]["exacto"]["nota"]


def test_si_falla_la_verificacion_de_v3_el_programa_lo_reporta(tmp_path, monkeypatch):
    monkeypatch.setattr(verificadores, "verificar_variante3", lambda ruta, salida: {"ok": False, "chequeos": {}})
    assert ejecutar_casos.main([str(CASO_PROFE), "--salida", str(tmp_path), "--repeticiones", "1"]) == 1
    assert "FALLA" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


def test_traza_de_la_heuristica_recorta_rutas_largas():
    corta = {"paso": 1, "duracion": 9, "ruta_critica": ["A", "B"], "opciones": [], "elegida": None,
             "costo_acumulado": 0}
    assert variante3._paso_compacto(corta) is corta
    ruta = [f"E{i:03d}" for i in range(100)]
    larga = {**corta, "ruta_critica": ruta, "opciones": [{"etapa": e, "d": 1, "c": 1} for e in ruta]}
    p = variante3._paso_compacto(larga)
    assert p["ruta_critica"][:2] == ["E000", "E001"] and p["ruta_critica"][20] == "..."
    assert p["etapas_en_la_ruta"] == 100 and len(p["opciones"]) == 20 and p["opciones_omitidas"] == 80
