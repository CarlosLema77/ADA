"""e3 y e4 · Experimentos del voraz de cobertura (Parte 2 y variante 1).

e3 — Tiempo y conteo de líneas contra T(n, r) = O(n · r · min(n, r)).
    En el peor caso (sinteticas.peor_caso_voraz) se hacen tres barridos, cada uno con su pendiente
    esperada en log-log: n con r fijo (n >= r: T ∝ n, pendiente 1), r con n fijo (siempre r <= n/2,
    para no salir del régimen: T ∝ r², pendiente 2) y n = r (T ∝ n³, pendiente 3). Además: el tiempo contra el modelo n·r·min(n,r)
    (pendiente 1), el ciclo interno contado de verdad igual a la fórmula, las líneas de Python
    ejecutadas (sys.settrace) contra el modelo, y casos al azar (cobertura_al_azar), que quedan
    muy por debajo del peor caso.
    Se miden los dos voraces: el de cardinalidad (Parte 2) y el ponderado (variante 1).

e4 — La cota H(d) nunca se viola.
    Miles de instancias chicas al azar, sin costos (Parte 2: tamaño del voraz / óptimo) y con
    costos (variante 1: costo del voraz / costo óptimo); el óptimo se calcula con la programación
    dinámica sobre categorías del verificador (código aparte de los algoritmos). Se cuentan las
    violaciones (deben ser 0) y se muestra la razón máxima por d. Las familias adversas muestran
    que la cota es ajustada: la ponderada llega a H(k)·L/(L+1) y la de cardinalidad crece como log r.
"""

import random
import sys
from fractions import Fraction
from pathlib import Path

from . import auditoria, ponderada, sinteticas, verificadores
from .entrada import leer_instancia
from .experimentacion import (Grafica, Resultado, ajuste_potencia, cronometrar, experimento, serie_del_ajuste,
                              tamanos)

ALGORITMOS = {
    "cardinal": lambda r, conjuntos, costos: auditoria.voraz(r, conjuntos, con_traza=False),
    "ponderado": lambda r, conjuntos, costos: ponderada.voraz_ponderado(r, conjuntos, costos, con_traza=False),
}
ETIQUETA = {"cardinal": "voraz de cardinalidad (Parte 2)", "ponderado": "voraz ponderado (variante 1)"}


def _candidatos(caso):
    inst = leer_instancia(caso)
    _, conjuntos = auditoria.construir_candidatos(inst)
    return inst.r, conjuntos, inst.costos_auditoria


def modelo(n, r):
    return n * r * min(n, r)


def _pendientes_locales(xs, ys):
    """Pendiente entre cada par de puntos vecinos: muestra cómo se acerca a la asintótica."""
    import math

    return [round(math.log(y2 / y1) / math.log(x2 / x1), 3) for x1, x2, y1, y2 in zip(xs, xs[1:], ys, ys[1:])]


# ---------------------------------------------------------------- conteos


class _ListaQueCuenta(list):
    """Lista que cuenta cada elemento recorrido: así se cuenta el ciclo interno sin tocar el algoritmo."""

    contador = 0

    def __iter__(self):
        for x in list.__iter__(self):
            _ListaQueCuenta.contador += 1
            yield x


def ciclo_interno_contado(r, conjuntos):
    """Veces que el voraz de cardinalidad recorre una categoría (factibilidad + revisión + marcado)."""
    _ListaQueCuenta.contador = 0
    auditoria.voraz(r, [_ListaQueCuenta(S) for S in conjuntos], con_traza=False)
    return _ListaQueCuenta.contador


_ARCHIVOS = {str(Path(auditoria.__file__).resolve()), str(Path(ponderada.__file__).resolve())}


def lineas_ejecutadas(funcion):
    """Líneas de Python ejecutadas dentro de auditoria.py y ponderada.py mientras corre funcion()."""
    cuenta = 0
    anterior = sys.gettrace()
    nuestros = {}  # nombre de archivo -> ¿es auditoria.py o ponderada.py? (se resuelve una sola vez)

    def contar(_frame, evento, _arg):  # rastreo local: solo cuenta líneas
        nonlocal cuenta
        if evento == "line":
            cuenta += 1
        return contar

    def al_entrar(frame, _evento, _arg):  # rastreo global: decide si esta función se cuenta
        archivo = frame.f_code.co_filename
        if archivo not in nuestros:
            nuestros[archivo] = str(Path(archivo).resolve()) in _ARCHIVOS
        return contar if nuestros[archivo] else None

    sys.settrace(al_entrar)
    try:
        funcion()
    finally:
        sys.settrace(anterior)
    return cuenta


