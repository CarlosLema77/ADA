"""e0 · Calibración del método de medición.

Antes de creerle a una pendiente medida hay que ver que el método recupera pendientes conocidas en
esta máquina: una función lineal (pendiente 1), una cuadrática (pendiente 2) y ordenar con sorted
(n log n: entre 1 y 1,2 en estos rangos). Si aquí las pendientes salen bien, las de los
algoritmos del proyecto son creíbles.

También sirve de plantilla: un experimento es una función que recibe la Configuracion y devuelve un
Resultado con filas (CSV), ajustes (JSON) y gráficas.
"""

import random

from .experimentacion import Grafica, Resultado, ajuste_potencia, cronometrar, experimento, serie_del_ajuste, tamanos


def _lineal(n):
    s = 0
    for i in range(n):
        s += i
    return s


def _cuadratica(n):
    s = 0
    for i in range(n):
        for j in range(n):
            s += j
    return s


ETIQUETAS = {"lineal": "lineal (esperada 1)", "cuadratica": "cuadrática (esperada 2)", "ordenar": "sorted (n log n)"}


@experimento("e0", "Calibración: el método recupera pendientes conocidas (1, 2 y n log n)")
def e0(cfg):
    rng = random.Random(cfg.semilla)
    familias = {
        "lineal": (_lineal, tamanos(cfg.rapido, [2**k * 1000 for k in range(0, 9)], [1000, 2000, 4000, 8000]), 1.0),
        "cuadratica": (_cuadratica, tamanos(cfg.rapido, [50 * 2**k for k in range(0, 6)], [40, 80, 160]), 2.0),
        "ordenar": (None, tamanos(cfg.rapido, [2**k * 1000 for k in range(0, 9)], [1000, 2000, 4000, 8000]), None),
    }
    filas, ajustes, series = [], {}, []
    for nombre, (funcion, ns, esperada) in familias.items():
        xs, ys = [], []
        for n in ns:
            if nombre == "ordenar":
                datos = [rng.random() for _ in range(n)]  # se arma fuera del tiempo medido

                def medir_esto(datos=datos):
                    return sorted(datos)
            else:

                def medir_esto(funcion=funcion, n=n):
                    return funcion(n)
            t = cronometrar(medir_esto, cfg.repeticiones)
            filas.append({"funcion": nombre, "n": n, "tiempo_min_s": t["minimo_s"],
                          "tiempo_mediana_s": t["mediana_s"], "repeticiones": t["repeticiones"], "vueltas": t["vueltas"]})
            xs.append(n)
            ys.append(t["minimo_s"])
        ajuste = ajuste_potencia(xs, ys)
        ajuste["pendiente_esperada"] = esperada if esperada is not None else "entre 1 y 1.2 (n log n)"
        ajustes[nombre] = ajuste
        series.append({"nombre": ETIQUETAS[nombre], "x": xs, "y": ys, "estilo": "puntos"})
        series.append(serie_del_ajuste(ajuste, xs, f"ajuste: pendiente {ajuste['pendiente']:.2f}"))
    grafica = Grafica("e0_calibracion", "Calibración del método de medición", "n", "tiempo mínimo (s)", series)
    return Resultado("e0", "Calibración del método de medición", filas, ajustes, [grafica])
