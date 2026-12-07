"""Macros de los ejemplos de las variantes 2 y 3 (responsable A): salen de las carpetas de resultados.

Prefijos: EjVDosMon (monitor, variante 2), EjVDosProfe (caso de la profesora, variante 2),
EjCtlTres y EjCtlCuatro (casos de control de la guía, variante 3). Si falta la carpeta, no se escribe nada.
"""

from fractions import Fraction

from formato_tex import cargar, lista, macro, num, tabla


def _caso(carpeta, patron):
    return next(iter(sorted(carpeta.glob(patron))), None) if carpeta.exists() else None


def _etapas(xs):
    return lista(xs) if xs else "ninguna"


def _fraccion(texto):
    f = Fraction(texto)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def _vueltas(vueltas):
    """'E03 (razón $3/4$), luego E01 (razón $3$) y luego E02 (razón $4$)'."""
    partes = [f"{v['elegida']} (razón ${_fraccion(v['costo_por_categoria_nueva'])}$)" for v in vueltas]
    if len(partes) <= 1:
        return "".join(partes)
    return ", luego ".join(partes[:-1]) + " y luego " + partes[-1]


def _tabla_ahorro(nombre, filas_traza, a_estrella, a_g, sin_acelerar):
    filas = []
    for f in filas_traza:
        a = f["costo_auditoria"]
        if a_estrella <= a <= a_g:
            marca = "exacto" if a == a_estrella else "voraz" if a == a_g else ""
            etiqueta = f"${a}=a^*$" if a == a_estrella else f"${a}=a_g$" if a == a_g else str(a)
            filas.append(f"{etiqueta} & {f['presupuesto_aceleracion']} & {f['ahorro']} & "
                         f"{sin_acelerar - f['ahorro']} & {marca} \\\\")
    encabezado = "Costo de auditoría $a$ & Presupuesto $B-a$ & Ahorro $DP[n][B-a]$ & Duración &"
    return tabla(nombre, "@{}ccccc@{}", encabezado, filas)


def macros_v2(caso, p):
    salida = cargar(caso / "variante2_salida.json")
    if not (salida.get("aplica") and salida.get("factible") and salida["exacto"].get("ejecutado")):
        return []
    ex, vz, c = salida["exacto"], salida["voraz"], salida["comparacion"]
    traza = cargar(caso / "variante2_traza.json")
    out = [macro(f"{p}B", salida["presupuesto_conjunto"]),
           macro(f"{p}AEstrella", c["a_estrella"]),
           macro(f"{p}AuditExacto", _etapas(ex["auditoria"]["interacciones"])),
           macro(f"{p}PresExacto", ex["presupuesto_aceleracion"]),
           macro(f"{p}DurSin", ex["aceleracion"]["duracion_sin_acelerar"]),
           macro(f"{p}DurExacto", ex["duracion_final"])]
    if (caso / "parte2_salida.json").exists():
        out.append(macro(f"{p}R", cargar(caso / "parte2_salida.json")["r_categorias"]))
    if (caso / "variante1_salida.json").exists():
        v1 = cargar(caso / "variante1_salida.json").get("comparacion", {})
        if "d" in v1:
            out += [macro(f"{p}D", v1["d"]), macro(f"{p}HdA", num(float(v1["factor_H_d"]) * c["a_estrella"], 1))]
    if vz.get("factible"):
        out += [macro(f"{p}Ag", c["a_g"]),
                macro(f"{p}AuditVoraz", _etapas(vz["auditoria"]["interacciones"])),
                macro(f"{p}PresVoraz", vz["presupuesto_aceleracion"]),
                macro(f"{p}DurVoraz", vz["duracion_final"]),
                macro(f"{p}Perdida", c["perdida_duracion"])]
        cota = c.get("cota_perdida") or {}
        if cota.get("valor") is not None:
            out += [macro(f"{p}Rho", _fraccion(cota["rho_max"])), macro(f"{p}Delta", cota["delta"]),
                    macro(f"{p}Dmax", cota["d_max"]), macro(f"{p}Cota", num(float(cota["valor"]), 1))]
    vueltas = traza.get("voraz_ponderado", {}).get("vueltas")
    if vueltas:
        out.append(macro(f"{p}Vueltas", _vueltas(vueltas)))
    tabla_dp = traza.get("una_sola_tabla")
    if tabla_dp:
        dim, lectura = tabla_dp["dimension"], tabla_dp["lectura"]
        out += [macro(f"{p}N", dim["filas"] - 1), macro(f"{p}Filas", dim["filas"]), macro(f"{p}Columnas", dim["columnas"]),
                macro(f"{p}ColExacto", lectura["exacto"]["columna"])]
        if "voraz" in lectura:
            out.append(macro(f"{p}ColVoraz", lectura["voraz"]["columna"]))
        if vz.get("factible") and tabla_dp.get("ahorro_segun_costo_auditoria"):
            out.append(_tabla_ahorro(f"{p}Tabla", tabla_dp["ahorro_segun_costo_auditoria"], c["a_estrella"], c["a_g"],
                                     ex["aceleracion"]["duracion_sin_acelerar"]))
    return out


