"""Validación experimental: corre los experimentos y guarda CSV, JSON y gráficas.

Uso:
    python experimentos.py                      todos los experimentos (tamaños completos)
    python experimentos.py --rapido             tamaños chicos y 3 repeticiones (para probar, segundos)
    python experimentos.py --solo e0 e3         solo esos
    python experimentos.py --lista              muestra los experimentos disponibles
    python experimentos.py --salida carpeta     por defecto: resultados_experimentos/
    python experimentos.py --sin-graficas       no dibuja (también se salta solo si falta matplotlib)

Cada experimento escribe en la carpeta de salida <nombre>.csv (los datos), <nombre>.json (ajustes,
notas y datos de la máquina) y sus gráficas (.pdf para el informe y .png). Además se escribe
resumen.json con todos los ajustes. Los experimentos viven en src/ada/exp_*.py y se descubren solos.
"""

import argparse
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from ada import experimentacion as ex  # noqa: E402


def _resumen_anterior(ruta):
    """El resumen.json ya escrito (con --solo se conservan los demás experimentos). Si falta o está
    dañado se empieza de cero."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"experimentos": {}}
    if not isinstance(datos, dict) or not isinstance(datos.get("experimentos"), dict):
        return {"experimentos": {}}
    return datos


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validación experimental del proyecto Ruta (ADA 2026-B).")
    ap.add_argument("--solo", nargs="+", metavar="EXP", help="experimentos a correr (por ejemplo: e0 e3)")
    ap.add_argument("--rapido", action="store_true", help="tamaños chicos y 3 repeticiones")
    ap.add_argument("--repeticiones", type=int, default=None, help="repeticiones por medición (por defecto 7; 3 con --rapido)")
    ap.add_argument("--semilla", type=int, default=2026, help="semilla base de las instancias al azar")
    ap.add_argument("--salida", default=str(RAIZ / "resultados_experimentos"), help="carpeta de salida")
    ap.add_argument("--sin-graficas", action="store_true", help="no dibujar gráficas")
    ap.add_argument("--lista", action="store_true", help="mostrar los experimentos y salir")
    args = ap.parse_args(argv)

    registro = ex.descubrir()
    nombres = sorted(registro, key=ex.orden_natural)
    if args.lista:
        for nombre in nombres:
            print(f"{nombre:5} {registro[nombre][0]}")
        return 0
    elegidos = args.solo or nombres
    desconocidos = [x for x in elegidos if x not in registro]
    if desconocidos:
        print(f"Error: no existen {desconocidos}. Disponibles: {nombres}", file=sys.stderr)
        return 2

    repeticiones = args.repeticiones or (3 if args.rapido else 7)
    cfg = ex.Configuracion(rapido=args.rapido, repeticiones=repeticiones, semilla=args.semilla)
    salida = Path(args.salida)
    if salida.exists() and not salida.is_dir():
        print(f"Error: --salida {salida} es un archivo, no una carpeta", file=sys.stderr)
        return 2
    resumen_path = salida / "resumen.json"
    resumen = _resumen_anterior(resumen_path)
    for nombre in sorted(elegidos, key=ex.orden_natural):
        titulo, funcion = registro[nombre]
        print(f"{nombre}: {titulo} ...", flush=True)
        inicio = time.perf_counter()
        resultado = funcion(cfg)
        archivos = ex.guardar(resultado, salida, cfg, con_graficas=not args.sin_graficas)
        segundos = time.perf_counter() - inicio
        resumen["experimentos"][nombre] = {
            "titulo": titulo,
            "ajustes": json.loads((salida / f"{nombre}.json").read_text(encoding="utf-8"))["ajustes"],
            "archivos": archivos,
            "segundos": round(segundos, 1),
            "rapido": args.rapido,
        }
        print(f"   listo en {segundos:.1f} s: {', '.join(archivos)}")
    resumen["metadatos"] = ex.metadatos(cfg)
    resumen["experimentos"] = dict(sorted(resumen["experimentos"].items(), key=lambda kv: ex.orden_natural(kv[0])))
    resumen_path.write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados en {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
