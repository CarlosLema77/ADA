"""Herramientas de grafo para la variante 3 (flujo con rutas paralelas, DAG).

La duración del flujo es la de la ruta más larga (ruta crítica):
    fin[v] = peso[v] + max{ fin[u] : u -> v },   duración = max_v fin[v]
"""

from collections import Counter, deque
from dataclasses import dataclass

from .errores import ErrorDeEntrada


@dataclass
class RutaMasLarga:
    duracion: int
    ruta: list  # ruta crítica (índices), del inicio al final
    fin: list  # fin[v]: ruta más larga que termina en v
    orden: list  # orden topológico usado
    operaciones: dict  # {"etapas_procesadas": n, "aristas_relajadas": m}


def listas_de_adyacencia(ids, aristas):
    """Aristas (id_origen, id_destino) -> listas de sucesores por índice."""
    indice = {identificador: k for k, identificador in enumerate(ids)}
    sucesores = [[] for _ in ids]
    for origen, destino in aristas:
        if origen not in indice or destino not in indice:
            faltante = origen if origen not in indice else destino
            raise ErrorDeEntrada(f"la arista {origen} -> {destino} usa la etapa {faltante!r}, que no existe")
        sucesores[indice[origen]].append(indice[destino])
    return sucesores


def ruta_mas_larga(pesos, sucesores, ids=None):
    """Ruta más larga con Kahn (cola FIFO) + DP en el mismo recorrido. Θ(n + m).

    Desempates: el primer predecesor que llega y el final de menor índice.
    Lanza ErrorDeEntrada si hay un ciclo.
    """
    n = len(pesos)
    if len(sucesores) != n:
        raise ValueError(f"hay {n} pesos pero {len(sucesores)} listas de sucesores")

    grado_entrada = [0] * n
    for u in range(n):
        for v in sucesores[u]:
            grado_entrada[v] += 1

    cola = deque(k for k in range(n) if grado_entrada[k] == 0)
    llegada = [0] * n  # mejor fin entre los predecesores ya procesados
    anterior = [-1] * n
    fin = [0] * n
    orden = []
    aristas_relajadas = 0

    while cola:
        u = cola.popleft()
        orden.append(u)
        fin[u] = llegada[u] + pesos[u]
        for v in sucesores[u]:
            aristas_relajadas += 1
            if anterior[v] == -1 or fin[u] > llegada[v]:
                llegada[v] = fin[u]
                anterior[v] = u
            grado_entrada[v] -= 1
            if grado_entrada[v] == 0:
                cola.append(v)

    if len(orden) < n:
        nombres = ids if ids is not None else list(range(n))
        atrapadas = [nombres[k] for k in range(n) if grado_entrada[k] > 0]
        raise ErrorDeEntrada(
            "el flujo tiene un ciclo, así que no hay ruta más larga. "
            f"Etapas en el ciclo o detrás de él: {atrapadas[:10]}" + (" ..." if len(atrapadas) > 10 else "")
        )

    operaciones = {"etapas_procesadas": len(orden), "aristas_relajadas": aristas_relajadas}
    if n == 0:
        return RutaMasLarga(0, [], fin, orden, operaciones)

    final = 0
    for k in range(1, n):
        if fin[k] > fin[final]:
            final = k
    ruta = []
    actual = final
    while actual != -1:
        ruta.append(actual)
        actual = anterior[actual]
    ruta.reverse()
    return RutaMasLarga(fin[final], ruta, fin, orden, operaciones)


