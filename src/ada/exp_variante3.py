"""e6, e7 y e8 · Experimentos de la variante 3 (flujo con rutas paralelas).

e6 — Ruta más larga contra n + m en grafos por capas (con cruces). T = Θ(n + m): pendiente 1, y el
     conteo de operaciones es exactamente n + m. Se compara con el orden topológico de la entrega 1
     (con montículo, O(n log n + m)).
e7 — Los dos exactos:
     · código Gray contra el número k de candidatas: cada candidata más duplica el tiempo,
       T = O(2^k · (n + m)), pendiente 1 contra ese modelo;
     · DP por ramas (sin cruce) contra B con n fijo (T = O(n·B + k·B²): pendiente que sube hacia 2)
       y contra n con B fijo (pendiente 1): polinomial en n, a diferencia del Gray.
e8 — La heurística de la ruta crítica: tiempo contra n (O(n·(n + m)): pendiente cercana a 2, y
     pendiente 1 contra las operaciones contadas) y calidad contra el exacto en tres familias
     (grafos chicos con cruces contra el Gray, ramas sin cruce y cadenas contra la DP).
"""

from . import dag, grafo, sinteticas, variante3
from .entrada import leer_instancia
from .exp_aceleracion import ajuste_con_cola
from .experimentacion import Grafica, Resultado, cronometrar, experimento, serie_del_ajuste, tamanos

ANCHO_CAPAS = 8
RAMAS = 3


def _datos(caso):
    inst = leer_instancia(caso)
    e = inst.etapas
    return [x.t for x in e], [x.c for x in e], [x.d for x in e], inst.B, inst.sucesores


def _aristas(caso):
    return [x["id"] for x in caso["etapas"]], [(a["origen"], a["destino"]) for a in caso["flujo"]]


@experimento("e6", "Ruta más larga: tiempo contra n + m (Θ(n + m))")
def e6(cfg):
    ns = tamanos(cfg.rapido, [1000 * 2**k for k in range(7)], [200, 400, 800])
    filas, xs, ys, ys_heap = [], [], [], []
    for k, n in enumerate(ns):
        caso = sinteticas.capas(n, ANCHO_CAPAS, cfg.semilla + k)
        t, _, _, _, sucesores = _datos(caso)
        ids, aristas = _aristas(caso)
        r = dag.ruta_mas_larga(t, sucesores)
        m = len(aristas)
        tiempo = cronometrar(lambda: dag.ruta_mas_larga(t, sucesores), cfg.repeticiones)

        def con_monticulo():
            orden, _, predecesores = grafo.orden_topologico(ids, aristas)
            return grafo.camino_mas_largo(orden, predecesores, t)

        heap = cronometrar(con_monticulo, cfg.repeticiones)
        filas.append({"n": n, "m": m, "n_mas_m": n + m,
                      "operaciones": r.operaciones["etapas_procesadas"] + r.operaciones["aristas_relajadas"],
                      "duracion": r.duracion, "tiempo_min_s": tiempo["minimo_s"],
                      "tiempo_mediana_s": tiempo["mediana_s"], "repeticiones": tiempo["repeticiones"],
                      "tiempo_monticulo_min_s": heap["minimo_s"]})
        xs.append(n + m)
        ys.append(tiempo["minimo_s"])
        ys_heap.append(heap["minimo_s"])
    ajustes = {
        "cola_fifo": ajuste_con_cola(xs, ys, 1),
        "monticulo_entrega1": ajuste_con_cola(xs, ys_heap, "algo más de 1 (n log n + m)"),
        "operaciones_igual_a_n_mas_m": all(f["operaciones"] == f["n_mas_m"] for f in filas),
    }
    grafica = Grafica("e6_ruta_mas_larga", "Ruta más larga: tiempo contra n + m", "n + m", "tiempo mínimo (s)", [
        {"nombre": "cola FIFO (dag.py)", "x": xs, "y": ys, "estilo": "puntos"},
        serie_del_ajuste(ajustes["cola_fifo"], xs, f"ajuste: pendiente {ajustes['cola_fifo']['pendiente']:.2f}"),
        {"nombre": "con montículo (entrega 1)", "x": xs, "y": ys_heap, "estilo": "puntos"},
        serie_del_ajuste(ajustes["monticulo_entrega1"], xs,
                         f"ajuste: pendiente {ajustes['monticulo_entrega1']['pendiente']:.2f}"),
    ])
    notas = [
        f"Grafos de sinteticas.capas con ancho {ANCHO_CAPAS} y densidad 0,5 (hay cruces entre ramas).",
        "operaciones = etapas procesadas + aristas revisadas; debe ser exactamente n + m en todos los puntos.",
        "La versión con montículo de la entrega 1 hace lo mismo con desempate por posición: O(n log n + m).",
    ]
    return Resultado("e6", "Ruta más larga: tiempo contra n + m", filas, ajustes, [grafica], notas)


