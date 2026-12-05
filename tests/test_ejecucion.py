import json
import random

import ejecutar_casos
from ada import verificadores
from ada import aceleracion
from ada.entrada import leer_instancia
from helpers import CASO_PROFE, RAIZ, caso_dict, dag_aleatorio


def test_corrida_completa_sobre_el_caso_de_la_profesora(tmp_path):
    codigo = ejecutar_casos.main([str(CASO_PROFE), "--salida", str(tmp_path), "--repeticiones", "2"])
    assert codigo == 0
    carpeta = tmp_path / "caso_01_entrada_G3_mochila_20_nodos"
    for nombre in ["parte1_salida.json", "parte1_traza.json", "parte2_salida.json", "parte2_traza.json",
                   "tiempos.json", "verificacion.json", "traza_legible.txt"]:
        assert (carpeta / nombre).exists(), nombre
    p1 = json.loads((carpeta / "parte1_salida.json").read_text(encoding="utf-8"))
    p2 = json.loads((carpeta / "parte2_salida.json").read_text(encoding="utf-8"))
    assert (p1["ahorro"], p1["duracion_final"], p2["tamano"]) == (55, 446, 4)
    assert p1["version"] == "entrega1-1.1"
    tiempos = json.loads((carpeta / "tiempos.json").read_text(encoding="utf-8"))
    assert tiempos["parte1"]["repeticiones"] == 2 and tiempos["parte1"]["mediana_ms"] >= 0
    assert (tmp_path / "resumen.md").exists() and (tmp_path / "resumen.csv").exists()


def test_un_caso_malo_no_tumba_a_los_demas(tmp_path):
    malos = tmp_path / "in"
    malos.mkdir()
    ciclo = caso_dict([1, 1], [1, 1], [0, 0], 0, aristas=[("E01", "E02"), ("E02", "E01")])
    (malos / "a_ciclo.json").write_text(json.dumps(ciclo), encoding="utf-8")
    bueno = caso_dict([5, 6], [2, 3], [1, 2], 3, completas=[["R1"], ["R2"]])
    (malos / "b_bueno.json").write_text(json.dumps(bueno), encoding="utf-8")
    codigo = ejecutar_casos.main([str(malos), "--salida", str(tmp_path / "out"), "--repeticiones", "1"])
    assert codigo == 1  # hubo un caso con error
    assert "ciclo" in json.loads((tmp_path / "out" / "caso_01_a_ciclo" / "error.json").read_text(encoding="utf-8"))["error_de_entrada"]
    assert (tmp_path / "out" / "caso_02_b_bueno" / "parte1_salida.json").exists()


def test_caso_infactible_en_auditoria_se_reporta_sin_romper(tmp_path):
    d = caso_dict([5, 6], [2, 3], [1, 2], 3, completas=[["R1"], ["R1"]], categorias=["R1", "R2"])
    (tmp_path / "inf.json").write_text(json.dumps(d), encoding="utf-8")
    codigo = ejecutar_casos.main([str(tmp_path / "inf.json"), "--salida", str(tmp_path / "out"), "--repeticiones", "1"])
    assert codigo == 0
    p2 = json.loads((tmp_path / "out" / "caso_01_inf" / "parte2_salida.json").read_text(encoding="utf-8"))
    assert p2["factible"] is False and p2["categorias_sin_cubrir"] == ["R2"]


def test_el_verificador_detecta_una_solucion_mala(tmp_path):
    d = caso_dict([10, 8, 12, 6], [4, 3, 5, 2], [5, 4, 7, 3], 7)
    ruta = tmp_path / "c.json"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    salida, _ = aceleracion.resolver(leer_instancia(ruta))
    assert verificadores.verificar_parte1(ruta, salida)["ok"] is True
    # se pasa del presupuesto
    mala = dict(salida, etapas_aceleradas=["E01", "E02", "E03"], costo_usado=12)
    assert verificadores.verificar_parte1(ruta, mala)["ok"] is False
    # respeta el presupuesto pero no es óptima
    peor = dict(salida, etapas_aceleradas=["E04"], costo_usado=2, duracion_final=33, ahorro=3)
    assert verificadores.verificar_parte1(ruta, peor)["ok"] is False
    # mentira en la duración
    mentira = dict(salida, duracion_final=1)
    assert verificadores.verificar_parte1(ruta, mentira)["ok"] is False