def ruta_critica_lexicografica(pesos, sucesores, orden):
    """De todas las rutas críticas (de una etapa sin predecesores a una sin sucesores), la
    lexicográficamente menor por índice. Θ(n + m): un recorrido hacia atrás.

    cola[v] = peso[v] + max{ cola[s] : v -> s } es la ruta más larga que EMPIEZA en v. Se arranca en
    la fuente de menor índice con cola = duración y en cada paso se sigue el sucesor de menor índice
    que mantiene la ruta crítica. `orden` es un orden topológico (el de ruta_mas_larga).
    """
    n = len(pesos)
    if n == 0:
        return []
    tiene_predecesor = [False] * n
    cola = [0] * n
    for v in reversed(orden):
        cola[v] = pesos[v] + max((cola[s] for s in sucesores[v]), default=0)
        for s in sucesores[v]:
            tiene_predecesor[s] = True
    duracion = max(cola)
    actual = min(v for v in range(n) if not tiene_predecesor[v] and cola[v] == duracion)
    ruta = [actual]
    while sucesores[actual]:
        falta = cola[actual] - pesos[actual]
        actual = min(s for s in sucesores[actual] if cola[s] == falta)
        ruta.append(actual)
    return ruta


def duracion_con_aceleracion(t, d, x, sucesores, ids=None):
    """Ruta más larga con las etapas x[i] = 1 aceleradas (duran t[i] - d[i])."""
    pesos = [t[i] - d[i] * x[i] for i in range(len(t))]
    return ruta_mas_larga(pesos, sucesores, ids)


# --------------------------------------------------------------------------------------------------
# Forma «ramas sin cruce»
# --------------------------------------------------------------------------------------------------
def ramas_sin_cruce(sucesores):
    """Reconoce la forma  inicio (cadena) -> k ramas (cadenas sin aristas entre sí) -> fin (cadena).

    Devuelve {"inicio": [...], "ramas": [[...], ...], "fin": [...]} con índices, o None si el grafo
    no tiene esa forma. Una rama puede ser vacía (arista directa del inicio al fin). Sin inicio
    común (varias fuentes) o sin fin común (varios sumideros), esa parte queda vacía. O(n + m).
    """
    n = len(sucesores)
    if n == 0:
        return None
    predecesores = [[] for _ in range(n)]
    for u in range(n):
        for v in sucesores[u]:
            predecesores[v].append(u)
    fuentes = [k for k in range(n) if not predecesores[k]]
    if not fuentes:
        return None

    inicio = []
    if len(fuentes) == 1:
        u = fuentes[0]
        inicio.append(u)
        while len(sucesores[u]) == 1 and len(predecesores[sucesores[u][0]]) == 1:
            u = sucesores[u][0]
            inicio.append(u)
        if not sucesores[u]:
            return {"inicio": inicio, "ramas": [], "fin": []}  # una sola cadena
        arranques = sucesores[u]
    else:
        arranques = fuentes

    ramas, uniones = [], set()
    for u in arranques:
        rama = []
        entrada = 0 if not inicio else 1
        while len(predecesores[u]) == entrada:
            rama.append(u)
            if len(sucesores[u]) > 1:
                return None
            if not sucesores[u]:
                u = None
                break
            u = sucesores[u][0]
            entrada = 1
        ramas.append(rama)
        uniones.add(u)
    if len(uniones) != 1:
        return None

    fin = []
    u = uniones.pop()
    while u is not None:
        fin.append(u)
        if len(sucesores[u]) > 1:
            return None
        u = sucesores[u][0] if sucesores[u] else None
        if u is not None and len(predecesores[u]) != 1:
            return None

    # comprobación final: las aristas de la forma son exactamente las del grafo
    nodos = inicio + [v for rama in ramas for v in rama] + fin
    if len(nodos) != n or len(set(nodos)) != n:
        return None
    esperadas = list(zip(inicio, inicio[1:])) + list(zip(fin, fin[1:]))
    for rama in ramas:
        cadena = inicio[-1:] + rama + fin[:1]
        esperadas += list(zip(cadena, cadena[1:]))
    reales = [(u, v) for u in range(n) for v in sucesores[u]]
    if Counter(esperadas) != Counter(reales):
        return None
    return {"inicio": inicio, "ramas": ramas, "fin": fin}
