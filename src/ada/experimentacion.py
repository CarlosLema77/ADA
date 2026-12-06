"""Herramientas de la validación experimental: medir, ajustar, guardar y graficar.

Aquí no hay experimentos: cada grupo vive en su propio módulo src/ada/exp_*.py y se registra con
@experimento("eX", "título"). experimentos.py los descubre solos, así que agregar uno nuevo no
obliga a tocar este archivo ni el de nadie más.

Medición (para que los tiempos sean comparables entre tamaños):
- el recolector de basura se apaga mientras se mide (gc.disable) y se vuelve a prender siempre;
- si la función es muy rápida se repite en un ciclo interno hasta que una medición dure al menos
  `minimo_por_medicion_s`, y se divide (así el reloj no redondea a cero);
- se toman varias repeticiones y se reporta el MÍNIMO como tiempo del algoritmo (lo demás es ruido
  de la máquina: otros programas, caché fría) y también la mediana.

Ajustes (sin numpy, con mínimos cuadrados):
- ajuste_potencia: y ≈ C · x^p ajustando una recta en log-log; p es la pendiente que se compara
  con la complejidad teórica y R² dice qué tan recta queda la nube.
- ajuste_lineal: y ≈ a · x + b; sirve para tiempo contra el modelo teórico (por ejemplo n·r·min(n,r)).
"""

import csv
import gc
import json
import math
import platform
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path

from . import VERSION


# ---------------------------------------------------------------- registro


@dataclass
class Configuracion:
    """Lo que cada experimento recibe. rapido=True: tamaños chicos y pocas repeticiones (para probar)."""

    rapido: bool = False
    repeticiones: int = 5
    semilla: int = 2026


@dataclass
class Grafica:
    """Una figura. series: [{"nombre", "x", "y", "estilo": "puntos" | "linea"}].

    Convención: una serie "linea" puesta justo después de una de "puntos" es su ajuste y se dibuja
    del mismo color con trazo discontinuo. Una serie con "referencia": True (por ejemplo una cota
    teórica) se dibuja aparte: negra y continua.
    """

    archivo: str  # sin extensión: se guarda .pdf (para el informe) y .png
    titulo: str
    eje_x: str
    eje_y: str
    series: list
    log_x: bool = True
    log_y: bool = True


@dataclass
class Resultado:
    nombre: str
    titulo: str
    filas: list  # lista de diccionarios con las mismas claves -> CSV
    ajustes: dict = field(default_factory=dict)
    graficas: list = field(default_factory=list)
    notas: list = field(default_factory=list)


REGISTRO = {}  # nombre -> (titulo, funcion)


def experimento(nombre, titulo):
    """Decorador: @experimento("e3", "Tiempo del voraz") registra la función (recibe una Configuracion)."""

    def registrar(funcion):
        if nombre in REGISTRO:
            raise ValueError(f"el experimento {nombre!r} ya está registrado")
        REGISTRO[nombre] = (titulo, funcion)
        return funcion

    return registrar


def descubrir():
    """Importa todos los módulos ada.exp_* (cada uno registra sus experimentos). Devuelve el registro."""
    import importlib
    import pkgutil

    from . import __path__ as ruta_paquete

    for modulo in sorted(m.name for m in pkgutil.iter_modules(ruta_paquete) if m.name.startswith("exp_")):
        importlib.import_module(f"{__package__}.{modulo}")
    return REGISTRO


def orden_natural(nombre):
    """e2 < e10 (no por texto)."""
    cifras = "".join(ch for ch in nombre if ch.isdigit())
    return (int(cifras) if cifras else -1, nombre)


# ---------------------------------------------------------------- medición


def cronometrar(funcion, repeticiones=5, minimo_por_medicion_s=0.002):
    """Tiempo de `funcion()` en segundos: {"minimo_s", "mediana_s", "repeticiones", "vueltas"}.

    `vueltas` es cuántas veces se llamó por medición (ciclo interno para funciones muy rápidas).
    """
    activo = gc.isenabled()
    gc.disable()
    try:
        vueltas = 1
        while True:  # calibra el ciclo interno
            inicio = time.perf_counter()
            for _ in range(vueltas):
                funcion()
            duracion = time.perf_counter() - inicio
            if duracion >= minimo_por_medicion_s or vueltas >= 1_000_000:
                break
            vueltas *= 2 if duracion == 0 else max(2, min(10, math.ceil(minimo_por_medicion_s / duracion)))
        tiempos = []
        for _ in range(max(1, repeticiones)):
            inicio = time.perf_counter()
            for _ in range(vueltas):
                funcion()
            tiempos.append((time.perf_counter() - inicio) / vueltas)
    finally:
        if activo:
            gc.enable()
    return {
        "minimo_s": min(tiempos),
        "mediana_s": statistics.median(tiempos),
        "repeticiones": len(tiempos),
        "vueltas": vueltas,
    }


# ---------------------------------------------------------------- ajustes


def _recta(xs, ys):
    """Mínimos cuadrados y = a·x + b. Devuelve (a, b, r2). ValueError si los datos no sirven."""
    n = len(xs)
    if n < 2 or n != len(ys):
        raise ValueError("hacen falta al menos 2 puntos (x, y)")
    if not all(math.isfinite(v) for v in (*xs, *ys)):
        raise ValueError("hay valores que no son números finitos (NaN o infinito)")
    try:
        mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx == 0:
            raise ValueError("todos los x son iguales: no se puede ajustar una recta")
        a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        b = my - a * mx
        sst = sum((y - my) ** 2 for y in ys)
        sse = sum((y - (a * x + b)) ** 2 for x, y in zip(xs, ys))
    except OverflowError:
        raise ValueError("valores demasiado grandes para ajustar") from None
    r2 = 1.0 if sst == 0 else 1 - sse / sst
    if not all(math.isfinite(v) for v in (a, b, r2)):
        raise ValueError("valores demasiado grandes o demasiado pequeños para ajustar")
    return a, b, r2