def test_verificador_acepta_dag_aleatorios(tmp_path):
    rng = random.Random(99)
    for k in range(25):
        ids, t, c, d, B, aristas = dag_aleatorio(rng)
        ruta = tmp_path / f"d{k}.json"
        ruta.write_text(json.dumps(caso_dict(t, c, d, B, aristas=aristas, ids=ids)), encoding="utf-8")
        salida, _ = aceleracion.resolver(leer_instancia(ruta))
        assert verificadores.verificar_parte1(ruta, salida)["ok"] is True


# ---------------------------------------------------------------- variante 1 (E14, E47)


def _leer(carpeta, nombre):
    return json.loads((carpeta / nombre).read_text(encoding="utf-8"))


def test_la_corrida_escribe_y_verifica_la_variante_1(tmp_path):
    assert ejecutar_casos.main([str(CASO_PROFE), "--salida", str(tmp_path), "--repeticiones", "2"]) == 0
    carpeta = tmp_path / "caso_01_entrada_G3_mochila_20_nodos"
    v1 = _leer(carpeta, "variante1_salida.json")
    assert v1["aplica"] and v1["factible"]
    assert v1["voraz"]["interacciones_elegidas"] == ["E01", "E16", "E06", "E13"] and v1["voraz"]["costo_total"] == 27
    assert v1["exacto"]["costo_total"] == 26 and v1["exacto"]["optimo_probado"]
    assert v1["comparacion"]["diferencia"] == 1
    traza = _leer(carpeta, "variante1_traza.json")
    assert len(traza["voraz"]["vueltas"]) == 4 and traza["exacto"]["nodos_explorados"] > 0
    tiempos = _leer(carpeta, "tiempos.json")
    assert tiempos["variante1_voraz"]["repeticiones"] == 2 and tiempos["variante1_exacto"]["mediana_ms"] >= 0
    ver = _leer(carpeta, "verificacion.json")["variante1"]
    assert ver["ok"] is True and ver["chequeos"]["optimo"] == 26
    assert "VARIANTE 1" in (carpeta / "traza_legible.txt").read_text(encoding="utf-8")
    assert "27 → 26" in (tmp_path / "resumen.md").read_text(encoding="utf-8")


def test_caso_sin_costos_dice_que_la_variante_1_no_aplica(tmp_path):
    d = caso_dict([5, 6], [2, 3], [1, 2], 3, completas=[["R1"], ["R2"]])
    for e in d["etapas"]:
        e.pop("variaciones_auditoria")
    (tmp_path / "sin.json").write_text(json.dumps(d), encoding="utf-8")
    assert ejecutar_casos.main([str(tmp_path / "sin.json"), "--salida", str(tmp_path / "out"), "--repeticiones", "1"]) == 0
    carpeta = tmp_path / "out" / "caso_01_sin"
    assert _leer(carpeta, "variante1_salida.json")["aplica"] is False
    assert _leer(carpeta, "tiempos.json")["variante1_voraz"] is None
    assert "no aplica" in (tmp_path / "out" / "resumen.md").read_text(encoding="utf-8")