def _tabla_heuristica(nombre, pasos):
    """Una fila por vuelta: duración, ruta crítica, opciones que caben (d/c), elegida y costo acumulado."""
    filas = []
    for paso in pasos:
        opciones = ", ".join(f"{o['etapa']} (${o['d']}/{o['c']}$)" for o in paso["opciones"]) or "ninguna"
        ruta = "$\\to$".join(paso["ruta_critica"])
        filas.append(f"{paso['paso']} & {paso['duracion']} & {ruta} & {opciones} & "
                     f"{paso['elegida'] or 'se detiene'} & {paso['costo_acumulado']} \\\\")
    encabezado = "Vuelta & Duración & Ruta crítica & Caben ($d_i/c_i$) & Elige & Costo acumulado"
    return tabla(nombre, "@{}cclllc@{}", encabezado, filas)


def macros_v3(caso, p):
    salida = cargar(caso / "variante3_salida.json")
    if not salida.get("aplica"):
        return []
    out = [macro(f"{p}B", salida["presupuesto_B"]), macro(f"{p}DurSin", salida["duracion_sin_acelerar"])]
    for clave, sufijo in (("heuristica", "Heur"), ("exacto", "Ex"), ("enumeracion", "Enum")):
        s = salida.get(clave)
        if not s or not s.get("ejecutado"):
            continue
        out += [macro(f"{p}{sufijo}Etapas", _etapas(s["etapas_aceleradas"])),
                macro(f"{p}{sufijo}Costo", s["costo_usado"]),
                macro(f"{p}{sufijo}Dur", s["duracion_final"]),
                macro(f"{p}{sufijo}Ruta", "$\\to$".join(s["ruta_critica"]))]
    ruta_traza = caso / "variante3_traza.json"
    pasos = cargar(ruta_traza).get("heuristica", {}).get("pasos") if ruta_traza.exists() else None
    if pasos:
        out.append(_tabla_heuristica(f"{p}TablaHeur", pasos))
    return out


def macros_ejemplos_a(raiz):
    out = []
    fuentes = [(macros_v2, raiz / "resultados_monitor", "caso_*_variante_2", "EjVDosMon"),
               (macros_v2, raiz / "resultados", "caso_01_*", "EjVDosProfe"),
               (macros_v3, raiz / "resultados_control_v3", "caso_01_*", "EjCtlTres"),
               (macros_v3, raiz / "resultados_control_v4", "caso_01_*", "EjCtlCuatro")]
    for funcion, carpeta, patron, prefijo in fuentes:
        caso = _caso(carpeta, patron)
        if caso is None:
            continue
        archivo = "variante2_salida.json" if funcion is macros_v2 else "variante3_salida.json"
        if (caso / archivo).exists():
            out += funcion(caso, prefijo)
    return out
