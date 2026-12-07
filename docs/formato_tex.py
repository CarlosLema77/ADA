"""Ayudas para escribir LaTeX desde los resultados: leer JSON, escapar texto, formatear números y macros."""

import json


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def tex(texto):
    return str(texto).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("&", "\\&").replace("%", "\\%")


def num(x, decimales=3):
    """Número con coma decimal ({,} para que LaTeX no meta espacio). Los enteros salen tal cual."""
    if isinstance(x, float):
        return f"{x:.{decimales}f}".replace(".", "{,}")
    return str(x)


def lista(xs):
    return ", ".join(xs)


def macro(nombre, valor):
    return f"\\newcommand{{\\{nombre}}}{{{valor}}}"


def tabla(nombre, columnas, encabezado, filas):
    """Macro que se expande a un tabular con booktabs."""
    enc = f"{encabezado} \\\\\n\\midrule\n" if encabezado else ""
    return (f"\\newcommand{{\\{nombre}}}{{%\n\\begin{{tabular}}{{{columnas}}}\n\\toprule\n"
            f"{enc}" + "\n".join(filas) + "\n\\bottomrule\n\\end{tabular}}")
