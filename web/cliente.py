"""
Cliente HTTP mínimo (biblioteca estándar) para pegarle a la API desde Python:
lo usan main.py, la comprobación con hilos por HTTP (prueba_http.py) y las pruebas.

Hace lo mismo que Postman: arma el pedido (método, ruta, headers, body JSON)
y devuelve (código de estado, body, headers).
"""
import json
import urllib.error
import urllib.request
from functools import partial

from infraestructura.planificador import a_la_vez


def pedir(url, metodo, ruta, body=None, clave=None, carga=False):
    datos = json.dumps(body).encode("utf-8") if body is not None else None
    pedido = urllib.request.Request(url + ruta, data=datos, method=metodo)
    pedido.add_header("Content-Type", "application/json")
    if clave:
        pedido.add_header("Idempotency-Key", clave)
    if carga:
        # Avisa que es parte de la prueba con hilos: la API lo registra en una sola línea.
        pedido.add_header("X-Prueba-Carga", "1")
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            return r.status, json.load(r), dict(r.headers)
    except urllib.error.HTTPError as e:   # 4xx y 5xx llegan como excepción en urllib
        with e:   # la excepción trae la respuesta abierta: hay que cerrarla también
            return e.code, json.load(e), dict(e.headers)


def en_paralelo(url, pedidos):
    """pedidos: lista de (metodo, ruta, body, clave). Todos arrancan juntos, cada uno en su hilo."""
    return a_la_vez([partial(pedir, url, *p, carga=True) for p in pedidos])


def api_activa(url):
    """Si en esa dirección responde la API de la demo (y no otro programa que use el mismo puerto)."""
    try:
        with urllib.request.urlopen(url + "/estado", timeout=0.6) as r:   # /estado no se registra en la API
            return "tablas" in json.load(r)
    except (OSError, ValueError):   # nadie escucha, responde un error o lo que devuelve no es JSON
        return False
