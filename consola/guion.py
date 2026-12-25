"""
Lo que comparten los guiones de los cinco casos: correr los pedidos paso a paso
en pantalla, mostrar una tabla de la base y escribir la respuesta de un pedido.
"""
import random
import string

from consola.pantalla import LineaDeTiempo, pausa, tabla
from infraestructura.db import filas
from infraestructura.planificador import intercalar


def paso_a_paso(pedidos, colores, orden=(), formato=str, pausar=True):
    """intercalar(), pero con un Enter antes de cada paso y la línea de tiempo en pantalla."""
    linea = LineaDeTiempo(list(pedidos), colores)
    linea.encabezado()
    respuestas = intercalar(
        pedidos,
        orden,
        antes=(lambda n, nombre: pausa(f"Enter → paso {n}: avanza «{nombre}»")) if pausar else None,
        despues=lambda n, nombre, texto, final: linea.paso(n, nombre, f"→ {formato(texto)}" if final else texto, final),
    )
    print()
    return respuestas


def formato_respuesta(r):
    detalle = f"reserva #{r['reserva_id']}" if r["codigo"] == 201 else r["error"]
    return f"responde {r['codigo']} · {detalle}" + ("  (repetida)" if r.get("repetida") else "")


def ver_tabla(nombre, *columnas, donde=""):
    """Muestra una tabla de la base tal como está ahora."""
    tabla(f"tabla {nombre}", filas(f"SELECT {', '.join(columnas)} FROM {nombre} {donde}"), columnas)


def clave_nueva(prefijo):
    """Una Idempotency-Key como la que generaría la app del pasajero."""
    return f"{prefijo}-" + "".join(random.choices(string.ascii_lowercase + string.digits, k=4))


def coherentes(pasajeros, codigos):
    """Cuántos pasajeros recibieron siempre el mismo código en todos sus intentos."""
    por_pasajero = {}
    for pasajero, codigo in zip(pasajeros, codigos, strict=True):
        por_pasajero.setdefault(pasajero, set()).add(codigo)
    return sum(len(c) == 1 for c in por_pasajero.values())
