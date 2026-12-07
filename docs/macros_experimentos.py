"""Macros del informe que salen de resultados_experimentos/: pendientes, porcentajes, máquina y tablas.

Cada macro se declara una vez en ESPEC (nombre, de dónde sale, decimales). Si falta el experimento
o la clave (resultados viejos), esa macro no se escribe y el informe usa su \\providecommand.
"""

import re

from formato_tex import cargar, macro, num, tabla, tex

PREFIJO = {"e0": "Ecero", "e1": "Euno", "e2": "Edos", "e3": "Etres", "e4": "Ecuatro",
           "e5": "Ecinco", "e6": "Eseis", "e7": "Esiete", "e8": "Eocho", "e9": "Enueve"}


def _p(clave, ultimos=False):
    """Pendiente global o de los últimos 3 puntos de un ajuste."""
    return f"{clave}.pendiente_ultimos_3" if ultimos else f"{clave}.pendiente"


def _pend(nombre, clave):
    """Las dos pendientes de un ajuste: \\<nombre> y \\<nombre>Ult."""
    return [(nombre, _p(clave), 2), (nombre + "Ult", _p(clave, True), 2)]


def _min_r2(*claves):
    return lambda a: min(a[c]["r2"] for c in claves)


def _si_no(clave):
    return lambda a: "sí" if a[clave] else "no"


ESPEC = {
    # ---- responsable B (los nombres los usa seccion_experimentos.tex)
    "e0": [("EceroLineal", _p("lineal"), 2), ("EceroCuadratica", _p("cuadratica"), 2),
           ("EceroOrdenar", _p("ordenar"), 2), ("EceroRdosMin", _min_r2("lineal", "cuadratica", "ordenar"), 3)],
    "e3": [*_pend("EtresCardN", "cardinal_n_con_r_fijo"), *_pend("EtresCardR", "cardinal_r_con_n_fijo"),
           *_pend("EtresCardNR", "cardinal_n_igual_r"), *_pend("EtresPondN", "ponderado_n_con_r_fijo"),
           *_pend("EtresPondR", "ponderado_r_con_n_fijo"), *_pend("EtresPondNR", "ponderado_n_igual_r"),
           ("EtresCardModelo", _p("cardinal_tiempo_vs_modelo"), 2),
           ("EtresPondModelo", _p("ponderado_tiempo_vs_modelo"), 2),
           ("EtresModeloRdos", _min_r2("cardinal_tiempo_vs_modelo", "ponderado_tiempo_vs_modelo"), 2),
           ("EtresCardLineas", _p("cardinal_lineas_vs_modelo"), 2),
           ("EtresPondLineas", _p("ponderado_lineas_vs_modelo"), 2),
           ("EtresPuntosConteo", "ciclo_interno_igual_a_la_formula.puntos_revisados", 0),
           ("EtresCardAzar", _p("cardinal_azar_vs_n"), 2), ("EtresPondAzar", _p("ponderado_azar_vs_n"), 2)],
    "e4": [("EcuatroInstancias", "sin_costos.instancias", 0), ("EcuatroViolaciones", "violaciones_totales", 0),
           ("EcuatroSinOptimo", "sin_costos.voraz_optimo_porcentaje", 1),
           ("EcuatroSinMax", "sin_costos.razon_maxima", 2), ("EcuatroSinMedia", "sin_costos.razon_media", 2),
           ("EcuatroConOptimo", "con_costos.voraz_optimo_porcentaje", 1),
           ("EcuatroConMax", "con_costos.razon_maxima", 2), ("EcuatroConMedia", "con_costos.razon_media", 2)],
    # ---- responsable A
    "e1": [*_pend("EunoN", "n_con_B_fijo"), *_pend("EunoB", "B_con_n_fijo"),
           ("EunoCeldas", _p("contra_celdas"), 2), ("EunoCeldasRdos", "contra_celdas.r2", 3)],
    "e2": [*_pend("EdosB", "contra_B"), ("EdosFactorBit", "contra_B.factor_por_bit", 2),
           ("EdosFactorBitUlt", "contra_B.factor_por_bit_ultimos_3", 2)],
    "e5": [("EcincoInstancias", lambda a: sum(v["instancias"] for k, v in a.items() if k.startswith("holgura_")), 0),
           ("EcincoViolaciones", "violaciones_totales", 0),
           ("EcincoNoAlcanzaCero", "holgura_0.voraz_no_alcanza_porcentaje", 1),
           ("EcincoPerdidaSobreCota", lambda a: max(v["perdida_sobre_cota_maxima"]
                                                    for k, v in a.items() if k.startswith("holgura_")), 2)],
    "e6": [*_pend("EseisFifo", "cola_fifo"), *_pend("EseisHeap", "monticulo_entrega1"),
           ("EseisOperaciones", _si_no("operaciones_igual_a_n_mas_m"), 0)],
    "e7": [*_pend("EsieteGray", "gray_contra_modelo"), ("EsieteGrayRdos", "gray_contra_modelo.r2", 3),
           ("EsieteFactor", "gray_factor_por_candidata", 2),
           *_pend("EsieteRamasB", "ramas_contra_B"), *_pend("EsieteRamasN", "ramas_contra_n")],
    "e8": [*_pend("EochoN", "tiempo_contra_n"), ("EochoOps", _p("tiempo_contra_operaciones"), 2),
           ("EochoOpsRdos", "tiempo_contra_operaciones.r2", 3),
           ("EochoCapasOptimo", "calidad_capas_con_cruces.optima_porcentaje", 1),
           ("EochoCapasMax", "calidad_capas_con_cruces.razon_maxima", 2),
           ("EochoRamasOptimo", "calidad_ramas_sin_cruce.optima_porcentaje", 1),
           ("EochoRamasMax", "calidad_ramas_sin_cruce.razon_maxima", 2),
           ("EochoCadenaOptimo", "calidad_cadena.optima_porcentaje", 1),
           ("EochoCadenaMax", "calidad_cadena.razon_maxima", 2),
           ("EochoNuncaMejor", lambda a: "sí" if all(v["nunca_mejor_que_el_exacto"]
                                                    for k, v in a.items() if k.startswith("calidad_")) else "no", 0)],
    "e9": [*_pend("EnueveNTotal", "contra_n_total"), *_pend("EnueveNDp", "contra_n_dp"),
           *_pend("EnueveNVoraz", "contra_n_voraz"), *_pend("EnueveNCob", "contra_n_cobertura"),
           *_pend("EnueveHTotal", "contra_holgura_total"), *_pend("EnueveHDp", "contra_holgura_dp"),
           *_pend("EnueveHVoraz", "contra_holgura_voraz"), *_pend("EnueveHCob", "contra_holgura_cobertura"),
           ("EnueveCeldas", _p("dp_contra_celdas"), 2), ("EnueveCeldasRdos", "dp_contra_celdas.r2", 3),
           ("EnueveProbadas", _si_no("todas_probadas"), 0)],
}

