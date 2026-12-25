"""
El bloque que la API imprime en su terminal por cada pedido, con las cuatro etapas
del recorrido cliente-servidor y las capas de una aplicación de tres capas:

  ① PEDIDO        cliente → servidor      la línea de pedido, los headers y el body JSON
  ② LÓGICA        capa de aplicación      la función del caso, sus pasos y su SQL
  ③ BASE DE DATOS capa de datos           qué filas cambiaron (INSERT / UPDATE / DELETE)
  ④ RESPUESTA     servidor → cliente      la línea de estado, los headers y el body JSON

Es solo presentación: los datos los junta registro.py.
"""
import json
import shutil
import textwrap
import threading
from pathlib import Path

from consola.pantalla import color
from infraestructura import db

HEADERS_COMUNES = {"content-type", "content-length"}             # en color normal; el resto, en gris
HEADERS_DEL_TEMA = {"idempotency-key", "idempotent-replayed"}    # destacados
COLOR_CAMBIO = {"INSERT": "verde", "UPDATE": "amarillo", "DELETE": "rojo"}

_imprimir = threading.Lock()   # que los bloques de dos pedidos no se mezclen


def imprimir(p):
    """El bloque completo de un pedido, o una sola línea si es de la prueba con hilos."""
    if p["carga"]:
        texto = (f"  {color('⇉', 'gris')} #{p['numero']:<4} {p['metodo']:<4} {p['ruta']:<38} → "
                 f"{color(_estado(p), _color_codigo(p))} {color('(prueba con hilos)', 'gris')}")
    else:
        bloque = _Bloque()
        _encabezado(bloque, p)
        _pedido(bloque, p)
        _logica(bloque, p)
        _base_de_datos(bloque, p)
        _respuesta(bloque, p)
        texto = "\n".join([*bloque.lineas, color("└" + "─" * (bloque.ancho - 2), "gris")]) + "\n"
    with _imprimir:
        print(texto, flush=True)


class _Bloque:
    """Junta las líneas del recuadro y las parte al ancho de la terminal."""

    def __init__(self):
        self.ancho = max(50, min(shutil.get_terminal_size((100, 30)).columns, 130))
        self.lineas = []

    def cruda(self, texto=""):
        self.lineas.append(color("│", "gris") + texto)

    def linea(self, texto, *estilos, sangria=3):
        for parte in textwrap.wrap(texto, self.ancho - sangria - 3, subsequent_indent="    "):
            self.cruda(" " * sangria + (color(parte, *estilos) if estilos else parte))

    def etapa(self, numero, nombre, detalle, col):
        self.cruda()
        self.cruda(f" {color(f'{numero} {nombre}', col, 'negrita')}  {color(detalle, 'gris')}")

    def headers(self, headers):
        for nombre, valor in headers:
            if nombre.lower() in HEADERS_DEL_TEMA:
                self.linea(f"{nombre}: {valor}", "cian", "negrita")
            elif nombre.lower() in HEADERS_COMUNES:
                self.linea(f"{nombre}: {valor}")
            else:
                self.linea(f"{nombre}: {valor}", "gris")

    def json(self, texto, col, maximo=16):
        try:
            lineas = json.dumps(json.loads(texto), ensure_ascii=False, indent=2).splitlines()
        except ValueError:
            lineas = texto.splitlines()
        self.cruda()
        for linea in lineas[:maximo]:
            self.linea(linea, col)
        if len(lineas) > maximo:
            self.linea(f"… ({len(lineas) - maximo} líneas más)", col)


def _encabezado(b, p):
    izquierda = f"┌─ #{p['numero']} · {p['hora']} · {p['metodo']} {p['ruta']} → "
    resto = max(0, b.ancho - len(izquierda) - len(_estado(p)) - 2)
    b.lineas.append(color(izquierda, "gris") + color(_estado(p), _color_codigo(p), "negrita") + " " + color("─" * resto, "gris"))


