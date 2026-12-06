#!/usr/bin/env python3
"""Corre la Parte 1, la Parte 2 y las variantes 1 y 3 sobre los casos y guarda salida, tiempo y traza por caso.

Uso:
    python ejecutar_casos.py                       # todos los .json de casos/  ->  resultados/
    python ejecutar_casos.py casos_propios --salida resultados_propios
    python ejecutar_casos.py casos/mi_caso.json    # un solo archivo

Por cada caso se crea  <salida>/caso_XX_<nombre>/  con:
    parte1_salida.json   parte1_traza.json   parte2_salida.json   parte2_traza.json
    variante1_salida.json   variante1_traza.json   variante3_salida.json   variante3_traza.json
    tiempos.json         verificacion.json   traza_legible.txt
y al final  <salida>/resumen.md, resumen.csv y resumen.json.
"""

import argparse
import csv
import json
import platform
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from ada import VERSION, aceleracion, auditoria, ponderada, variante3, verificadores  # noqa: E402
from ada.entrada import leer_instancia  # noqa: E402
from ada.errores import ErrorDeEntrada, InstanciaInfactible  # noqa: E402
from ada.medicion import medir  # noqa: E402


def _guardar(ruta, objeto):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(objeto, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _recolectar(rutas):
    archivos = []
    for ruta in rutas:
        p = Path(ruta)
        if p.is_dir():
            archivos.extend(sorted(p.glob("*.json")))
        elif p.is_file():
            archivos.append(p)
        else:
            print(f"[aviso] no existe {p}", file=sys.stderr)
    return archivos


def _texto_traza(inst, salida1, traza1, salida2, traza2, salida_v1=None, traza_v1=None, salida_v3=None,
                 traza_v3=None):
    L = []
    L.append(f"CASO {inst.nombre}  (versión {VERSION})")
    L.append(f"n = {inst.n} etapas, r = {inst.r} categorías, B = {inst.B}, aristas del flujo = {len(inst.aristas)}")
    L.append("")
    L.append("== PARTE 1: aceleración ==")
    L.append(f"método: {salida1['metodo']}")
    if salida1["metodo"] == "programacion_dinamica_cadena":
        L.append(f"recurrencia: {traza1['recurrencia']}")
        L.append(f"tabla DP: {traza1['dimension_tabla']['filas']} filas x {traza1['dimension_tabla']['columnas']} columnas")
        L.append("reconstrucción hacia atrás (de la última etapa a la primera):")
        L.append("  etapa  presupuesto_antes  DP[i][b]  decisión   costo  ahorro  presupuesto_después")
        for dec in reversed(traza1["decisiones_reconstruccion"]):
            dp = "-" if dec["dp_i_b"] is None else dec["dp_i_b"]
            L.append(
                f"  {dec['etapa']:<6} {dec['presupuesto_antes']:>17} {str(dp):>9}  "
                f"{'ACELERAR' if dec['acelerar'] else 'no       '} {dec['costo']:>7} {dec['ahorro']:>7} "
                f"{dec['presupuesto_despues']:>19}"
            )
    else:
        L.append(
            f"candidatas={traza1['etapas_candidatas']}  nodos explorados={traza1['nodos_explorados']}  "
            f"podas por cota={traza1['podas_por_cota']}  duración inicial (voraz)={traza1['duracion_solucion_inicial_voraz']}"
        )
        for m in traza1["mejoras_de_la_mejor_solucion"]:
            L.append(f"  mejora en el nodo {m['nodo']}: duración {m['duracion']} con costo {m['costo']}")
    L.append(f"etapas aceleradas: {salida1['etapas_aceleradas']}")
    L.append(
        f"costo usado = {salida1['costo_usado']} de B = {salida1['presupuesto_B']}; duración "
        f"{salida1['duracion_sin_acelerar']} -> {salida1['duracion_final']}  (ahorro {salida1['ahorro']}); "
        f"óptimo probado: {salida1['optimo_probado']}"
    )
    L.append("")
    L.append("== PARTE 2: cobertura de auditoría ==")
    if not salida2.get("factible", True):
        L.append(f"INFACTIBLE: {salida2['mensaje']}")
    else:
        L.append(f"método: voraz de mayor ganancia (desempate: {traza2['desempate']})")
        for v in traza2["vueltas"]:
            L.append(
                f"  vuelta {v['vuelta']}: elige {v['elegida']} (ganancia {v['ganancia']}), "
                f"cubre nuevas {v['categorias_nuevas']}; cubiertas {v['cubiertas_acumuladas']}/{inst.r}, faltan {v['faltan']}"
            )
        L.append(f"interacciones elegidas: {salida2['interacciones_elegidas']}  (tamaño {salida2['tamano']})")
    if salida_v1 is not None:
        L.append("")
        L.extend(_texto_variante1(inst, salida_v1, traza_v1))
    if salida_v3 is not None:
        L.append("")
        L.extend(_texto_variante3(salida_v3, traza_v3))
    return "\n".join(L) + "\n"


def _texto_variante1(inst, salida, traza):
    L = ["== VARIANTE 1: cobertura de auditoría con costos a_j =="]
    if not salida["aplica"]:
        L.append(f"NO APLICA: {salida['motivo']}")
        return L
    if not salida["factible"]:
        L.append(f"INFACTIBLE: {salida['mensaje']}")
        return L
    L.append(f"voraz: menor costo por categoría nueva (desempate: {traza['voraz']['desempate']})")
    for v in traza["voraz"]["vueltas"]:
        L.append(
            f"  vuelta {v['vuelta']}: elige {v['elegida']} (costo {v['costo']}, ganancia {v['ganancia']}, "
            f"costo por categoría {v['costo_por_categoria_nueva']}); acumulado {v['costo_acumulado']}, "
            f"cubiertas {v['cubiertas_acumuladas']}/{inst.r}"
        )
    vz, ex, comp = salida["voraz"], salida["exacto"], salida["comparacion"]
    L.append(f"voraz: {vz['interacciones_elegidas']}  costo {vz['costo_total']}")
    te = traza["exacto"]
    L.append(
        f"exacto: nodos explorados={te['nodos_explorados']}  podas por cota={te['podas_por_cota']}  "
        f"candidatos tras dominancia={te['candidatos_tras_dominancia']}  costo inicial (voraz)={te['costo_inicial_voraz']}"
    )
    for m in te["mejoras_de_la_mejor_solucion"]:
        L.append(f"  mejora en el nodo {m['nodo']}: costo {m['costo']}")
    L.append(f"exacto: {ex['interacciones_elegidas']}  costo {ex['costo_total']}; óptimo probado: {ex['optimo_probado']}")
    L.append(
        f"voraz / exacto = {comp['razon_voraz_sobre_exacto']}  (cota H(d) = {comp['factor_H_d']}, d = {comp['d']})"
    )
    return L


def _texto_variante3(salida, traza):
    L = ["== VARIANTE 3: aceleración en un flujo con rutas paralelas =="]
    if not salida["aplica"]:
        L.append(f"NO APLICA: {salida['motivo']}")
        return L
    ex, h, te = salida["exacto"], salida["heuristica"], traza["exacto"]
    L.append(f"duración sin acelerar: {salida['duracion_sin_acelerar']}, B = {salida['presupuesto_B']}")
    L.append(f"exacto: {ex['metodo']}")
    if ex["metodo"] == variante3.METODO_RAMAS:
        f = te["forma"]
        L.append(f"  forma: inicio {f['inicio']} -> ramas {f['ramas']} -> fin {f['fin']}")
        L.append(f"  presupuesto: serie {te['presupuestos']['serie']}, ramas {te['presupuestos']['ramas']}")
    else:
        L.append(f"  candidatas {len(te['candidatas'])}, subconjuntos revisados {te['subconjuntos_revisados']}, "
                 f"factibles {te['subconjuntos_factibles']}")
    if not ex["ejecutado"]:
        L.append(f"  NO SE EJECUTÓ: {ex['aviso']}")
    else:
        L.append(f"  acelera {ex['etapas_aceleradas']}  costo {ex['costo_usado']}; duración {ex['duracion_final']}; "
                 f"ruta crítica {ex['ruta_critica']}")
    L.append("heurística de la ruta crítica:")
    for p in traza["heuristica"]["pasos"]:
        L.append(f"  paso {p['paso']}: duración {p['duracion']}, ruta {p['ruta_critica']}, elige {p['elegida']} "
                 f"(costo acumulado {p['costo_acumulado']})")
    L.append(f"  acelera {h['etapas_aceleradas']}  costo {h['costo_usado']}; duración {h['duracion_final']}")
    if ex["ejecutado"]:
        L.append(f"heurística - exacto = {salida['comparacion']['diferencia']}")
    return L


def resolver_variante1(inst, repeticiones, limite_nodos_cobertura):
    """Voraz ponderado y cobertura exacta. Devuelve (salida, traza, tiempos) sin metadatos.

    El exacto se mide con todas las repeticiones solo si es rápido (pocos nodos); si no, una vez.
    """
    try:
        voraz, traza_v = ponderada.resolver(inst)
    except InstanciaInfactible as e:
        salida = {"aplica": True, "factible": False, "mensaje": str(e), "categorias_sin_cubrir": e.categorias_sin_cubrir}
        return salida, {}, None
    if not voraz["aplica"]:
        return {"aplica": False, "motivo": voraz["motivo"]}, {}, None
    exacto, traza_e = ponderada.resolver_exacto(inst, limite_nodos_cobertura)
    _, t_voraz = medir(lambda: ponderada.resolver(inst, con_traza=False), repeticiones)
    rep_exacto = repeticiones if traza_e["nodos_explorados"] <= 5000 else 1
    _, t_exacto = medir(lambda: ponderada.resolver_exacto(inst, limite_nodos_cobertura), rep_exacto)
    quitar = ("caso", "aplica")
    cv, ce = voraz["costo_total"], exacto["costo_total"]
    salida = {
        "aplica": True,
        "factible": True,
        "voraz": {k: v for k, v in voraz.items() if k not in quitar},
        "exacto": {k: v for k, v in exacto.items() if k not in quitar},
        "comparacion": {
            "costo_voraz": cv,
            "costo_exacto": ce,
            "diferencia": cv - ce,
            "razon_voraz_sobre_exacto": round(cv / ce, 4) if ce else (1.0 if cv == 0 else None),
            "d": voraz["d_max_categorias_por_candidato"],
            "factor_H_d": voraz["factor_H_d"],
            "nota": "si el exacto no está probado, su costo es el mejor encontrado y la razón no certifica la cota",
        },
    }
    return salida, {"voraz": traza_v, "exacto": traza_e}, {"voraz": t_voraz, "exacto": t_exacto}


def resolver_variante3(inst, repeticiones):
    """Exacto y heurística de la variante 3. Devuelve (salida, traza, tiempos).

    El Gray con muchos subconjuntos se mide una sola vez (puede tardar segundos).
    """
    salida, traza = variante3.resolver(inst)
    if not salida["aplica"]:
        return salida, traza, None
    rapido = traza["exacto"].get("subconjuntos_revisados", 0) <= 1 << 14
    _, t_exacto = medir(lambda: variante3.exacto(inst), repeticiones if rapido else 1)
    _, t_heuristica = medir(lambda: variante3.heuristica(inst), repeticiones)
    return salida, traza, {"exacto": t_exacto, "heuristica": t_heuristica}


def procesar_caso(ruta, numero, carpeta_salida, repeticiones, verificar, limite_nodos,
                  limite_nodos_cobertura=ponderada.LIMITE_NODOS_POR_DEFECTO):
    nombre = ruta.stem
    carpeta = carpeta_salida / f"caso_{numero:02d}_{nombre}"
    carpeta.mkdir(parents=True, exist_ok=True)
    fila = {"caso": nombre, "carpeta": carpeta.name}
    try:
        inst = leer_instancia(ruta)
    except ErrorDeEntrada as e:
        _guardar(carpeta / "error.json", {"caso": nombre, "error_de_entrada": str(e)})
        fila.update({"estado": "ERROR DE ENTRADA", "detalle": str(e)})
        print(f"[{nombre}] ERROR DE ENTRADA: {e}")
        return fila

    # ----- Parte 1
    salida1, traza1 = aceleracion.resolver(inst, traza_completa=True, limite_nodos=limite_nodos)
    _, tiempo1 = medir(lambda: aceleracion.resolver(inst, traza_completa=False, limite_nodos=limite_nodos), repeticiones)

    # ----- Parte 2
    try:
        salida2, traza2 = auditoria.resolver(inst)
        _, tiempo2 = medir(lambda: auditoria.resolver(inst, con_traza=False), repeticiones)
    except InstanciaInfactible as e:
        salida2 = {
            "caso": nombre,
            "factible": False,
            "mensaje": str(e),
            "categorias_sin_cubrir": e.categorias_sin_cubrir,
        }
        traza2, tiempo2 = {}, None

    # ----- Variante 1
    salida_v1, traza_v1, tiempo_v1 = resolver_variante1(inst, repeticiones, limite_nodos_cobertura)

    # ----- Variante 3
    salida_v3, traza_v3, tiempo_v3 = resolver_variante3(inst, repeticiones)

    meta = {"version": VERSION, "python": platform.python_version(), "caso": nombre, "archivo": ruta.name}
    _guardar(carpeta / "parte1_salida.json", {**meta, **salida1})
    _guardar(carpeta / "parte1_traza.json", {**meta, **traza1})
    _guardar(carpeta / "parte2_salida.json", {**meta, **salida2})
    _guardar(carpeta / "parte2_traza.json", {**meta, **traza2})
    _guardar(carpeta / "variante1_salida.json", {**meta, **salida_v1})
    _guardar(carpeta / "variante1_traza.json", {**meta, **traza_v1})
    _guardar(carpeta / "variante3_salida.json", {**meta, **salida_v3})
    _guardar(carpeta / "variante3_traza.json", {**meta, **traza_v3})
    _guardar(
        carpeta / "tiempos.json",
        {
            **meta,
            "nota": "tiempo del algoritmo solo (sin leer el archivo ni escribir resultados), mediana de varias repeticiones",
            "parte1": tiempo1,
            "parte2": tiempo2,
            "variante1_voraz": None if tiempo_v1 is None else tiempo_v1["voraz"],
            "variante1_exacto": None if tiempo_v1 is None else tiempo_v1["exacto"],
            "variante3_exacto": None if tiempo_v3 is None else tiempo_v3["exacto"],
            "variante3_heuristica": None if tiempo_v3 is None else tiempo_v3["heuristica"],
        },
    )
    (carpeta / "traza_legible.txt").write_text(
        _texto_traza(inst, salida1, traza1, salida2, traza2, salida_v1, traza_v1, salida_v3, traza_v3),
        encoding="utf-8",
    )

    ver1 = ver2 = ver_v1 = ver_v3 = None
    v1_completa = salida_v1["aplica"] and salida_v1["factible"]
    if verificar:
        ver1 = verificadores.verificar_parte1(ruta, salida1)
        ver2 = verificadores.verificar_parte2(ruta, salida2) if salida2.get("factible", True) else {"ok": True, "chequeos": {"nota": "instancia infactible: no hay cobertura que verificar"}}
        ver_v1 = (
            verificadores.verificar_variante1(ruta, salida_v1)
            if v1_completa
            else {"ok": True, "chequeos": {"nota": "la variante 1 no aplica o es infactible: no hay cobertura que verificar"}}
        )
        ver_v3 = (
            verificadores.verificar_variante3(ruta, salida_v3)
            if salida_v3["aplica"]
            else {"ok": True, "chequeos": {"nota": "la variante 3 no aplica"}}
        )
        _guardar(carpeta / "verificacion.json",
                 {**meta, "parte1": ver1, "parte2": ver2, "variante1": ver_v1, "variante3": ver_v3})

    fila.update(
        {
            "estado": "OK",
            "n_etapas": inst.n,
            "aristas": len(inst.aristas),
            "r_categorias": inst.r,
            "B": inst.B,
            "metodo_parte1": salida1["metodo"],
            "duracion_sin_acelerar": salida1["duracion_sin_acelerar"],
            "duracion_final": salida1["duracion_final"],
            "ahorro": salida1["ahorro"],
            "costo_usado": salida1["costo_usado"],
            "optimo_probado": salida1["optimo_probado"],
            "tiempo_parte1_ms": tiempo1["mediana_ms"],
            "factible_parte2": salida2.get("factible", True),
            "tamano_cobertura": salida2.get("tamano"),
            "interacciones": salida2.get("interacciones_elegidas"),
            "tiempo_parte2_ms": None if tiempo2 is None else tiempo2["mediana_ms"],
            "verifica_parte1": None if ver1 is None else ver1["ok"],
            "verifica_parte2": None if ver2 is None else ver2["ok"],
            "aplica_v1": salida_v1["aplica"],
            "factible_v1": salida_v1.get("factible"),
            "costo_v1_voraz": salida_v1["voraz"]["costo_total"] if v1_completa else None,
            "costo_v1_exacto": salida_v1["exacto"]["costo_total"] if v1_completa else None,
            "optimo_probado_v1": salida_v1["exacto"]["optimo_probado"] if v1_completa else None,
            "tiempo_v1_voraz_ms": tiempo_v1["voraz"]["mediana_ms"] if tiempo_v1 else None,
            "tiempo_v1_exacto_ms": tiempo_v1["exacto"]["mediana_ms"] if tiempo_v1 else None,
            "verifica_v1": None if ver_v1 is None else ver_v1["ok"],
            **_fila_v3(salida_v3, tiempo_v3),
            "verifica_v3": None if ver_v3 is None else ver_v3["ok"],
            "advertencias": inst.advertencias,
        }
    )
    print(
        f"[{nombre}] P1 {salida1['metodo']}: duración {salida1['duracion_sin_acelerar']}->{salida1['duracion_final']} "
        f"(ahorro {salida1['ahorro']}, costo {salida1['costo_usado']}/{inst.B}) {tiempo1['mediana_ms']} ms | "
        f"P2: {'cobertura de ' + str(salida2['tamano']) if salida2.get('factible', True) else 'INFACTIBLE'} | "
        f"V1: {_resumen_v1(salida_v1)} | V3: {_resumen_v3(salida_v3)}"
        + (f" | verificación P1={ver1['ok']} P2={ver2['ok']} V1={ver_v1['ok']} V3={ver_v3['ok']}" if verificar else "")
    )
    return fila


def _resumen_v1(salida_v1):
    if not salida_v1["aplica"]:
        return "no aplica"
    if not salida_v1["factible"]:
        return "INFACTIBLE"
    probado = "" if salida_v1["exacto"]["optimo_probado"] else " (no probado)"
    return f"voraz {salida_v1['voraz']['costo_total']}, exacto {salida_v1['exacto']['costo_total']}{probado}"


def _fila_v3(salida, tiempos):
    ex, h = salida.get("exacto", {}), salida.get("heuristica", {})
    return {
        "aplica_v3": salida["aplica"],
        "metodo_v3": ex.get("metodo"),
        "duracion_v3_exacto": ex.get("duracion_final"),
        "duracion_v3_heuristica": h.get("duracion_final"),
        "tiempo_v3_exacto_ms": tiempos["exacto"]["mediana_ms"] if tiempos else None,
        "tiempo_v3_heuristica_ms": tiempos["heuristica"]["mediana_ms"] if tiempos else None,
    }


def _resumen_v3(salida):
    if not salida["aplica"]:
        return "no aplica"
    exacto = salida["exacto"]["duracion_final"] if salida["exacto"]["ejecutado"] else "no ejecutado"
    return f"heurística {salida['heuristica']['duracion_final']}, exacto {exacto}"


def escribir_resumenes(filas, carpeta_salida):
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    _guardar(carpeta_salida / "resumen.json", {"version": VERSION, "casos": filas})
    campos = [
        "carpeta", "estado", "n_etapas", "aristas", "r_categorias", "B", "metodo_parte1",
        "duracion_sin_acelerar", "duracion_final", "ahorro", "costo_usado", "optimo_probado", "tiempo_parte1_ms",
        "factible_parte2", "tamano_cobertura", "tiempo_parte2_ms", "verifica_parte1", "verifica_parte2",
        "aplica_v1", "factible_v1", "costo_v1_voraz", "costo_v1_exacto", "optimo_probado_v1",
        "tiempo_v1_voraz_ms", "tiempo_v1_exacto_ms", "verifica_v1",
        "aplica_v3", "metodo_v3", "duracion_v3_exacto", "duracion_v3_heuristica", "tiempo_v3_exacto_ms",
        "tiempo_v3_heuristica_ms", "verifica_v3",
    ]
    with open(carpeta_salida / "resumen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    L = [f"# Resumen de resultados (versión {VERSION})", ""]
    L.append(
        "| Caso | n | aristas | r | B | Método P1 | Duración | Ahorro | Costo | ms P1 | Cobertura P2 | ms P2 "
        "| V1 costo voraz → exacto | V3 duración heurística → exacto | Verif. |"
    )
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f_ in filas:
        if f_["estado"] != "OK":
            L.append(f"| {f_['carpeta']} | — | — | — | — | {f_['estado']}: {f_['detalle']} | | | | | | | | | |")
            continue
        cob = f_["tamano_cobertura"] if f_["factible_parte2"] else "infactible"
        ver = (
            "—" if f_["verifica_parte1"] is None
            else ("OK" if f_["verifica_parte1"] and f_["verifica_parte2"] and f_["verifica_v1"] and f_["verifica_v3"]
                  else "FALLA")
        )
        if not f_["aplica_v1"]:
            v1 = "no aplica"
        elif not f_["factible_v1"]:
            v1 = "infactible"
        else:
            v1 = f"{f_['costo_v1_voraz']} → {f_['costo_v1_exacto']}" + ("" if f_["optimo_probado_v1"] else " (no probado)")
        tiempo2 = "—" if f_["tiempo_parte2_ms"] is None else f_["tiempo_parte2_ms"]
        if not f_["aplica_v3"]:
            v3 = "no aplica"
        else:
            exacto_v3 = "no ejecutado" if f_["duracion_v3_exacto"] is None else f_["duracion_v3_exacto"]
            v3 = f"{f_['duracion_v3_heuristica']} → {exacto_v3}"
        L.append(
            f"| {f_['carpeta']} | {f_['n_etapas']} | {f_['aristas']} | {f_['r_categorias']} | {f_['B']} | "
            f"{f_['metodo_parte1']} | {f_['duracion_sin_acelerar']} → {f_['duracion_final']} | {f_['ahorro']} | "
            f"{f_['costo_usado']} | {f_['tiempo_parte1_ms']} | {cob} | {tiempo2} | {v1} | {v3} | {ver} |"
        )
    (carpeta_salida / "resumen.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="*", default=[str(RAIZ / "casos")], help="carpetas o archivos .json (por defecto: casos/)")
    ap.add_argument("--salida", default=str(RAIZ / "resultados"), help="carpeta donde se guardan los resultados")
    ap.add_argument("--repeticiones", type=int, default=7, help="repeticiones para medir el tiempo (se reporta la mediana)")
    ap.add_argument("--limite-nodos", type=int, default=aceleracion.LIMITE_NODOS_POR_DEFECTO,
                    help="tope de nodos del solver general de la Parte 1")
    ap.add_argument("--limite-nodos-cobertura", type=int, default=ponderada.LIMITE_NODOS_POR_DEFECTO,
                    help="tope de nodos de la cobertura exacta de costo mínimo (variante 1)")
    ap.add_argument("--sin-verificar", action="store_true", help="no correr los verificadores independientes")
    args = ap.parse_args(argv)

    archivos = _recolectar(args.rutas)
    if not archivos:
        print("No se encontraron archivos .json para procesar.", file=sys.stderr)
        return 2
    salida = Path(args.salida)
    filas = []
    for k, ruta in enumerate(archivos, start=1):
        filas.append(procesar_caso(ruta, k, salida, args.repeticiones, not args.sin_verificar, args.limite_nodos,
                                   args.limite_nodos_cobertura))
    escribir_resumenes(filas, salida)
    print(f"\nListo: {len(filas)} caso(s). Resultados en {salida}")
    fallas = [
        f for f in filas
        if f["estado"] != "OK"
        or False in (f.get("verifica_parte1"), f.get("verifica_parte2"), f.get("verifica_v1"), f.get("verifica_v3"))
    ]
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