# Nombre legible de los procesadores de las máquinas del grupo (lo demás sale tal cual).
PROCESADORES = {("Intel", "6", "154"): "Intel de 12.ª generación", ("AMD", "25", "68"): "AMD Ryzen serie 6000"}


def _leer(ajustes, ruta):
    if callable(ruta):
        return ruta(ajustes)
    valor = ajustes
    for clave in ruta.split("."):
        valor = valor[clave]
    return valor


def _formato(valor, decimales):
    if isinstance(valor, str):
        return tex(valor)
    if decimales == 0:
        return str(round(valor))
    return num(round(float(valor), decimales) + 0.0, decimales)  # + 0.0 quita el -0


def maquina(meta):
    """'Windows~11, Python~3.12.9 (CPython), procesador AMD Ryzen serie 6000 (familia~25, modelo~68)'."""
    proc = meta.get("procesador", "")
    m = re.search(r"Family (\d+) Model (\d+)", proc)
    marca = "Intel" if "Intel" in proc else "AMD" if "AMD" in proc else None
    if m and marca:
        familia, modelo = m.groups()
        nombre = PROCESADORES.get((marca, familia, modelo), marca)
        proc = f"{nombre} (familia~{familia}, modelo~{modelo})"
    else:
        proc = tex(proc)
    return (f"{tex(meta.get('sistema', '')).replace(' ', '~')}, Python~{tex(meta.get('python', ''))} "
            f"({tex(meta.get('implementacion', ''))}), procesador {proc}")