def test_caso_infactible_tambien_lo_es_en_la_variante_1(tmp_path):
    d = caso_dict([5, 6], [2, 3], [1, 2], 3, completas=[["R1"], ["R1"]], categorias=["R1", "R2"])
    (tmp_path / "inf.json").write_text(json.dumps(d), encoding="utf-8")
    assert ejecutar_casos.main([str(tmp_path / "inf.json"), "--salida", str(tmp_path / "out"), "--repeticiones", "1"]) == 0
    v1 = _leer(tmp_path / "out" / "caso_01_inf", "variante1_salida.json")
    assert v1["factible"] is False and v1["categorias_sin_cubrir"] == ["R2"]


def test_el_verificador_de_la_variante_1_detecta_soluciones_malas(tmp_path):
    inst = leer_instancia(CASO_PROFE)
    buena, _, _ = ejecutar_casos.resolver_variante1(inst, 1, 20_000)
    assert verificadores.verificar_variante1(CASO_PROFE, buena)["ok"] is True

    def con(nombre, **cambios):
        return dict(buena, **{nombre: dict(buena[nombre], **cambios)})

    # el exacto dice "óptimo probado" pero entrega la solución del voraz (27 > 26)
    falso_optimo = con("exacto", interacciones_elegidas=["E01", "E16", "E06", "E13"], costo_total=27)
    assert verificadores.verificar_variante1(CASO_PROFE, falso_optimo)["ok"] is False
    # miente en el costo
    assert verificadores.verificar_variante1(CASO_PROFE, con("voraz", costo_total=20))["ok"] is False
    # no cubre todo
    incompleta = con("voraz", interacciones_elegidas=["E01", "E16"], costo_total=13, tamano=2)
    assert verificadores.verificar_variante1(CASO_PROFE, incompleta)["ok"] is False
    # id que no existe
    assert verificadores.verificar_variante1(CASO_PROFE, con("exacto", interacciones_elegidas=["E99"]))["ok"] is False


def test_los_dos_metodos_del_verificador_dan_el_mismo_optimo():
    rng = random.Random(5)
    for _ in range(60):
        r, n = rng.randint(1, 7), rng.randint(1, 8)
        mascaras = [rng.randrange(1 << r) for _ in range(n)]
        costos = [rng.randint(0, 9) for _ in range(n)]
        assert verificadores._costo_minimo_por_mascaras(r, mascaras, costos) == \
            verificadores._costo_minimo_por_subconjuntos(r, mascaras, costos)


def test_caso_propio_13(tmp_path):
    ruta = RAIZ / "casos_propios" / "propio_13_auditoria_con_costos.json"
    assert ejecutar_casos.main([str(ruta), "--salida", str(tmp_path), "--repeticiones", "1"]) == 0
    v1 = _leer(tmp_path / "caso_01_propio_13_auditoria_con_costos", "variante1_salida.json")
    assert v1["voraz"]["interacciones_elegidas"] == ["E01", "E02", "E03", "E04"] and v1["voraz"]["costo_total"] == 50
    assert v1["exacto"]["interacciones_elegidas"] == ["E05"] and v1["exacto"]["costo_total"] == 25
    assert v1["comparacion"]["razon_voraz_sobre_exacto"] == 2.0 <= v1["comparacion"]["factor_H_d"]
    inst = leer_instancia(ruta)
    assert inst.B_conjunto == 45 and 25 <= inst.B_conjunto < 50  # alcanza para a* pero no para el voraz


def test_generar_casos_es_reproducible(tmp_path, monkeypatch):
    import generar_casos

    monkeypatch.setattr(generar_casos, "DESTINO", tmp_path)
    generar_casos.main()
    for archivo in sorted(tmp_path.glob("*.json")):
        guardado = RAIZ / "casos_propios" / archivo.name
        assert json.loads(archivo.read_text(encoding="utf-8")) == json.loads(guardado.read_text(encoding="utf-8")), archivo.name


def test_verificador_v1_con_exacto_cortado_por_el_tope():
    salida, _, _ = ejecutar_casos.resolver_variante1(leer_instancia(CASO_PROFE), 1, 1)
    assert salida["exacto"]["optimo_probado"] is False
    ver = verificadores.verificar_variante1(CASO_PROFE, salida)
    assert ver["ok"] is True and isinstance(ver["chequeos"]["exacto"]["es_optimo"], str)


