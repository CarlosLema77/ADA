"""e1 y e2 · Experimentos de la Parte 1: la programación dinámica sobre una cadena.

e1 — Tiempo contra n (B fijo) y contra B (n fijo). T = Θ(n·B): pendiente 1 en los dos barridos y
     pendiente 1 contra el número de celdas (n + 1)(B + 1).
e2 — Lo «pseudo» de pseudopolinomial: con n fijo se duplica B (y c_max con él, para que sigan
     cabiendo más o menos las mismas etapas). El tiempo es lineal en el VALOR de B, así que cada bit
     más de B lo duplica: crece como 2^bits, exponencial en el tamaño de la entrada.
"""

from . import aceleracion, sinteticas
from .entrada import leer_instancia
from .experimentacion import (Grafica, Resultado, ajuste_lineal, ajuste_potencia, cronometrar, experimento,
                              serie_del_ajuste, tamanos)

N_FIJO = 500
B_FIJO = 500


def _datos(caso):
    inst = leer_instancia(caso)
    e = [inst.etapas[k] for k in inst.orden]
    return [x.t for x in e], [x.c for x in e], [x.d for x in e], inst.B


def _medir(caso, repeticiones):
    t, c, d, B = _datos(caso)
    ahorro = aceleracion.dp_cadena(t, c, d, B, guardar_tabla=False)[0]
    tiempo = cronometrar(lambda: aceleracion.dp_cadena(t, c, d, B, guardar_tabla=False), repeticiones)
    return ahorro, tiempo


def ajuste_con_cola(xs, ys, esperada):
    """Ajuste de todos los puntos más el de los últimos 3 (régimen asintótico)."""
    aj = ajuste_potencia(xs, ys)
    aj["pendiente_esperada"] = esperada
    if len(xs) >= 3:
        aj["pendiente_ultimos_3"] = ajuste_potencia(xs[-3:], ys[-3:])["pendiente"]
    return aj


@experimento("e1", "Programación dinámica de la Parte 1: tiempo contra n y contra B")
def e1(cfg):
    barridos = {
        "n_con_B_fijo": tamanos(cfg.rapido, [250 * 2**k for k in range(8)], [100, 200, 400]),
        "B_con_n_fijo": tamanos(cfg.rapido, [125 * 2**k for k in range(8)], [100, 200, 400]),
    }
    filas, ajustes, series, todas_x, todas_y = [], {}, [], [], []
    for barrido, valores in barridos.items():
        xs, ys = [], []
        for k, v in enumerate(valores):
            n, B = (v, B_FIJO) if barrido == "n_con_B_fijo" else (N_FIJO, v)
            ahorro, t = _medir(sinteticas.cadena(n, B, cfg.semilla + k), cfg.repeticiones)
            celdas = (n + 1) * (B + 1)
            filas.append({"barrido": barrido, "n": n, "B": B, "celdas": celdas, "ahorro": ahorro,
                          "tiempo_min_s": t["minimo_s"], "tiempo_mediana_s": t["mediana_s"],
                          "repeticiones": t["repeticiones"], "ns_por_celda": t["minimo_s"] / celdas * 1e9})
            xs.append(v)
            ys.append(t["minimo_s"])
            todas_x.append(celdas)
            todas_y.append(t["minimo_s"])
        ajustes[barrido] = ajuste_con_cola(xs, ys, 1)
        etiqueta = f"contra n (B = {B_FIJO})" if barrido == "n_con_B_fijo" else f"contra B (n = {N_FIJO})"
        series.append({"nombre": etiqueta, "x": xs, "y": ys, "estilo": "puntos"})
        series.append(serie_del_ajuste(ajustes[barrido], xs, f"ajuste: pendiente {ajustes[barrido]['pendiente']:.2f}"))
    ajustes["contra_celdas"] = {**ajuste_potencia(todas_x, todas_y), "pendiente_esperada": 1}  # mezcla los barridos
    ajustes["contra_celdas_lineal"] = ajuste_lineal(todas_x, todas_y)
    graficas = [
        Grafica("e1_barridos", "Programación dinámica: tiempo contra n y contra B", "n o B", "tiempo mínimo (s)",
                series),
        Grafica("e1_celdas", "Programación dinámica: tiempo contra las celdas (n+1)(B+1)", "celdas",
                "tiempo mínimo (s)",
                [{"nombre": "los dos barridos", "x": todas_x, "y": todas_y, "estilo": "puntos"},
                 serie_del_ajuste(ajustes["contra_celdas"], todas_x,
                                  f"ajuste: pendiente {ajustes['contra_celdas']['pendiente']:.2f}")]),
    ]
    notas = [
        "Se mide dp_cadena sin guardar la tabla (solo el cálculo); las cadenas salen de sinteticas.cadena.",
        "Pendiente esperada 1 contra n, contra B y contra las celdas: T(n, B) = Θ(n·B).",
        "ns_por_celda casi constante confirma que cada celda cuesta lo mismo.",
    ]
    return Resultado("e1", "Programación dinámica de la Parte 1: tiempo contra n y contra B", filas, ajustes,
                     graficas, notas)


@experimento("e2", "Programación dinámica: el tiempo se duplica con cada bit de B (pseudopolinomial)")
def e2(cfg):
    n = 200
    bits = tamanos(cfg.rapido, list(range(7, 17)), [6, 7, 8, 9])
    filas, xs_B, ys = [], [], []
    for k, b in enumerate(bits):
        B = 2**b
        c_max = max(1, B // 10)  # sube con B: siguen cabiendo unas 20 etapas
        ahorro, t = _medir(sinteticas.cadena(n, B, cfg.semilla + k, c_max=c_max), cfg.repeticiones)
        filas.append({"n": n, "bits_de_B": b, "B": B, "c_max": c_max, "ahorro": ahorro,
                      "tiempo_min_s": t["minimo_s"], "tiempo_mediana_s": t["mediana_s"],
                      "repeticiones": t["repeticiones"]})
        xs_B.append(B)
        ys.append(t["minimo_s"])
    aj = ajuste_con_cola(xs_B, ys, 1)
    aj["factor_por_bit"] = 2 ** aj["pendiente"]
    if "pendiente_ultimos_3" in aj:
        aj["factor_por_bit_ultimos_3"] = 2 ** aj["pendiente_ultimos_3"]
    grafica = Grafica("e2_bits", f"Programación dinámica con n = {n}: cada bit de B duplica el tiempo",
                      "bits de B", "tiempo mínimo (s)",
                      [{"nombre": "medido", "x": bits, "y": ys, "estilo": "puntos"},
                       {"nombre": f"×{aj['factor_por_bit']:.2f} por bit", "x": bits,
                        "y": [aj["constante"] * (2**b) ** aj["pendiente"] for b in bits], "estilo": "linea"}],
                      log_x=False, log_y=True)
    notas = [
        f"n = {n} fijo; B = 2^bits y c_max = B/10, así el número de etapas que caben no cambia con B.",
        "Contra B la pendiente es 1 (lineal en el valor); contra los bits la curva es una recta en escala "
        "logarítmica: exponencial en el tamaño de la entrada. Por eso la DP es pseudopolinomial.",
        "factor_por_bit = 2^pendiente: cuánto se multiplica el tiempo al agregar un bit a B (esperado 2).",
    ]
    return Resultado("e2", "Programación dinámica: tiempo contra los bits de B", filas, {"contra_B": aj}, [grafica],
                     notas)