@experimento("e7", "Exactos de la variante 3: código Gray (exponencial) y DP por ramas (polinomial en n)")
def e7(cfg):
    filas, ajustes, graficas = [], {}, []

    # ----- código Gray: todos los subconjuntos caben (B enorme) -> 2^k rutas más largas
    xs_k, xs_modelo, ys = [], [], []
    for j, n in enumerate(tamanos(cfg.rapido, list(range(6, 18)), [4, 6, 8])):
        caso = sinteticas.capas(n, 3, cfg.semilla + j, B=10**9)
        for e in caso["etapas"]:  # todas ahorran algo: las n etapas son candidatas (k = n)
            e["reduccion_tiempo_si_acelera"] = max(1, e["reduccion_tiempo_si_acelera"])
        t, c, d, B, sucesores = _datos(caso)
        sol = variante3.exacto_enumeracion(t, c, d, B, sucesores, limite_candidatas=None)
        k, m = len(sol.candidatas), len(caso["flujo"])
        rep = cfg.repeticiones if k <= 14 else min(cfg.repeticiones, 3)
        tiempo = cronometrar(lambda: variante3.exacto_enumeracion(t, c, d, B, sucesores, limite_candidatas=None), rep)
        modelo = 2**k * (n + m)
        filas.append({"parte": "gray", "n": n, "m": m, "k": k, "B": "", "modelo": modelo,
                      "subconjuntos": sol.subconjuntos_revisados, "operaciones": sol.operaciones,
                      "tiempo_min_s": tiempo["minimo_s"], "tiempo_mediana_s": tiempo["mediana_s"],
                      "repeticiones": tiempo["repeticiones"]})
        xs_k.append(k)
        xs_modelo.append(modelo)
        ys.append(tiempo["minimo_s"])
    ajustes["gray_contra_modelo"] = ajuste_con_cola(xs_modelo, ys, 1)
    por_k = ajuste_con_cola([2**k for k in xs_k], ys, 1)
    ajustes["gray_factor_por_candidata"] = 2 ** por_k["pendiente"]
    graficas.append(Grafica("e7_gray", "Código Gray: cada candidata más duplica el tiempo", "candidatas k",
                            "tiempo mínimo (s)",
                            [{"nombre": "medido", "x": xs_k, "y": ys, "estilo": "puntos"},
                             {"nombre": f"×{ajustes['gray_factor_por_candidata']:.2f} por candidata", "x": xs_k,
                              "y": [por_k["constante"] * (2**k) ** por_k["pendiente"] for k in xs_k],
                              "estilo": "linea"}], log_x=False))

    # ----- DP por ramas: contra B (n fijo) y contra n (B fijo)
    series = []
    barridos = {
        "ramas_contra_B": [(60, B) for B in tamanos(cfg.rapido, [100 * 2**i for i in range(6)], [50, 100, 200])],
        "ramas_contra_n": [(n, 50) for n in tamanos(cfg.rapido, [50 * 2**i for i in range(7)], [20, 40, 80])],
    }
    for nombre, puntos in barridos.items():
        xs, ys = [], []
        for j, (n, B) in enumerate(puntos):
            caso = sinteticas.ramas(n, RAMAS, cfg.semilla + j, B=B)
            t, c, d, _, sucesores = _datos(caso)
            sol = variante3.exacto_ramas(t, c, d, B, sucesores)
            tiempo = cronometrar(lambda: variante3.exacto_ramas(t, c, d, B, sucesores), cfg.repeticiones)
            filas.append({"parte": nombre, "n": n, "m": len(caso["flujo"]), "k": RAMAS, "B": B,
                          "modelo": n * B + RAMAS * B * B, "subconjuntos": "",
                          "operaciones": sol.celdas_mochila + sol.pares_combinacion,
                          "tiempo_min_s": tiempo["minimo_s"], "tiempo_mediana_s": tiempo["mediana_s"],
                          "repeticiones": tiempo["repeticiones"]})
            xs.append(B if nombre == "ramas_contra_B" else n)
            ys.append(tiempo["minimo_s"])
        esperada = "sube hacia 2 (k·B² domina)" if nombre == "ramas_contra_B" else 1
        ajustes[nombre] = ajuste_con_cola(xs, ys, esperada)
        etiqueta = "contra B (n = 60)" if nombre == "ramas_contra_B" else "contra n (B = 50)"
        series.append({"nombre": etiqueta, "x": xs, "y": ys, "estilo": "puntos"})
        series.append(serie_del_ajuste(ajustes[nombre], xs, f"ajuste: pendiente {ajustes[nombre]['pendiente']:.2f}"))
    graficas.append(Grafica("e7_ramas", f"DP por ramas ({RAMAS} ramas): tiempo contra B y contra n", "B o n",
                            "tiempo mínimo (s)", series))
    notas = [
        "Gray: grafos por capas de ancho 3 con B enorme, así todos los 2^k subconjuntos caben y a cada uno se le "
        "calcula la ruta más larga. gray_factor_por_candidata es 2^pendiente contra 2^k (esperado ≈ 2).",
        f"DP por ramas: sinteticas.ramas con {RAMAS} ramas. Contra B el término k·B² hace que la pendiente suba de 1 "
        "hacia 2; contra n con B fijo es lineal.",
        "operaciones = celdas de las mochilas + parejas revisadas al combinar (DP) o la suma de n + m de cada ruta "
        "calculada (Gray).",
    ]
    return Resultado("e7", "Exactos de la variante 3: código Gray y DP por ramas", filas, ajustes, graficas, notas)


