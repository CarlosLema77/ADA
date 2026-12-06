"""Lectura y validación de los casos (formato JSON de la profesora).

Estructura esperada (las claves que no se mencionan aquí se ignoran):

    parametros: {presupuesto_aceleracion_B, [numero_etapas], [numero_categorias_riesgo],
                 [presupuesto_conjunto_aceleracion_y_auditoria]}
                (presupuesto_aceleracion_B puede faltar si viene el conjunto: queda B = None)
    flujo:      [{origen, destino}, ...]            (también se acepta "caminos")
    etapas:     [{id, duracion_normal, costo_aceleracion, reduccion_tiempo_si_acelera,
                  riesgos_cubiertos_auditoria_completa, variaciones_auditoria,
                  [costo_auditoria]}, ...]          (también se acepta "estaciones")
    categorias_riesgo: [{id, categoria, importancia}, ...]

Costo de auditoría a_j (variante 1): se toma el "costo" de la variación con id "completa"; si la
etapa no la trae, se acepta el campo "costo_auditoria". Debe ser un entero >= 0. Si alguna etapa no
trae costo, la variante 1 no aplica a ese caso (Instancia.costos_auditoria es None).

Cualquier problema produce un ErrorDeEntrada que dice qué campo falla y por qué.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from .errores import ErrorDeEntrada
from .grafo import orden_topologico

CLAVES_ETAPAS = ("etapas", "estaciones")
CLAVES_FLUJO = ("flujo", "caminos")
CLAVES_ORIGEN = ("origen", "desde")
CLAVES_DESTINO = ("destino", "hasta")


@dataclass(frozen=True)
class Etapa:
    id: str
    t: int  # duración normal
    c: int  # costo de acelerar
    d: int  # reducción de tiempo si se acelera
    completa: tuple  # ids de las categorías que cubre la auditoría completa
    variaciones: tuple  # solo se lee; no se usa (se usa la auditoría completa)
    a: object = None  # costo de la auditoría completa (variante 1) o None si la etapa no lo trae


@dataclass
class Instancia:
    nombre: str
    etapas: list
    aristas: list  # [(id_origen, id_destino)]
    categorias: list  # ids de categoría, en el orden del archivo
    importancia: dict  # id de categoría -> importancia (si el archivo la trae)
    B: object  # presupuesto de aceleración o None (caso solo de la variante 2)
    B_conjunto: object  # presupuesto conjunto (variante 2) o None
    advertencias: list = field(default_factory=list)
    orden: list = field(default_factory=list)  # orden topológico (índices de etapa)
    sucesores: list = field(default_factory=list)
    predecesores: list = field(default_factory=list)

    @property
    def n(self):
        return len(self.etapas)

    @property
    def r(self):
        return len(self.categorias)

    @property
    def costos_auditoria(self):
        """Lista [a_1, ..., a_n] en el orden de las etapas, o None si la variante 1 no aplica."""
        if any(e.a is None for e in self.etapas):
            return None
        return [e.a for e in self.etapas]

    @property
    def motivo_variante1_no_aplica(self):
        """None si la variante 1 aplica; si no, un texto que dice qué etapas no traen costo."""
        sin_costo = [e.id for e in self.etapas if e.a is None]
        if not sin_costo:
            return None
        if len(sin_costo) == len(self.etapas):
            return "ninguna etapa trae costo de auditoría (variación 'completa' o 'costo_auditoria')"
        return f"las etapas {sin_costo} no traen costo de auditoría"


def _entero(valor, ruta, minimo=None):
    if isinstance(valor, bool):
        raise ErrorDeEntrada(f"{ruta}: debe ser un número entero, llegó {valor!r}")
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    if not isinstance(valor, int):
        raise ErrorDeEntrada(f"{ruta}: debe ser un número entero, llegó {valor!r}")
    if minimo is not None and valor < minimo:
        raise ErrorDeEntrada(f"{ruta}: debe ser >= {minimo}, llegó {valor}")
    return valor


def _lista(raw, claves, ruta):
    for clave in claves:
        if clave in raw:
            valor = raw[clave]
            if not isinstance(valor, list):
                raise ErrorDeEntrada(f"'{clave}' debe ser una lista, llegó {type(valor).__name__}")
            return clave, valor
    return None, None


def _campo(diccionario, claves, ruta):
    for clave in claves:
        if clave in diccionario:
            return diccionario[clave]
    raise ErrorDeEntrada(f"{ruta}: falta la clave '{claves[0]}'")


def _ids_de_riesgos(valor, ruta):
    if not isinstance(valor, list):
        raise ErrorDeEntrada(f"{ruta}: debe ser una lista de identificadores de categoría")
    out = []
    for k, x in enumerate(valor):
        if not isinstance(x, str) or not x:
            raise ErrorDeEntrada(f"{ruta}[{k}]: debe ser un identificador de texto, llegó {x!r}")
        out.append(x)
    return tuple(dict.fromkeys(out))  # sin repetidos, conservando el orden


def _costo_auditoria(e, ruta, completa, advertencias):
    """Costo a_j de auditar la etapa (variante 1). Devuelve un entero >= 0 o None si no viene.

    Primero busca la variación con id "completa"; si no está, el campo "costo_auditoria".
    """
    crudas = e.get("variaciones_auditoria", [])
    var_completa = None
    for v in crudas if isinstance(crudas, list) else []:
        if isinstance(v, dict) and v.get("id") == "completa":
            var_completa = v
            break
    a = None
    if var_completa is not None and "costo" in var_completa:
        a = _entero(var_completa["costo"], f"{ruta}.variaciones_auditoria['completa'].costo", 0)
        riesgos = var_completa.get("riesgos_cubiertos")
        if isinstance(riesgos, list):
            textos = [x for x in riesgos if isinstance(x, str)]
            if len(textos) != len(riesgos):  # trae números, null, listas...: solo se avisa
                advertencias.append(
                    f"{ruta}: la variación 'completa' tiene riesgos_cubiertos que no son identificadores de texto "
                    f"({riesgos!r}); se usa riesgos_cubiertos_auditoria_completa"
                )
            elif set(textos) != set(completa):
                advertencias.append(
                    f"{ruta}: la variación 'completa' cubre {sorted(set(textos))} pero "
                    f"riesgos_cubiertos_auditoria_completa dice {sorted(set(completa))}; se usa la segunda"
                )
    if "costo_auditoria" in e:
        directo = _entero(e["costo_auditoria"], f"{ruta}.costo_auditoria", 0)
        if a is None:
            a = directo
        elif directo != a:
            advertencias.append(
                f"{ruta}: costo_auditoria ({directo}) no coincide con el de la variación 'completa' ({a}); "
                "se usa el de la variación"
            )
    return a


def leer_instancia(origen, nombre=None):
    """Lee un caso desde un archivo JSON (ruta) o desde un diccionario ya cargado."""
    if isinstance(origen, dict):
        raw = origen
        nombre = nombre or "instancia"
    else:
        ruta_archivo = Path(origen)
        nombre = nombre or ruta_archivo.stem
        try:
            with open(ruta_archivo, encoding="utf-8") as f:
                raw = json.load(f)
        except FileNotFoundError:
            raise ErrorDeEntrada(f"no existe el archivo {ruta_archivo}") from None
        except json.JSONDecodeError as e:
            raise ErrorDeEntrada(f"{ruta_archivo.name} no es un JSON válido: {e}") from None
    if not isinstance(raw, dict):
        raise ErrorDeEntrada("el JSON debe ser un objeto con 'parametros', 'flujo' y 'etapas'")

    advertencias = []

    # ---- parámetros
    parametros = raw.get("parametros", {})
    if not isinstance(parametros, dict):
        raise ErrorDeEntrada("'parametros' debe ser un objeto")
    B_conjunto = parametros.get("presupuesto_conjunto_aceleracion_y_auditoria")
    if B_conjunto is not None:
        B_conjunto = _entero(B_conjunto, "parametros.presupuesto_conjunto_aceleracion_y_auditoria", 0)
    if "presupuesto_aceleracion_B" in parametros:
        B = _entero(parametros["presupuesto_aceleracion_B"], "parametros.presupuesto_aceleracion_B", 0)
    elif B_conjunto is not None:
        B = None  # caso solo de la variante 2: la Parte 1 y la variante 3 no aplican
    else:
        raise ErrorDeEntrada("falta parametros.presupuesto_aceleracion_B")

    # ---- categorías de riesgo
    categorias, importancia = [], {}
    clave_cat, lista_cat = _lista(raw, ("categorias_riesgo",), "categorias_riesgo")
    if lista_cat is not None:
        for k, item in enumerate(lista_cat):
            cid = item.get("id") if isinstance(item, dict) else item
            if not isinstance(cid, str) or not cid:
                raise ErrorDeEntrada(f"categorias_riesgo[{k}]: cada categoría necesita un 'id' de texto")
            if cid in categorias:
                raise ErrorDeEntrada(f"categorias_riesgo: el id '{cid}' está repetido")
            if isinstance(item, dict) and "importancia" in item:  # se guarda solo después de validar el id
                importancia[cid] = item["importancia"]
            categorias.append(cid)

    # ---- etapas
    clave_etapas, etapas_raw = _lista(raw, CLAVES_ETAPAS, "etapas")
    if etapas_raw is None:
        raise ErrorDeEntrada("falta la lista 'etapas'")
    if not etapas_raw:
        raise ErrorDeEntrada("'etapas' está vacía: se necesita al menos una etapa")
    etapas, vistos = [], set()
    for k, e in enumerate(etapas_raw):
        ruta = f"{clave_etapas}[{k}]"
        if not isinstance(e, dict):
            raise ErrorDeEntrada(f"{ruta}: cada etapa debe ser un objeto")
        eid = e.get("id")
        if not isinstance(eid, str) or not eid:
            raise ErrorDeEntrada(f"{ruta}: falta el 'id' de texto de la etapa")
        if eid in vistos:
            raise ErrorDeEntrada(f"{ruta}: el id de etapa '{eid}' está repetido")
        vistos.add(eid)
        ruta = f"etapa {eid}"
        t = _entero(_campo(e, ("duracion_normal",), ruta), f"{ruta}.duracion_normal", 0)
        c = _entero(_campo(e, ("costo_aceleracion",), ruta), f"{ruta}.costo_aceleracion", 0)
        d = _entero(_campo(e, ("reduccion_tiempo_si_acelera",), ruta), f"{ruta}.reduccion_tiempo_si_acelera", 0)
        if d > t:
            raise ErrorDeEntrada(
                f"{ruta}: reduccion_tiempo_si_acelera ({d}) no puede superar duracion_normal ({t})"
            )
        completa = _ids_de_riesgos(
            e.get("riesgos_cubiertos_auditoria_completa", []), f"{ruta}.riesgos_cubiertos_auditoria_completa"
        )
        # variaciones_auditoria no se usa: la profesora confirmó que se usa la auditoría completa; se lee sin validar
        variaciones = []
        crudas = e.get("variaciones_auditoria", [])
        for v in crudas if isinstance(crudas, list) else []:
            if isinstance(v, dict) and "id" in v:
                costo = v.get("costo")
                riesgos = v.get("riesgos_cubiertos", [])
                variaciones.append(
                    (
                        str(v["id"]),
                        costo if isinstance(costo, int) and not isinstance(costo, bool) else None,
                        tuple(x for x in riesgos if isinstance(x, str)) if isinstance(riesgos, list) else (),
                    )
                )
        a = _costo_auditoria(e, ruta, completa, advertencias)
        etapas.append(Etapa(eid, t, c, d, completa, tuple(variaciones), a))

    # ---- universo de categorías
    if lista_cat is None:
        union = []
        for e in etapas:
            union.extend(e.completa)
        categorias = list(dict.fromkeys(union))
        advertencias.append("el archivo no trae 'categorias_riesgo'; se usó la unión de las listas de las etapas")
    conocidas = set(categorias)
    for e in etapas:
        for x in e.completa:
            if x not in conocidas:
                raise ErrorDeEntrada(
                    f"etapa {e.id}: la categoría '{x}' de riesgos_cubiertos_auditoria_completa "
                    "no existe en categorias_riesgo"
                )

    # ---- flujo
    clave_flujo, flujo_raw = _lista(raw, CLAVES_FLUJO, "flujo")
    if flujo_raw is None:
        if len(etapas) > 1:
            raise ErrorDeEntrada(
                "falta la lista 'flujo' (aristas origen -> destino); sin ella no se sabe el orden de las etapas"
            )
        flujo_raw = []
    ids = [e.id for e in etapas]
    conocidos = set(ids)  # buscar en un conjunto: leer el flujo cuesta O(n + m), no O(n·m)
    aristas, vistas = [], set()
    for k, a in enumerate(flujo_raw):
        ruta = f"{clave_flujo}[{k}]"
        if isinstance(a, dict):
            origen_a = _campo(a, CLAVES_ORIGEN, ruta)
            destino_a = _campo(a, CLAVES_DESTINO, ruta)
        elif isinstance(a, (list, tuple)) and len(a) == 2:
            origen_a, destino_a = a
        else:
            raise ErrorDeEntrada(f"{ruta}: cada arista necesita 'origen' y 'destino'")
        for extremo, nombre_extremo in ((origen_a, "origen"), (destino_a, "destino")):
            try:
                desconocido = extremo not in conocidos
            except TypeError:  # un id que no es texto (p. ej. una lista) no es una etapa conocida
                desconocido = True
            if desconocido:
                raise ErrorDeEntrada(f"{ruta}: el {nombre_extremo} '{extremo}' no es una etapa conocida")
        if origen_a == destino_a:
            raise ErrorDeEntrada(f"{ruta}: la etapa '{origen_a}' no puede ir hacia sí misma")
        if (origen_a, destino_a) in vistas:
            advertencias.append(f"arista repetida {origen_a}->{destino_a}; se cuenta una sola vez")
            continue
        vistas.add((origen_a, destino_a))
        aristas.append((origen_a, destino_a))

    # ---- coherencia con los parámetros declarados (solo advertencias)
    declaradas = parametros.get("numero_etapas")
    if declaradas is not None and declaradas != len(etapas):
        advertencias.append(f"parametros.numero_etapas dice {declaradas} pero hay {len(etapas)} etapas")
    declaradas = parametros.get("numero_categorias_riesgo")
    if declaradas is not None and declaradas != len(categorias):
        advertencias.append(
            f"parametros.numero_categorias_riesgo dice {declaradas} pero hay {len(categorias)} categorías"
        )

    # ---- costos de auditoría: o los traen todas las etapas o ninguna
    con_costo = sum(e.a is not None for e in etapas)
    if 0 < con_costo < len(etapas):
        advertencias.append(
            f"solo {con_costo} de {len(etapas)} etapas traen costo de auditoría; la variante 1 no aplica a este caso"
        )

    orden, sucesores, predecesores = orden_topologico(ids, aristas)
    return Instancia(
        nombre=nombre,
        etapas=etapas,
        aristas=aristas,
        categorias=categorias,
        importancia=importancia,
        B=B,
        B_conjunto=B_conjunto,
        advertencias=advertencias,
        orden=orden,
        sucesores=sucesores,
        predecesores=predecesores,
    )
