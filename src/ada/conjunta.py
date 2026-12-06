"""Variante 2: un solo presupuesto B para auditar (cubrir todas las categorías) y acelerar.

La auditoría solo cambia cuánto presupuesto queda para acelerar, y más presupuesto nunca alarga el
flujo. Por eso lo óptimo es auditar con el costo mínimo a* y acelerar de forma óptima con B − a*.
El voraz cambia a* por el costo a_g del voraz ponderado (a_g <= H(d)·a*) y acelera con B − a_g.

Este módulo solo combina: la auditoría es de ponderada.py y la aceleración de aceleracion.py.
"""

from dataclasses import replace

from . import aceleracion, ponderada
from .auditoria import construir_candidatos
from .errores import InstanciaInfactible

METODO_EXACTO = "cobertura_minima_y_aceleracion_optima"
METODO_VORAZ = "voraz_ponderado_y_aceleracion_optima"
CLAVES_ACELERACION = ("metodo", "etapas_aceleradas", "costo_usado", "duracion_sin_acelerar", "duracion_final",
                      "ahorro", "optimo_probado")


def motivo_no_aplica(inst):
    """None si la variante 2 aplica; si no, el motivo."""
    if inst.B_conjunto is None:
        return "el caso no trae parametros.presupuesto_conjunto_aceleracion_y_auditoria"
    if inst.costos_auditoria is None:
        return inst.motivo_variante1_no_aplica
    return None


def acelerar_con(inst, presupuesto):
    """Aceleración óptima de la Parte 1 con el presupuesto que sobra después de auditar."""
    salida, _ = aceleracion.resolver(replace(inst, B=presupuesto), traza_completa=False)
    return {k: salida[k] for k in CLAVES_ACELERACION}


def combinar(inst, metodo, interacciones, costo_auditoria):
    """Audita `interacciones` (costo `costo_auditoria`) y acelera con lo que queda de B."""
    B = inst.B_conjunto
    solucion = {"metodo": metodo, "auditoria": {"interacciones": interacciones, "costo": costo_auditoria}}
    if costo_auditoria > B:
        return {**solucion, "factible": False,
                "mensaje": f"auditar cuesta {costo_auditoria} y el presupuesto conjunto es {B}"}
    acel = acelerar_con(inst, B - costo_auditoria)
    return {
        **solucion,
        "factible": True,
        "presupuesto_aceleracion": B - costo_auditoria,
        "aceleracion": acel,
        "costo_total": costo_auditoria + acel["costo_usado"],
        "duracion_final": acel["duracion_final"],
    }


def _situacion(a_estrella, a_g, B):
    if a_estrella > B:
        return "a* > B: ni la cobertura mínima cabe"
    if a_g > B:
        return "a* <= B < a_g: solo el exacto alcanza a auditar"
    return "a_g <= B: los dos alcanzan a auditar"


def resolver(inst, limite_nodos=ponderada.LIMITE_NODOS_POR_DEFECTO):
    """Exacto (a* + aceleración con B − a*) y voraz (a_g + aceleración con B − a_g). Devuelve (salida, traza)."""
    motivo = motivo_no_aplica(inst)
    if motivo is not None:
        return {"aplica": False, "motivo": motivo}, {}
    ids, conjuntos = construir_candidatos(inst)
    costos = inst.costos_auditoria
    try:  # el voraz va primero: si es infactible, avisa con los nombres de las categorías
        elegidos_voraz, traza_voraz = ponderada.voraz_ponderado(inst.r, conjuntos, costos, ids, inst.categorias)
    except InstanciaInfactible as e:
        return {"aplica": True, "factible": False, "mensaje": str(e),
                "categorias_sin_cubrir": e.categorias_sin_cubrir}, {}
    cobertura = ponderada.cobertura_exacta(inst.r, conjuntos, costos, limite_nodos)
    a_estrella = cobertura["costo"]
    a_g = sum(costos[j] for j in elegidos_voraz)

    exacto = combinar(inst, METODO_EXACTO, [ids[j] for j in cobertura["elegidos"]], a_estrella)
    exacto["auditoria"]["optimo_probado"] = cobertura["optimo_probado"]
    voraz = combinar(inst, METODO_VORAZ, [ids[j] for j in elegidos_voraz], a_g)
    ambos = exacto["factible"] and voraz["factible"]
    salida = {
        "aplica": True,
        "factible": exacto["factible"],
        "presupuesto_conjunto": inst.B_conjunto,
        "exacto": exacto,
        "voraz": voraz,
        "comparacion": {
            "a_estrella": a_estrella,
            "a_g": a_g,
            "diferencia_auditoria": a_g - a_estrella,
            "perdida_duracion": voraz["duracion_final"] - exacto["duracion_final"] if ambos else None,
            "situacion": _situacion(a_estrella, a_g, inst.B_conjunto),
        },
    }
    traza = {
        "cobertura_exacta": {k: cobertura[k] for k in ("nodos_explorados", "podas_por_cota", "optimo_probado")},
        "voraz_ponderado": traza_voraz,
    }
    return salida, traza