# ---------------------------------------------------------------- e8


def _calidad(familia, caso):
    t, c, d, B, sucesores = _datos(caso)
    h = variante3.heuristica_ruta_critica(t, c, d, B, sucesores)
    if familia == "capas_con_cruces":
        exacto = variante3.exacto_enumeracion(t, c, d, B, sucesores, limite_candidatas=None).duracion
    else:
        exacto = variante3.exacto_ramas(t, c, d, B, sucesores).duracion
    return h, exacto


@experimento("e8", "Heurística de la ruta crítica: tiempo O(n·(n + m)) y qué tan seguido es óptima")
def e8(cfg):
    filas, ajustes, graficas = [], {}, []
    vacio = {"duracion_heuristica": "", "duracion_exacta": "", "razon": "", "optima": ""}

    # ----- tiempo contra n
    xs, ys, xs_ops = [], [], []
    for j, n in enumerate(tamanos(cfg.rapido, [100 * 2**i for i in range(5)], [50, 100, 200])):
        caso = sinteticas.capas(n, ANCHO_CAPAS, cfg.semilla + j)
        t, c, d, B, sucesores = _datos(caso)
        h = variante3.heuristica_ruta_critica(t, c, d, B, sucesores)
        rep = cfg.repeticiones if n <= 400 else min(cfg.repeticiones, 3)
        tiempo = cronometrar(lambda: variante3.heuristica_ruta_critica(t, c, d, B, sucesores), rep)
        filas.append({"parte": "tiempo", "familia": "capas_con_cruces", "n": n, "m": len(caso["flujo"]),
                      "semilla": cfg.semilla + j, "vueltas": len(h.pasos), "operaciones": h.operaciones,
                      "tiempo_min_s": tiempo["minimo_s"], **vacio})
        xs.append(n)
        xs_ops.append(h.operaciones)
        ys.append(tiempo["minimo_s"])
    ajustes["tiempo_contra_n"] = ajuste_con_cola(xs, ys, "cerca de 2 (las vueltas crecen con n)")
    ajustes["tiempo_contra_operaciones"] = ajuste_con_cola(xs_ops, ys, 1)
    graficas.append(Grafica("e8_tiempo", "Heurística de la ruta crítica: tiempo contra n", "n",
                            "tiempo mínimo (s)", [
                                {"nombre": f"capas de ancho {ANCHO_CAPAS}", "x": xs, "y": ys, "estilo": "puntos"},
                                serie_del_ajuste(ajustes["tiempo_contra_n"], xs,
                                                 f"ajuste: pendiente {ajustes['tiempo_contra_n']['pendiente']:.2f}"),
                            ]))

    # ----- calidad contra el exacto
    cantidad = 30 if cfg.rapido else 300
    familias = {
        "capas_con_cruces": lambda s: sinteticas.capas(12, 3, s),
        "ramas_sin_cruce": lambda s: sinteticas.ramas(30, RAMAS, s),
        "cadena": lambda s: sinteticas.cadena(30, 150, s),
    }
    for familia, generar in familias.items():
        razones = []
        for i in range(cantidad):
            semilla = cfg.semilla + 10_000 + i
            caso = generar(semilla)
            h, exacto = _calidad(familia, caso)
            razon = h.duracion / exacto if exacto else 1.0
            razones.append(razon)
            filas.append({"parte": "calidad", "familia": familia, "n": len(caso["etapas"]),
                          "m": len(caso["flujo"]), "semilla": semilla, "vueltas": len(h.pasos),
                          "operaciones": h.operaciones, "tiempo_min_s": "", "duracion_heuristica": h.duracion,
                          "duracion_exacta": exacto, "razon": razon, "optima": h.duracion == exacto})
        ajustes[f"calidad_{familia}"] = {
            "instancias": cantidad,
            "optima_porcentaje": 100 * sum(r == 1 for r in razones) / cantidad,
            "razon_media": sum(razones) / cantidad,
            "razon_maxima": max(razones),
            "nunca_mejor_que_el_exacto": min(razones) >= 1,
        }
    notas = [
        "Tiempo: capas de sinteticas.capas con B = la mitad de la suma de costos; operaciones = 2(n + m) por vuelta (ruta "
        "más larga hacia adelante y ruta crítica lexicográfica hacia atrás). Los puntos con n > 400 se miden con 3 repeticiones.",
        "Calidad: razón = duración de la heurística / duración óptima (>= 1). Exacto: Gray en las capas (12 etapas, "
        f"con cruces), DP por ramas en ramas sin cruce ({RAMAS} ramas, 30 etapas) y en cadenas (30 etapas, B = 150).",
    ]
    return Resultado("e8", "Heurística de la ruta crítica: tiempo y calidad", filas, ajustes, graficas, notas)
