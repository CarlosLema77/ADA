#!/usr/bin/env python3
"""Regenera, en orden, todos los resultados que cita el informe y sus tablas.

1. Corre ejecutar_casos.py sobre cada carpeta de casos (profesora, propios, monitor y controles de la guía).
2. Escribe las tablas del informe: docs/generar_tablas.py y docs/generar_tablas_variantes.py.

Uso (desde la raíz del repositorio):
    python regenerar_resultados.py                    # 15 repeticiones por medición
    python regenerar_resultados.py --repeticiones 3   # más rápido, para probar
    python regenerar_resultados.py --mostrar          # solo muestra los pasos

Termina con código 1 si algún caso falla o no pasa la verificación; en ese caso no escribe las tablas.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

# (casos, carpeta de resultados)
CARPETAS = [
    ("casos", "resultados"),
    ("casos_propios", "resultados_propios"),
    ("casos_monitor", "resultados_monitor"),
    ("casos_control/control_variante_3_guia.json", "resultados_control_v3"),
    ("casos_control/control_variante_4_guia.json", "resultados_control_v4"),
]
TABLAS = ["docs/generar_tablas.py", "docs/generar_tablas_variantes.py"]


def pasos(repeticiones):
    """Los comandos que se corren, en orden."""
    python = sys.executable
    casos = [[python, "ejecutar_casos.py", origen, "--salida", destino, "--repeticiones", str(repeticiones)]
             for origen, destino in CARPETAS]
    return casos + [[python, script] for script in TABLAS]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeticiones", type=int, default=15, help="repeticiones por medición (por defecto 15)")
    ap.add_argument("--mostrar", action="store_true", help="solo muestra los comandos, sin correrlos")
    args = ap.parse_args(argv)
    if args.repeticiones < 1:
        ap.error("--repeticiones debe ser al menos 1")

    for k, comando in enumerate(pasos(args.repeticiones), start=1):
        texto = " ".join(["python"] + comando[1:])
        if args.mostrar:
            print(f"{k}. {texto}")
            continue
        print(f"\n== {k}. {texto}", flush=True)
        inicio = time.perf_counter()
        codigo = subprocess.run(comando, cwd=RAIZ).returncode
        print(f"   ({time.perf_counter() - inicio:.1f} s)")
        if codigo != 0:
            print(f"\nFalló el paso {k} (código {codigo}). Revisa el resumen de esa carpeta antes de seguir.",
                  file=sys.stderr)
            return 1
    if not args.mostrar:
        print("\nListo: resultados y tablas regenerados. Revisa `git status` antes del commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
