"""e5 · Variante 2: cuánto pierde el voraz según la holgura del presupuesto conjunto.

Para cada holgura h se generan cadenas al azar con cobertura (sinteticas.cadena_con_cobertura) y se
fija B = a* + h: con h = 0 solo cabe la cobertura mínima. Se mide, para cada h:
  · qué tan seguido el voraz ni siquiera alcanza a auditar (a_g > B);
  · la pérdida T(B − a_g) − T(B − a*) cuando los dos alcanzan, y qué tan seguido es 0;
  · que la pérdida nunca pase la cota ρ_max·(a_g − a*) + d_max (violaciones: deben ser 0).
"""

from . import conjunta, ponderada, sinteticas
from .auditoria import construir_candidatos
from .entrada import leer_instancia
from .experimentacion import Grafica, Resultado, experimento, tamanos

N_ETAPAS = 30
CATEGORIAS = 12
POR_CATEGORIA = 4  # cada interacción cubre entre 1 y 4 categorías


def instancia(semilla, holgura):
    """Caso de la variante 2 con B = a* + holgura. Devuelve (salida de conjunta, a*)."""
    caso = sinteticas.cadena_con_cobertura(N_ETAPAS, CATEGORIAS, semilla, B_conjunto=0, d=POR_CATEGORIA)
    inst = leer_instancia(caso)
    a_estrella = ponderada.cobertura_exacta(inst.r, construir_candidatos(inst)[1], inst.costos_auditoria,
                                            ponderada.LIMITE_NODOS_POR_DEFECTO)["costo"]
    caso["parametros"]["presupuesto_conjunto_aceleracion_y_auditoria"] = a_estrella + holgura
    return conjunta.resolver(leer_instancia(caso))[0], a_estrella


def resumen(filas):
    alcanzan = [f for f in filas if f["voraz_alcanza"]]
    perdidas = [f["perdida"] for f in alcanzan]
    return {
        "instancias": len(filas),
        "voraz_no_alcanza_porcentaje": 100 * (len(filas) - len(alcanzan)) / len(filas),
        "voraz_optimo_porcentaje": 100 * sum(p == 0 for p in perdidas) / len(perdidas) if perdidas else None,
        "perdida_media": sum(perdidas) / len(perdidas) if perdidas else None,
        "perdida_maxima": max(perdidas) if perdidas else None,
        "cota_media": sum(f["cota"] for f in alcanzan) / len(alcanzan) if alcanzan else None,
        "perdida_sobre_cota_maxima": max((f["perdida"] / f["cota"] for f in alcanzan if f["cota"]), default=None),
        "violaciones_de_la_cota": sum(not f["dentro_de_la_cota"] for f in alcanzan),
    }


@experimento("e5", "Variante 2: pérdida del voraz según la holgura del presupuesto conjunto")
def e5(cfg):
    holguras = tamanos(cfg.rapido, [0, 5, 10, 20, 40, 80, 160], [0, 10, 40])
    por_holgura = 20 if cfg.rapido else 200
    filas, ajustes = [], {}
    for h in holguras:
        grupo = []
        for i in range(por_holgura):
            semilla = cfg.semilla + 1000 * h + i
            salida, a_estrella = instancia(semilla, h)
            comp = salida["comparacion"]
            alcanza = salida["voraz"]["factible"]
            cota = comp["cota_perdida"]
            grupo.append({
                "holgura": h, "semilla": semilla, "a_estrella": a_estrella, "a_g": comp["a_g"],
                "B_conjunto": a_estrella + h, "voraz_alcanza": alcanza,
                "perdida": comp["perdida_duracion"] if alcanza else "",
                "cota": cota["valor"] if cota else "",
                "dentro_de_la_cota": cota["se_cumple"] if cota else "",
            })
        filas.extend(grupo)
        ajustes[f"holgura_{h}"] = resumen(grupo)
    ajustes["violaciones_totales"] = sum(a["violaciones_de_la_cota"] for a in ajustes.values())
    res = [ajustes[f"holgura_{h}"] for h in holguras]
    graficas = [
        Grafica("e5_perdida", "Variante 2: pérdida del voraz contra la holgura h = B − a*", "holgura h",
                "pérdida de duración", [
                    {"nombre": "pérdida media", "x": holguras, "y": [r["perdida_media"] or 0 for r in res],
                     "estilo": "puntos"},
                    {"nombre": "pérdida máxima", "x": holguras, "y": [r["perdida_maxima"] or 0 for r in res],
                     "estilo": "puntos"},
                    {"nombre": "cota media ρ_max·Δ + d_max", "x": holguras,
                     "y": [r["cota_media"] or 0 for r in res], "estilo": "linea", "referencia": True},
                ], log_x=False, log_y=False),
        Grafica("e5_alcanza", "Variante 2: el voraz no alcanza a auditar con poca holgura", "holgura h",
                "porcentaje de instancias", [
                    {"nombre": "voraz no alcanza (a_g > B)", "x": holguras,
                     "y": [r["voraz_no_alcanza_porcentaje"] for r in res], "estilo": "puntos"},
                    {"nombre": "voraz óptimo (cuando alcanza)", "x": holguras,
                     "y": [r["voraz_optimo_porcentaje"] or 0 for r in res], "estilo": "puntos"},
                ], log_x=False, log_y=False),
    ]
    notas = [
        f"Cadenas de {N_ETAPAS} etapas, {CATEGORIAS} categorías, cada interacción cubre de 1 a {POR_CATEGORIA}; "
        f"{por_holgura} instancias por holgura, B = a* + h.",
        "perdida = T(B − a_g) − T(B − a*) (solo cuando el voraz alcanza a auditar); cota = ρ_max·(a_g − a*) + d_max.",
        "violaciones_totales debe ser 0 (Teorema de la cota de la variante 2).",
    ]
    return Resultado("e5", "Variante 2: pérdida del voraz según la holgura", filas, ajustes, graficas, notas)