# ---------------------------------------------------------------- e3


@experimento("e3", "Voraz de cobertura: tiempo y conteo de líneas contra T(n,r) = O(n·r·min(n,r))")
def e3(cfg):
    barridos = {
        # nombre: (lista de (n, r), variable del eje x, pendiente esperada)
        "n_con_r_fijo": (
            [(n, 64) for n in tamanos(cfg.rapido, [64 * 2**k for k in range(7)], [64, 128, 256])], "n", 1),
        "r_con_n_fijo": (
            [(1024, r) for r in tamanos(cfg.rapido, [16 * 2**k for k in range(6)], [8, 16, 32])], "r", 2),
        "n_igual_r": (
            [(n, n) for n in tamanos(cfg.rapido, [16 * 2**k for k in range(7)], [8, 16, 32])], "n", 3),
    }
    filas, ajustes, graficas = [], {}, []
    todos = {a: ([], []) for a in ALGORITMOS}  # tiempo contra el modelo, para el ajuste global
    for algoritmo, correr in ALGORITMOS.items():
        series = []
        for barrido, (puntos, eje, esperada) in barridos.items():
            xs, ys = [], []
            for n, r in puntos:
                R, conjuntos, costos = _candidatos(sinteticas.peor_caso_voraz(n, r))
                repeticiones = cfg.repeticiones if modelo(n, r) <= 5 * 10**7 else min(3, cfg.repeticiones)
                t = cronometrar(lambda: correr(R, conjuntos, costos), repeticiones)
                formula = sinteticas.trabajo_voraz_peor_caso(n, r)
                fila = {
                    "parte": "peor_caso", "algoritmo": algoritmo, "barrido": barrido, "n": n, "r": r,
                    "modelo_n_r_min": modelo(n, r), "vueltas_del_voraz": formula["vueltas"],
                    "ciclo_interno_formula": formula["total"], "ciclo_interno_contado": "",
                    "lineas_ejecutadas": "", "tiempo_min_s": t["minimo_s"], "tiempo_mediana_s": t["mediana_s"],
                    "repeticiones": t["repeticiones"],
                }
                if algoritmo == "cardinal" and formula["total"] <= 3_000_000:
                    fila["ciclo_interno_contado"] = ciclo_interno_contado(R, conjuntos)
                if modelo(n, r) <= 4_000_000:
                    fila["lineas_ejecutadas"] = lineas_ejecutadas(lambda: correr(R, conjuntos, costos))
                filas.append(fila)
                xs.append(n if eje == "n" else r)
                ys.append(t["minimo_s"])
                todos[algoritmo][0].append(modelo(n, r))
                todos[algoritmo][1].append(t["minimo_s"])
            aj = ajuste_potencia(xs, ys)
            aj["pendiente_esperada"] = esperada
            aj["pendientes_locales"] = _pendientes_locales(xs, ys)
            if len(xs) >= 4:
                aj["pendiente_ultimos_3"] = ajuste_potencia(xs[-3:], ys[-3:])["pendiente"]
            ajustes[f"{algoritmo}_{barrido}"] = aj
            series.append({"nombre": f"{barrido.replace('_', ' ')} (esperada {esperada})", "x": xs, "y": ys})
            series.append(serie_del_ajuste(aj, xs, f"ajuste: pendiente {aj['pendiente']:.2f}"))
        graficas.append(Grafica(f"e3_barridos_{algoritmo}", f"Peor caso del {ETIQUETA[algoritmo]}",
                                "tamaño que varía (n o r)", "tiempo mínimo (s)", series))

    # tiempo contra el modelo (los tres barridos juntos)
    series = []
    for algoritmo, (xs, ys) in todos.items():
        aj = ajuste_potencia(xs, ys)
        aj["pendiente_esperada"] = 1
        ajustes[f"{algoritmo}_tiempo_vs_modelo"] = aj
        series.append({"nombre": ETIQUETA[algoritmo], "x": xs, "y": ys})
        series.append(serie_del_ajuste(aj, xs, f"ajuste: pendiente {aj['pendiente']:.2f}"))
    graficas.append(Grafica("e3_modelo", "Peor caso: tiempo contra n·r·min(n,r)", "n·r·min(n,r)",
                            "tiempo mínimo (s)", series))

    # conteos: ciclo interno igual a la fórmula y líneas contra el modelo
    contados = [f for f in filas if f["ciclo_interno_contado"] != ""]
    ajustes["ciclo_interno_igual_a_la_formula"] = {
        "puntos_revisados": len(contados),
        "todos_iguales": all(f["ciclo_interno_contado"] == f["ciclo_interno_formula"] for f in contados),
    }
    series = []
    for algoritmo in ALGORITMOS:
        con_lineas = [f for f in filas if f["algoritmo"] == algoritmo and f["lineas_ejecutadas"] != ""]
        if len({f["modelo_n_r_min"] for f in con_lineas}) >= 2:
            xs = [f["modelo_n_r_min"] for f in con_lineas]
            ys = [f["lineas_ejecutadas"] for f in con_lineas]
            aj = ajuste_potencia(xs, ys)
            aj["pendiente_esperada"] = 1
            ajustes[f"{algoritmo}_lineas_vs_modelo"] = aj
            series.append({"nombre": f"líneas: {ETIQUETA[algoritmo]}", "x": xs, "y": ys})
            series.append(serie_del_ajuste(aj, xs, f"ajuste: pendiente {aj['pendiente']:.2f}"))
    if series:
        graficas.append(Grafica("e3_lineas", "Líneas de Python ejecutadas contra n·r·min(n,r)", "n·r·min(n,r)",
                                "líneas ejecutadas", series))

    # casos al azar: r = n/10, d = r/4
    series = []
    for algoritmo, correr in ALGORITMOS.items():
        xs, ys = [], []
        for k, n in enumerate(tamanos(cfg.rapido, [100 * 2**k for k in range(7)], [100, 200, 400])):
            r = max(2, n // 10)
            R, conjuntos, costos = _candidatos(sinteticas.cobertura_al_azar(n, r, cfg.semilla + k))
            elegidos = correr(R, conjuntos, costos)[0]
            t = cronometrar(lambda: correr(R, conjuntos, costos), cfg.repeticiones)
            filas.append({
                "parte": "azar", "algoritmo": algoritmo, "barrido": "r=n/10", "n": n, "r": r,
                "modelo_n_r_min": modelo(n, r), "vueltas_del_voraz": len(elegidos), "ciclo_interno_formula": "",
                "ciclo_interno_contado": "", "lineas_ejecutadas": "", "tiempo_min_s": t["minimo_s"],
                "tiempo_mediana_s": t["mediana_s"], "repeticiones": t["repeticiones"],
            })
            xs.append(n)
            ys.append(t["minimo_s"])
        aj = ajuste_potencia(xs, ys)
        aj["pendiente_peor_caso_con_r_proporcional_a_n"] = 3
        ajustes[f"{algoritmo}_azar_vs_n"] = aj
        series.append({"nombre": ETIQUETA[algoritmo], "x": xs, "y": ys})
        series.append(serie_del_ajuste(aj, xs, f"ajuste: pendiente {aj['pendiente']:.2f}"))
    graficas.append(Grafica("e3_azar", "Casos al azar (r = n/10): muy por debajo del peor caso", "n",
                            "tiempo mínimo (s)", series))

    notas = [
        "Peor caso: el voraz hace min(n, r - r//2) vueltas y revisa listas de tamaño >= r/2 (sinteticas.peor_caso_voraz).",
        "Las pendientes de los barridos se comparan con 1 (n), 2 (r) y 3 (n = r); el tiempo contra n·r·min(n,r) con 1.",
        "En tamaños chicos pesa el término de orden menor n·min(n,r) (recorrer los candidatos en cada vuelta) y la "
        "factibilidad O(suma de |S_j|): por eso la pendiente global queda algo por debajo y las pendientes locales "
        "suben hacia la esperada; pendiente_ultimos_3 es la del régimen asintótico.",
        "Los puntos con n·r·min(n,r) > 5·10^7 se miden con 3 repeticiones (cada corrida pasa de un segundo).",
        "ciclo_interno_contado se cuenta con una lista que suma cada elemento recorrido, sin tocar el algoritmo.",
        "lineas_ejecutadas se cuenta con sys.settrace (líneas de auditoria.py y ponderada.py) en los puntos con n·r·min(n,r) <= 4·10^6.",
        "En los casos al azar el voraz da pocas vueltas (las listas son cortas y cada elección cubre varias categorías).",
    ]
    return Resultado("e3", "Voraz de cobertura: tiempo y conteo de líneas", filas, ajustes, graficas, notas)


# ---------------------------------------------------------------- e4


def _optimo(r, conjuntos, costos):
    """Óptimo con el método del verificador que salga más barato: DP sobre categorías (2^r · n)
    o enumeración de subconjuntos (2^n)."""
    mascaras = [sum(1 << k for k in set(S)) for S in conjuntos]
    if (1 << r) * len(conjuntos) <= (1 << len(conjuntos)):
        return verificadores._costo_minimo_por_mascaras(r, mascaras, costos)
    return verificadores._costo_minimo_por_subconjuntos(r, mascaras, costos)


def _resumen(filas):
    razones = [Fraction(f["costo_voraz"], f["optimo"]) for f in filas if f["optimo"] > 0]
    return {
        "instancias": len(filas),
        "violaciones_de_la_cota": sum(not f["dentro_de_la_cota"] for f in filas),
        "voraz_optimo_porcentaje": 100 * sum(f["costo_voraz"] == f["optimo"] for f in filas) / max(1, len(filas)),
        "razon_maxima": float(max(razones, default=1)),
        "razon_media": float(sum(razones, Fraction(0)) / len(razones)) if razones else 1.0,
    }


@experimento("e4", "La cota H(d) del voraz nunca se viola (con y sin costos) y es ajustada")
def e4(cfg):
    rng = random.Random(cfg.semilla)
    cantidad = 300 if cfg.rapido else 3000
    filas = []
    for k in range(cantidad):
        con_costos = k % 2 == 1
        r = rng.randint(2, 10)
        n = rng.randint(2, 14)
        conjuntos = [rng.sample(range(r), rng.randint(1, max(1, (r + 1) // 2))) for _ in range(n)]
        if auditoria.categorias_sin_cubrir(r, conjuntos):
            conjuntos.append(list(range(r)))  # se vuelve factible
        costos = [rng.randint(1, 20) for _ in conjuntos] if con_costos else [1] * len(conjuntos)
        if con_costos:
            elegidos, _ = ponderada.voraz_ponderado(r, conjuntos, costos, con_traza=False)
        else:
            elegidos, _ = auditoria.voraz(r, conjuntos, con_traza=False)
        costo_voraz = sum(costos[j] for j in elegidos)
        optimo = _optimo(r, conjuntos, costos)
        d = max(len(set(S)) for S in conjuntos)
        H = sinteticas.H(d)
        filas.append({
            "familia": "azar", "con_costos": con_costos, "n": len(conjuntos), "r": r, "d": d,
            "costo_voraz": costo_voraz, "optimo": optimo, "razon": round(costo_voraz / optimo, 6),
            "H_d": round(float(H), 6), "dentro_de_la_cota": costo_voraz <= H * optimo,
        })

    adversas = []
    for m in tamanos(cfg.rapido, range(3, 9), range(3, 6)):
        R, conjuntos, costos = _candidatos(sinteticas.familia_adversa_cardinal(m))
        v = len(auditoria.voraz(R, conjuntos, con_traza=False)[0])
        opt = _optimo(R, conjuntos, costos)
        d = max(len(S) for S in conjuntos)
        adversas.append({"familia": "adversa_cardinal", "con_costos": False, "n": len(conjuntos), "r": R, "d": d,
                         "costo_voraz": v, "optimo": opt, "razon": round(v / opt, 6),
                         "H_d": round(float(sinteticas.H(d)), 6), "dentro_de_la_cota": v <= sinteticas.H(d) * opt})
    for k in tamanos(cfg.rapido, range(2, 11), range(2, 6)):
        R, conjuntos, costos = _candidatos(sinteticas.familia_adversa_ponderada(k))
        v = sum(costos[j] for j in ponderada.voraz_ponderado(R, conjuntos, costos, con_traza=False)[0])
        opt = _optimo(R, conjuntos, costos)
        adversas.append({"familia": "adversa_ponderada", "con_costos": True, "n": len(conjuntos), "r": R, "d": k,
                         "costo_voraz": v, "optimo": opt, "razon": round(v / opt, 6),
                         "H_d": round(float(sinteticas.H(k)), 6), "dentro_de_la_cota": v <= sinteticas.H(k) * opt})
    filas.extend(adversas)

    azar = [f for f in filas if f["familia"] == "azar"]
    ajustes = {
        "sin_costos": _resumen([f for f in azar if not f["con_costos"]]),
        "con_costos": _resumen([f for f in azar if f["con_costos"]]),
        "adversa_cardinal": [{k: f[k] for k in ("r", "d", "costo_voraz", "optimo", "razon", "H_d")}
                             for f in adversas if f["familia"] == "adversa_cardinal"],
        "adversa_ponderada": [{k: f[k] for k in ("d", "costo_voraz", "optimo", "razon", "H_d")}
                              for f in adversas if f["familia"] == "adversa_ponderada"],
        "violaciones_totales": sum(not f["dentro_de_la_cota"] for f in filas),
    }

    # gráfica: razón máxima observada por d contra H(d)
    series = []
    for nombre, grupo in (("azar sin costos: razón máxima", [f for f in azar if not f["con_costos"]]),
                          ("azar con costos: razón máxima", [f for f in azar if f["con_costos"]])):
        por_d = {}
        for f in grupo:
            por_d[f["d"]] = max(por_d.get(f["d"], 0), f["razon"])
        ds = sorted(por_d)
        series.append({"nombre": nombre, "x": ds, "y": [por_d[d] for d in ds]})
    pond = [f for f in adversas if f["familia"] == "adversa_ponderada"]
    series.append({"nombre": "familia adversa ponderada", "x": [f["d"] for f in pond], "y": [f["razon"] for f in pond]})
    ds = list(range(1, max(f["d"] for f in filas if f["familia"] != "adversa_cardinal") + 1))
    series.append({"nombre": "cota H(d)", "x": ds, "y": [float(sinteticas.H(d)) for d in ds], "estilo": "linea",
                   "referencia": True})
    graficas = [Grafica("e4_cota", "Razón voraz / óptimo contra la cota H(d)", "d (máximo de categorías por candidato)",
                        "voraz / óptimo", series, log_x=False, log_y=False)]
    card = [f for f in adversas if f["familia"] == "adversa_cardinal"]
    graficas.append(Grafica(
        "e4_adversa_cardinal", "Familia adversa de cardinalidad: la razón crece como log r", "r (categorías)",
        "voraz / óptimo",
        [{"nombre": "voraz / óptimo", "x": [f["r"] for f in card], "y": [f["razon"] for f in card]},
         {"nombre": "cota H(d)", "x": [f["r"] for f in card], "y": [f["H_d"] for f in card], "estilo": "linea",
          "referencia": True}],
        log_x=True, log_y=False))
    notas = [
        "El óptimo se calcula con verificadores.py (aparte de los algoritmos): DP sobre categorías o enumeración de subconjuntos, la que sea más barata.",
        "La línea negra es la cota teórica H(d), no un ajuste.",
        "Familia adversa ponderada: el voraz paga L·H(k) y el óptimo L+1 (L = k!), así que la razón tiende a H(k).",
        "Familia adversa de cardinalidad: voraz m-1 contra óptimo 2, con r = 2(2^m - 2): la razón crece como log2(r)/2.",
    ]
    return Resultado("e4", "La cota H(d) del voraz", filas, ajustes, graficas, notas)
