"""Variante 3: aceleración sobre un flujo con rutas paralelas (grafo dirigido acíclico, DAG).

En la Parte 1 las etapas iban en fila (una cadena), así que la duración del flujo era la suma de
todas. Aquí hay ramas que avanzan al mismo tiempo: el flujo termina cuando termina la rama más lenta,
o sea que la duración es la de la RUTA MÁS LARGA (la ruta crítica).

Este módulo trae la pieza base de la variante 3: la ruta más larga en Θ(n + m) con un solo recorrido
de Kahn (cola FIFO) que va llenando la programación dinámica mientras avanza:

    fin[v] = peso[v] + max{ fin[u] : u -> v }      (0 si v no tiene predecesores)
    duración del flujo = max_v fin[v]

Cada etapa sale de la cola una sola vez y cada arista se revisa una sola vez: n + m pasos.
(grafo.orden_topologico usa un montículo para desempatar y por eso cuesta O(n log n + m); aquí se usa
una cola simple, que es la que da el Θ(n + m) que se cuenta en el informe.)

Las soluciones exacta y heurística de la variante 3 se construyen encima de `ruta_mas_larga`.
"""

from collections import deque
from dataclasses import dataclass

from .errores import ErrorDeEntrada


@dataclass
class RutaMasLarga:
    """Resultado de `ruta_mas_larga`. Las etapas se nombran por su índice (posición en la entrada)."""

    duracion: int  # longitud de la ruta más larga (suma de pesos de sus etapas)
    ruta: list  # una ruta crítica, del inicio al final del flujo
    fin: list  # fin[v] = duración de la ruta más larga que termina en v (incluida v)
    orden: list  # orden topológico en que se procesaron las etapas (cola FIFO)
    operaciones: dict  # {"etapas_procesadas": n, "aristas_relajadas": m}


def listas_de_adyacencia(ids, aristas):
    """Pasa las aristas (id_origen, id_destino) a listas de sucesores por índice.

    sucesores[u] = índices v con una arista u -> v, en el orden en que aparecen en `aristas`.
    """
    indice = {identificador: k for k, identificador in enumerate(ids)}
    sucesores = [[] for _ in ids]
    for origen, destino in aristas:
        if origen not in indice or destino not in indice:
            faltante = origen if origen not in indice else destino
            raise ErrorDeEntrada(f"la arista {origen} -> {destino} usa la etapa {faltante!r}, que no existe")
        sucesores[indice[origen]].append(indice[destino])
    return sucesores


def ruta_mas_larga(pesos, sucesores, ids=None):
    """Ruta de mayor suma de pesos en un DAG con pesos (enteros >= 0) en las etapas. Tiempo Θ(n + m).

    pesos[v]: duración de la etapa v.  sucesores[u]: lista de v con arista u -> v.
    ids (opcional): nombres de las etapas, solo para el mensaje de error.

    Recorrido de Kahn con cola FIFO: una etapa entra a la cola cuando ya salieron todos sus
    predecesores, así que al sacarla su `llegada` (el mejor fin entre sus predecesores) ya es
    definitiva. Desempates fijos: ante dos predecesores con el mismo fin se queda el primero que llegó;
    ante dos finales con la misma duración se queda el de menor índice.

    Lanza ErrorDeEntrada si hay un ciclo (alguna etapa nunca queda con grado de entrada 0).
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
    anterior = [-1] * n  # predecesor que da esa llegada (-1 = ninguno todavía)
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


def duracion_con_aceleracion(t, d, x, sucesores, ids=None):
    """Ruta más larga cuando las etapas con x[i] = 1 se aceleran (duran t[i] - d[i]). Θ(n + m)."""
    pesos = [t[i] - d[i] * x[i] for i in range(len(t))]
    return ruta_mas_larga(pesos, sucesores, ids)