def _macros_de(exp, datos, segundos):
    out = []
    for nombre, ruta, decimales in ESPEC.get(exp, []):
        try:
            out.append(macro(nombre, _formato(_leer(datos["ajustes"], ruta), decimales)))
        except (KeyError, TypeError, ValueError):
            continue
    prefijo = PREFIJO[exp]
    conf = datos.get("metadatos", {}).get("configuracion", {})
    if "repeticiones" in conf:
        out.append(macro(f"{prefijo}Repeticiones", conf["repeticiones"]))
    if segundos is not None:
        out.append(macro(f"{prefijo}Segundos", round(segundos)))
    return out


def _macros_maquina(datos):
    """\\ExpMaquina sale de e0 (sección de B); \\ExpMaquinaA de e1 (experimentos de A)."""
    out = []
    for exp, sufijo in (("e0", ""), ("e1", "A")):
        meta = datos.get(exp, {}).get("metadatos")
        if not meta:
            continue
        out.append(macro(f"ExpMaquina{sufijo}", maquina(meta)))
        conf = meta.get("configuracion", {})
        if "repeticiones" in conf:
            out.append(macro(f"ExpRepeticiones{sufijo}", conf["repeticiones"]))
        if "semilla" in conf:
            out.append(macro(f"ExpSemilla{sufijo}", conf["semilla"]))
    return out


def tabla_e5(ajustes):
    filas = []
    for clave in sorted((k for k in ajustes if k.startswith("holgura_")), key=lambda k: int(k.split("_")[1])):
        h = ajustes[clave]
        filas.append(f"{clave.split('_')[1]} & {num(float(h['voraz_no_alcanza_porcentaje']), 1)} & "
                     f"{num(float(h['voraz_optimo_porcentaje']), 1)} & {num(float(h['perdida_media']), 2)} & "
                     f"{h['perdida_maxima']} & {num(float(h['cota_media']), 1)} & "
                     f"{num(float(h['perdida_sobre_cota_maxima']), 2)} & {h['violaciones_de_la_cota']} \\\\")
    encabezado = ("$B-a^*$ & No alcanza (\\%) & Voraz $=$ óptimo (\\%) & Pérdida media & Pérdida máx. & "
                  "Cota media & Máx. pérdida/cota & Violaciones")
    return tabla("TablaEcinco", "@{}rrrrrrrr@{}", encabezado, filas)


FAMILIAS_E8 = [("calidad_capas_con_cruces", "Capas con cruces (12 etapas)", "código Gray"),
               ("calidad_ramas_sin_cruce", "Ramas sin cruce (3 ramas, 30 etapas)", "DP por ramas"),
               ("calidad_cadena", "Cadena (30 etapas)", "DP por ramas")]


def tabla_e8(ajustes):
    filas = []
    for clave, familia, exacto in FAMILIAS_E8:
        if clave not in ajustes:
            continue
        c = ajustes[clave]
        filas.append(f"{familia} & {exacto} & {c['instancias']} & {num(float(c['optima_porcentaje']), 1)} & "
                     f"{num(float(c['razon_media']), 3)} & {num(float(c['razon_maxima']), 3)} \\\\")
    encabezado = "Familia & Exacto & Instancias & Heurística $=$ óptimo (\\%) & Razón media & Razón máx."
    return tabla("TablaEochoCalidad", "@{}llrrrr@{}", encabezado, filas)


def macros_experimentos(carpeta):
    """Todas las macros de los experimentos que existan en la carpeta."""
    datos = {exp: cargar(carpeta / f"{exp}.json") for exp in PREFIJO if (carpeta / f"{exp}.json").exists()}
    resumen = cargar(carpeta / "resumen.json").get("experimentos", {}) if (carpeta / "resumen.json").exists() else {}
    out = _macros_maquina(datos)
    for exp, d in datos.items():
        out += _macros_de(exp, d, resumen.get(exp, {}).get("segundos"))
    if "e5" in datos:
        out.append(tabla_e5(datos["e5"]["ajustes"]))
    if "e8" in datos:
        out.append(tabla_e8(datos["e8"]["ajustes"]))
    return out