def test_verificador_v1_por_enumeracion_y_cuando_no_alcanza(tmp_path):
    ruta = RAIZ / "casos_propios" / "propio_13_auditoria_con_costos.json"
    salida, _, _ = ejecutar_casos.resolver_variante1(leer_instancia(ruta), 1, 20_000)
    ver = verificadores.verificar_variante1(ruta, salida, limite_operaciones=0)  # obliga al segundo método
    assert ver["ok"] and ver["chequeos"]["metodo_del_optimo"] == "enumeracion_de_subconjuntos"
    assert ver["chequeos"]["optimo"] == 25
    n = 22  # más de 20 candidatos y límite 0: no hay método exhaustivo
    d = caso_dict([1] * n, [1] * n, [0] * n, 0, completas=[["R1"]] * n)
    grande = tmp_path / "grande.json"
    grande.write_text(json.dumps(d), encoding="utf-8")
    salida, _, _ = ejecutar_casos.resolver_variante1(leer_instancia(grande), 1, 20_000)
    ver = verificadores.verificar_variante1(grande, salida, limite_operaciones=0)
    assert ver["ok"] and "no calculado" in ver["chequeos"]["optimo"]


def test_verificador_v1_lee_costo_auditoria_directo_y_sin_categorias(tmp_path):
    d = caso_dict([1, 1, 1], [1, 1, 1], [0, 0, 0], 0, completas=[["R1"], ["R2"], ["R1", "R2"]])
    d.pop("categorias_riesgo")
    for e, a in zip(d["etapas"], [1, 1, 5]):
        e.pop("variaciones_auditoria")
        e["costo_auditoria"] = a
    ruta = tmp_path / "directo.json"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    salida, _, _ = ejecutar_casos.resolver_variante1(leer_instancia(ruta), 1, 20_000)
    assert salida["exacto"]["costo_total"] == 2
    ver = verificadores.verificar_variante1(ruta, salida)
    assert ver["ok"] and ver["chequeos"]["optimo"] == 2


def test_verificador_v1_rechaza_un_voraz_fuera_de_la_cota_y_un_exacto_incompleto():
    buena, _, _ = ejecutar_casos.resolver_variante1(leer_instancia(CASO_PROFE), 1, 1)  # exacto sin probar
    todas = [f"E{k:02d}" for k in range(1, 21)]
    # cubre todo y el costo es coherente (141), pero 141 > H(4) · 26 ≈ 54,17
    caro = dict(buena, voraz=dict(buena["voraz"], interacciones_elegidas=todas, costo_total=141, tamano=20))
    ver = verificadores.verificar_variante1(CASO_PROFE, caro)
    assert ver["ok"] is False and ver["chequeos"]["voraz"]["cumple_la_cota_de_aproximacion"] is False
    # costo 30 >= 26 y coherente, sin "óptimo probado", pero solo cubre 9 de 12 categorías
    incompleto = dict(buena, exacto=dict(buena["exacto"], interacciones_elegidas=["E01", "E03", "E06", "E08"],
                                          costo_total=30, tamano=4))
    ver = verificadores.verificar_variante1(CASO_PROFE, incompleto)
    assert ver["ok"] is False and ver["chequeos"]["exacto"]["cubre_todas"] is False


def test_si_falla_la_verificacion_de_v1_el_programa_lo_reporta(tmp_path, monkeypatch):
    monkeypatch.setattr(verificadores, "verificar_variante1", lambda ruta, salida: {"ok": False, "chequeos": {}})
    assert ejecutar_casos.main([str(CASO_PROFE), "--salida", str(tmp_path), "--repeticiones", "1"]) == 1
    assert "FALLA" in (tmp_path / "resumen.md").read_text(encoding="utf-8")
