"""
Utilidades para mostrar la demo en la terminal: colores, pausas con Enter,
tablas y la "línea de tiempo" en columnas (una columna por pedido).

No sabe nada de los casos ni de la base: es solo presentación.
"""
import os
import shutil
import sys
import textwrap
from itertools import zip_longest

os.system("")  # en Windows activa los colores ANSI de la terminal
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# python main.py --auto  -> corre sin pausas (para ensayar o para las pruebas)
AUTO = "--auto" in sys.argv

COLORES = {
    "azul": "\033[94m", "cian": "\033[96m", "violeta": "\033[95m",
    "naranja": "\033[38;5;215m", "amarillo": "\033[93m",
    "verde": "\033[92m", "rojo": "\033[91m", "gris": "\033[90m",
    "negrita": "\033[1m", "fin": "\033[0m",
}


def color(texto, *nombres):
    return "".join(COLORES[n] for n in nombres) + str(texto) + COLORES["fin"]


def ancho():
    return max(80, min(shutil.get_terminal_size((120, 30)).columns, 150))


def limpiar():
    if not AUTO:
        print("\033[2J\033[H", end="")


def pausa(mensaje):
    if AUTO:
        return
    input(color(f"   ⏎  {mensaje}", "gris"))
    print("\033[F\033[K", end="")  # borra el aviso para que no ensucie la pantalla


def titulo(texto, col):
    w = ancho()
    print()
    print(color("═" * w, col))
    print(color("  " + texto, col, "negrita"))
    print(color("═" * w, col))


def _con_marca(marca, texto, *estilos):
    """Escribe el texto detrás de su marca. Si no entra, sigue abajo, alineado y sin cortar palabras."""
    for linea in textwrap.wrap(texto, ancho() - 2, initial_indent=marca, subsequent_indent=" " * len(marca)):
        print(color(linea, *estilos))


def seccion(texto, col):
    print()
    _con_marca("▌ ", texto, col, "negrita")
    print()


def parrafo(texto, *estilos):
    _con_marca("  ", texto, *estilos)
    print()


def bien(texto):
    _con_marca("  ✔  ", texto, "verde", "negrita")


def mal(texto):
    _con_marca("  ✘  ", texto, "rojo", "negrita")


def sigue(texto):
    _con_marca("  ➜  ", texto, "cian", "negrita")


def nota(texto):
    _con_marca("     ", texto, "gris")


def codigo(lineas):
    """Muestra un fragmento de código o SQL en un recuadro."""
    for linea in lineas:
        for parte in textwrap.wrap(linea, ancho() - 8, subsequent_indent="    ", replace_whitespace=False, drop_whitespace=False):
            print(color("     │ ", "gris") + color(parte, "amarillo"))
    print()


def tabla(nombre, filas, columnas):
    """Imprime una lista de diccionarios como tabla. Si no entra, parte el texto de las columnas más anchas."""
    renglones = [columnas] + [[str(f[c]) for c in columnas] for f in filas]
    anchos = [max(map(len, textos)) for textos in zip(*renglones, strict=True)]
    while 5 + sum(anchos) + 3 * (len(anchos) - 1) > ancho():
        anchos[anchos.index(max(anchos))] -= 1

    barra = color("   │ ", "gris")
    print(color(f"   ┌─ {nombre}", "gris"))
    for n, celdas in enumerate(renglones):
        partes = zip_longest(*[textwrap.wrap(texto, w) for texto, w in zip(celdas, anchos, strict=True)], fillvalue="")
        for parte in partes:
            linea = "   ".join(texto.ljust(w) for texto, w in zip(parte, anchos, strict=True))
            print(barra + (color(linea, "gris") if n == 0 else linea))
    if not filas:
        print(barra + color("(sin filas)", "gris"))
    print(color("   └" + "─" * 20, "gris"))
    print()


class LineaDeTiempo:
    """Dibuja cada paso en la columna del pedido que lo ejecutó."""

    def __init__(self, nombres, colores):
        self.nombres = nombres
        self.colores = colores
        self.cw = max(18, (ancho() - 7) // len(nombres))   # 18: cuatro pedidos en una terminal de 80 columnas

    def encabezado(self):
        celdas = "".join(
            color("│ ", "gris") + color(n[: self.cw - 2].ljust(self.cw - 2), col, "negrita")
            for n, col in zip(self.nombres, self.colores, strict=True)
        )
        print(color(" paso ", "gris") + celdas)
        print(color("──────" + ("┼" + "─" * (self.cw - 1)) * len(self.nombres), "gris"))

    def paso(self, numero, nombre, texto, final):
        i = self.nombres.index(nombre)
        estilo = (self.colores[i], "negrita") if final else (self.colores[i],)
        separador, vacia = color("│ ", "gris"), " " * (self.cw - 2)
        for k, linea in enumerate(textwrap.wrap(texto, self.cw - 3)):
            celdas = [vacia] * len(self.nombres)
            celdas[i] = color(linea.ljust(self.cw - 2), *estilo)
            margen = color(f" {numero:>3}  " if k == 0 else " " * 6, "gris")
            print(margen + "".join(separador + c for c in celdas))
