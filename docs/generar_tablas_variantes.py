#!/usr/bin/env python3
"""Lee los resultados de las variantes y escribe docs/tablas_variantes.tex, que usa la sección de resultados.

Es el compañero de generar_tablas.py (Partes 1 y 2): así ningún número de las variantes se copia a mano.
Si falta una carpeta o un archivo (por ejemplo, resultados de antes de las variantes), esa tabla o cifra
no se escribe y el informe usa el valor por defecto de seccion_resultados.tex.

Uso (desde la raíz del repositorio):  python docs/generar_tablas_variantes.py
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def tex(texto):
    return str(texto).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("&", "\\&").replace("%", "\\%")


def num(x, decimales=3):
    if isinstance(x, float):
        return f"{x:.{decimales}f}".replace(".", "{,}")
    return str(x)


def lista(xs):
    return ", ".join(xs)


def macro(nombre, valor):
    return f"\\newcommand{{\\{nombre}}}{{{valor}}}"


def tabla(nombre, columnas, encabezado, filas):
    cuerpo = "\n".join(filas)
    enc = f"{encabezado} \\\\\n\\midrule\n" if encabezado else ""
    return (f"\\newcommand{{\\{nombre}}}{{%\n\\begin{{tabular}}{{{columnas}}}\n\\toprule\n"
            f"{enc}{cuerpo}\n\\bottomrule\n\\end{{tabular}}}}")


# ---------------------------------------------------------------- caso de la profesora


def macros_profe(carpeta):
    caso = next(carpeta.glob("caso_01_*"), None)
    if caso is None or not (caso / "variante1_salida.json").exists():
        return []
    out = []
    v1 = cargar(caso / "variante1_salida.json")
    t1 = cargar(caso / "variante1_traza.json")
    if v1.get("aplica") and v1.get("factible"):
        vz, ex, cmp_ = v1["voraz"], v1["exacto"], v1["comparacion"]
        te = t1["exacto"]
        out += [
            macro("VUnoProfeVoraz", vz["costo_total"]),
            macro("VUnoProfeExacto", ex["costo_total"]),
            macro("VUnoProfeRazon", num(cmp_["razon_voraz_sobre_exacto"])),
            macro("VUnoProfeD", cmp_["d"]),
            macro("VUnoProfeHd", num(cmp_["factor_H_d"])),
        ]

    filas = []

    def grupo(titulo):
        previo = "\\midrule\n" if filas else ""
        filas.append(f"{previo}\\multicolumn{{2}}{{@{{}}l}}{{\\textbf{{{titulo}}}}} \\\\\n\\midrule")

    if v1.get("aplica") and v1.get("factible"):
        grupo("Variante 1: auditoría con costos")
        filas.append(f"Voraz ponderado (en orden) & {lista(vz['interacciones_elegidas'])} · costo {vz['costo_total']} \\\\")
        probado = (f"óptimo probado en {te['nodos_explorados']} nodos ({te['podas_por_cota']} podas)"
                   if ex["optimo_probado"] else "mejor encontrada; el tope de nodos no alcanzó para probarla")
        filas.append(f"Cobertura exacta & {lista(ex['interacciones_elegidas'])} · costo {ex['costo_total']} · {probado} \\\\")
        filas.append(f"Voraz / óptimo & {num(cmp_['razon_voraz_sobre_exacto'])} "
                     f"(garantía $H({cmp_['d']})={num(cmp_['factor_H_d'])}$) \\\\")

    ruta_v2 = caso / "variante2_salida.json"
    if ruta_v2.exists():
        v2 = cargar(ruta_v2)
        if v2.get("aplica") and v2.get("factible"):
            ex2, vz2, c2 = v2["exacto"], v2["voraz"], v2["comparacion"]
            out += [macro("VDosProfePresupuesto", v2["presupuesto_conjunto"]),
                    macro("VDosProfeExacto", ex2["duracion_final"])]
            grupo("Variante 2: un solo presupuesto")
            filas.append(f"Presupuesto conjunto & {v2['presupuesto_conjunto']} \\\\")
            for etiqueta, s in (("Exacto", ex2), ("Voraz", vz2)):
                if s.get("factible"):
                    filas.append(f"{etiqueta} & audita {lista(s['auditoria']['interacciones'])} ({s['auditoria']['costo']}), "
                                 f"acelera con {s['presupuesto_aceleracion']}: duración {s['duracion_final']} \\\\")
                else:
                    filas.append(f"{etiqueta} & {tex(s.get('mensaje', 'no alcanza'))} \\\\")
            if vz2.get("factible"):
                out.append(macro("VDosProfeVoraz", vz2["duracion_final"]))
                cota = c2.get("cota_perdida") or {}
                extra = f" (cota {num(float(cota['valor']), 1)})" if cota.get("valor") is not None else ""
                filas.append(f"Pérdida del voraz & {c2['perdida_duracion']}{extra} \\\\")

    ruta_v3 = caso / "variante3_salida.json"
    if ruta_v3.exists():
        v3 = cargar(ruta_v3)
        if v3.get("aplica"):
            grupo("Variante 3: rutas paralelas")
            nombres = {"programacion_dinamica_por_ramas": "programación dinámica por ramas",
                       "enumeracion_codigo_gray": "enumeración en código Gray",
                       "heuristica_ruta_critica": "heurística de la ruta crítica"}
            for s in (v3["exacto"], v3["heuristica"]):
                if s.get("ejecutado"):
                    etiqueta = nombres.get(s["metodo"], tex(s["metodo"]))
                    etiqueta = etiqueta[0].upper() + etiqueta[1:]
                    if s is v3["exacto"]:
                        etiqueta = f"Exacto: {etiqueta[0].lower() + etiqueta[1:]}"
                    filas.append(f"{etiqueta} & "
                                 f"{lista(s['etapas_aceleradas'])} · costo {s['costo_usado']} · duración {s['duracion_final']} \\\\")
            if v3["exacto"].get("ejecutado"):
                out.append(macro("VTresProfeExacto", v3["exacto"]["duracion_final"]))
            if v3["heuristica"].get("ejecutado"):
                out.append(macro("VTresProfeHeuristica", v3["heuristica"]["duracion_final"]))

    if filas:
        out.append(tabla("TablaVariantesProfe", "@{}>{\\raggedright\\arraybackslash}p{4.8cm}"
                         ">{\\raggedright\\arraybackslash}p{10cm}@{}", "", filas))
    return out


# ---------------------------------------------------------------- casos propios y del monitor


def _celda_v1(f, cual):
    if not f.get("aplica_v1"):
        return "--"
    if not f.get("factible_v1"):
        return "infact."
    if cual == "voraz":
        return str(f["costo_v1_voraz"])
    return f"{f['costo_v1_exacto']}" + ("" if f.get("optimo_probado_v1") else "$^{*}$")


def _celda_v2(f, cual):
    if not f.get("aplica_v2"):
        return "--"
    if not f.get("factible_v2"):
        return "infact."
    valor = f.get(f"duracion_v2_{cual}")
    return "no alcanza" if valor is None else str(valor)


def _celda_v3(f, cual):
    if not f.get("aplica_v3"):
        return "--"
    valor = f.get(f"duracion_v3_{cual}")
    return "--" if valor is None else str(valor)


def _verifica(f):
    claves = [k for k in f if k.startswith("verifica_")]
    return "sí" if claves and all(f[k] is not False for k in claves) else "NO"


def tabla_variantes(nombre, carpetas, quitar_prefijo=""):
    """Una fila por caso de las carpetas dadas (una carpeta o una lista); los casos van en ese orden."""
    casos = []
    for carpeta in carpetas if isinstance(carpetas, (list, tuple)) else [carpetas]:
        ruta = carpeta / "resumen.json"
        if ruta.exists():
            casos += cargar(ruta)["casos"]
    if not casos or "aplica_v1" not in casos[0]:
        return [], 0
    filas = []
    for f in casos:
        caso = f["caso"].replace(quitar_prefijo, "") if quitar_prefijo else f["caso"]
        filas.append(f"\\texttt{{{tex(caso)}}} & {_celda_v1(f, 'voraz')} & {_celda_v1(f, 'exacto')} & "
                     f"{_celda_v2(f, 'voraz')} & {_celda_v2(f, 'exacto')} & "
                     f"{_celda_v3(f, 'heuristica')} & {_celda_v3(f, 'exacto')} & {_verifica(f)} \\\\")
    encabezado = ("& \\multicolumn{2}{c}{V1: costo} & \\multicolumn{2}{c}{V2: duración} & \\multicolumn{2}{c}{V3: duración} & \\\\\n"
                  "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\n"
                  "Caso & voraz & exacto & voraz & exacto & heur. & exacto & Verif.")
    return [tabla(nombre, "@{}lrrrrrrc@{}", encabezado, filas)], len(casos)


def main():
    out = ["% Archivo generado por docs/generar_tablas_variantes.py: no editar a mano."]
    out += macros_profe(RAIZ / "resultados")
    t, n = tabla_variantes("TablaVariantesPropios", RAIZ / "resultados_propios", "propio_")
    out += t + ([macro("NumCasosPropios", n)] if n else [])
    t, n = tabla_variantes("TablaVariantesMonitor", RAIZ / "resultados_monitor")
    out += t + ([macro("NumCasosMonitor", n)] if n else [])
    t, n = tabla_variantes("TablaVariantesControl", [RAIZ / "resultados_control_v3", RAIZ / "resultados_control_v4"])
    out += t

    destino = RAIZ / "docs" / "tablas_variantes.tex"
    destino.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"escrito {destino} ({len(out) - 1} definiciones)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