def _pedido(b, p):
    b.etapa("①", "PEDIDO", "cliente → servidor · capa de presentación (Postman)", "cian")
    b.linea(f"{p['metodo']} {p['ruta_completa']} {p['version']}", "cian", "negrita")
    b.headers(p["headers_pedido"])
    if p["body_pedido"]:
        b.json(p["body_pedido"], "amarillo")


def _logica(b, p):
    funcion = next((e for e in p["eventos"] if e[0] == "funcion"), None)
    b.etapa("②", "LÓGICA", "capa de aplicación · " + (f"{funcion[1]}() en {funcion[2]}" if funcion
                                                     else "no llegó a una función de los casos"), "violeta")
    if p["ruta"] == "/reset":
        b.linea("db.reiniciar(): DROP TABLE + CREATE TABLE de las 5 tablas, e INSERT de Carlos y Diana", "gris")
    elif not p["eventos"]:
        b.linea("sin pasos ni SQL", "gris")
    else:
        if p["eventos"][0][0] != "funcion":
            b.linea("la API valida el pedido:", "gris")
        for evento in p["eventos"]:
            _evento(b, *evento)
    if p["error"]:
        b.linea(f"✘ {p['error']}", _color_codigo(p), "negrita")


def _evento(b, tipo, dato, archivo=None):
    if tipo == "funcion":
        b.linea(f"→ llama a {dato}()  [{archivo}]", "violeta", "negrita")
    elif tipo == "paso":
        b.linea(f"· {dato}")
    elif tipo == "sql":
        for i, parte in enumerate(textwrap.wrap(dato, b.ancho - 14, subsequent_indent="  ")):
            b.cruda("   " + (color("SQL› ", "gris") if i == 0 else " " * 5) + color(parte, "naranja"))
    elif tipo == "filas":
        estilo = ("gris",) if dato else ("amarillo", "negrita")
        b.cruda(" " * 8 + color(f"↳ {dato} fila" + ("" if dato == 1 else "s"), *estilo))
    elif tipo == "error":
        b.linea(f"   ↳ ✘ {dato}", "rojo", "negrita", sangria=5)


def _base_de_datos(b, p):
    b.etapa("③", "BASE DE DATOS", f"capa de datos · {Path(db.RUTA).name} (SQLite)", "amarillo")
    if p["ruta"] == "/reset":
        b.linea("todas las tablas vuelven al estado inicial", "amarillo")
    elif not p["cambios"]:
        b.linea("sin cambios" + ("  (GET es seguro: solo lee, no modifica el estado)" if p["metodo"] == "GET" else ""), "gris")
    ancho_tabla = max((len(c["tabla"]) for c in p["cambios"]), default=0)
    for c in [] if p["ruta"] == "/reset" else p["cambios"]:
        col = COLOR_CAMBIO[c["tipo"]]
        b.cruda(f"   {color(c['tabla'].ljust(ancho_tabla + 2), 'negrita')}{color(c['tipo'], col, 'negrita')}"
                + color(f"  ({c['pk']} = {_valor(c['clave'])})", "gris"))
        if c["tipo"] == "UPDATE":
            detalle = ", ".join(f"{col}: {_valor(a)} → {_valor(d)}" for col, (a, d) in c["columnas"].items())
        else:
            detalle = " ".join(f"{col}={_valor(v)}" for col, v in c["fila"].items())
        b.linea(detalle, col, sangria=5)


def _respuesta(b, p):
    b.etapa("④", "RESPUESTA", "servidor → cliente", _color_codigo(p))
    b.linea(f"{p['version']} {_estado(p)}", _color_codigo(p), "negrita")
    b.headers(p["headers_respuesta"])
    b.json(p["body_respuesta"], _color_codigo(p))


def _estado(p):
    return f"{p['codigo']} {p['frase']}"


def _color_codigo(p):
    return "verde" if p["codigo"] < 300 else "amarillo" if p["codigo"] < 500 else "rojo"


def _valor(v):
    return f"'{v}'" if isinstance(v, str) else "NULL" if v is None else str(v)
