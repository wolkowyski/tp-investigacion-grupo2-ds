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


def seccion(texto, col):
    print()
    print(color(f"▌ {texto}", col, "negrita"))
    print()


def parrafo(texto, col=None):
    for linea in textwrap.wrap(texto, ancho() - 4):
        print("  " + (color(linea, col) if col else linea))
    print()


def bien(texto):
    print(color(f"  ✔  {texto}", "verde", "negrita"))


def mal(texto):
    print(color(f"  ✘  {texto}", "rojo", "negrita"))


def nota(texto):
    for linea in textwrap.wrap(texto, ancho() - 6):
        print(color(f"     {linea}", "gris"))


def codigo(lineas):
    """Muestra un fragmento de código o SQL en un recuadro."""
    for linea in lineas:
        print(color("     │ ", "gris") + color(linea, "amarillo"))
    print()


def tabla(nombre, filas, columnas):
    """Imprime una lista de diccionarios como tabla. Si no entra, parte el texto de las columnas más anchas."""
    anchos = {c: max([len(c)] + [len(str(f[c])) for f in filas]) for c in columnas}
    while 5 + sum(anchos.values()) + 3 * (len(columnas) - 1) > ancho():
        anchos[max(anchos, key=anchos.get)] -= 1

    print(color(f"   ┌─ {nombre}", "gris"))
    print(color("   │ " + "   ".join(c.ljust(anchos[c]) for c in columnas), "gris"))
    if not filas:
        print(color("   │ (sin filas)", "gris"))
    for f in filas:
        celdas = [textwrap.wrap(str(f[c]), anchos[c]) for c in columnas]
        for renglon in zip_longest(*celdas, fillvalue=""):
            print(color("   │ ", "gris") + "   ".join(t.ljust(anchos[c]) for t, c in zip(renglon, columnas, strict=True)))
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