def ajuste_potencia(xs, ys):
    """y ≈ C · x^p por recta en log-log. Devuelve {"pendiente", "constante", "r2", "puntos"}."""
    if not all(math.isfinite(v) and v > 0 for v in (*xs, *ys)):
        raise ValueError("el ajuste log-log necesita x > 0 y y > 0 (números finitos)")
    p, logc, r2 = _recta([math.log(x) for x in xs], [math.log(y) for y in ys])
    try:
        constante = math.exp(logc)
    except OverflowError:
        raise ValueError("la constante del ajuste es demasiado grande") from None
    return {"pendiente": p, "constante": constante, "r2": r2, "puntos": len(xs)}


def ajuste_lineal(xs, ys):
    """y ≈ a · x + b. Devuelve {"a", "b", "r2", "puntos"}."""
    a, b, r2 = _recta(list(xs), list(ys))
    return {"a": a, "b": b, "r2": r2, "puntos": len(xs)}


# ---------------------------------------------------------------- guardar


def metadatos(configuracion):
    return {
        "version": VERSION,
        "python": platform.python_version(),
        "implementacion": platform.python_implementation(),
        "sistema": f"{platform.system()} {platform.release()}",
        "procesador": platform.processor() or platform.machine(),
        "configuracion": asdict(configuracion),
    }


def escribir_csv(ruta, filas):
    ruta = Path(ruta)
    columnas = list(filas[0]) if filas else []
    with ruta.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=columnas, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def leer_csv(ruta):
    with Path(ruta).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _redondear(valor):
    """6 cifras significativas; fracciones a decimal; NaN e infinito a None (JSON estándar)."""
    if isinstance(valor, Fraction):
        valor = float(valor)
    if isinstance(valor, float):
        return float(f"{valor:.6g}") if math.isfinite(valor) else None
    if isinstance(valor, dict):
        return {k: _redondear(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_redondear(v) for v in valor]
    return valor


def guardar(resultado, carpeta, configuracion, con_graficas=True):
    """Escribe <nombre>.csv, <nombre>.json y las gráficas. Devuelve la lista de archivos escritos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    escritos = []
    escribir_csv(carpeta / f"{resultado.nombre}.csv", resultado.filas)
    escritos.append(f"{resultado.nombre}.csv")
    notas = list(resultado.notas)
    if con_graficas and resultado.graficas:
        if hay_matplotlib():
            for g in resultado.graficas:
                escritos.extend(dibujar(g, carpeta))
        else:
            notas.append("sin gráficas: matplotlib no está instalado (pip install matplotlib)")
    datos = {
        "experimento": resultado.nombre,
        "titulo": resultado.titulo,
        "ajustes": _redondear(resultado.ajustes),
        "notas": notas,
        "archivos": escritos + [f"{resultado.nombre}.json"],
        "metadatos": metadatos(configuracion),
    }
    (carpeta / f"{resultado.nombre}.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    escritos.append(f"{resultado.nombre}.json")
    return escritos


# ---------------------------------------------------------------- gráficas


def hay_matplotlib():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return False
    return True


def dibujar(grafica, carpeta):
    """Guarda la gráfica en .pdf (vectorial, para LaTeX) y .png. Sin fecha en el PDF: así no cambia
    entre corridas si los datos no cambian."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    color = None
    for s in grafica.series:
        if s.get("referencia"):
            ax.plot(s["x"], s["y"], "-", color="black", label=s["nombre"], linewidth=1.2)
        elif s.get("estilo", "puntos") == "linea":
            # una línea justo después de unos puntos es su ajuste: mismo color, trazo discontinuo
            ax.plot(s["x"], s["y"], "--", color=color, label=s["nombre"], linewidth=1.2)
        else:
            (puntos,) = ax.plot(s["x"], s["y"], "o", label=s["nombre"], markersize=4)
            color = puntos.get_color()
    if grafica.log_x:
        ax.set_xscale("log")
    if grafica.log_y:
        ax.set_yscale("log")
    ax.set_title(grafica.titulo)
    ax.set_xlabel(grafica.eje_x)
    ax.set_ylabel(grafica.eje_y)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(loc="best", fontsize=8, framealpha=0.85)
    fig.tight_layout()
    pdf = Path(carpeta) / f"{grafica.archivo}.pdf"
    png = Path(carpeta) / f"{grafica.archivo}.png"
    fig.savefig(pdf, metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(png, dpi=150, metadata={"Software": None})
    plt.close(fig)
    return [pdf.name, png.name]


def serie_del_ajuste(ajuste, xs, nombre=None):
    """Serie 'linea' con la curva C·x^p del ajuste_potencia, para dibujarla sobre los puntos."""
    xs = sorted(xs)
    return {
        "nombre": nombre or f"ajuste: pendiente {ajuste['pendiente']:.2f} (R² {ajuste['r2']:.3f})",
        "x": xs,
        "y": [ajuste["constante"] * x ** ajuste["pendiente"] for x in xs],
        "estilo": "linea",
    }


def tamanos(rapido, completos, chicos):
    """Elige la lista de tamaños según el modo."""
    return chicos if rapido else completos


def imprimir(texto):
    print(texto, file=sys.stdout, flush=True)
