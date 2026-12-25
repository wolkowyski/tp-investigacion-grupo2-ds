"""
Los endpoints de la API: validan el pedido, llaman a la función del caso y
traducen el resultado a un código de estado.

No hay lógica nueva: cada endpoint corre la MISMA función que se ve paso a paso
en la terminal (A = sin el concepto, B = con el concepto).

    Caso 1   A  POST /reservas/sin-idempotencia                crear_reserva_sin_idempotencia()
             B  POST /reservas  + header Idempotency-Key       reservar()
    Caso 2   A  POST /pagos/sin-deduplicacion                  procesar_sin_deduplicacion()
             B  POST /pagos                                    procesar_con_deduplicacion()
    Caso 3   A  POST /conductores/{id}/acreditar/sin-control   acreditar_ganancia()
             B  POST /conductores/{id}/acreditar               acreditar_ganancia_atomica()
    Caso 4   A  POST /asignaciones/sin-control                 asignar_sin_control()
             B  POST /asignaciones                             asignar_con_bloqueo_optimista()
    Caso 5      POST /reservas  + header Idempotency-Key       reservar()

    Consultas:  GET /conductores, GET /conductores/{id}, GET /reservas, GET /reservas/{id}
    POST /reset                                                deja la base como al principio
"""
import os
import re
from typing import NamedTuple

from casos.caso1_idempotencia import crear_reserva_sin_idempotencia
from casos.caso2_deduplicacion import procesar_con_deduplicacion, procesar_sin_deduplicacion
from casos.caso3_condicion_carrera import acreditar_ganancia, acreditar_ganancia_atomica
from casos.caso4_control_concurrencia import asignar_con_bloqueo_optimista, asignar_sin_control
from casos.caso5_todo_junto import reservar
from infraestructura.db import fila, filas, reiniciar
from infraestructura.planificador import completar
from web import registro

NUMERO_MAXIMO = 1_000_000_000   # lejos del límite de SQLite, que pasado de 2^63 guarda decimales


class Pedido(NamedTuple):
    id: int | None   # el {id} de la ruta, si tiene
    body: dict
    clave: str | None   # el header Idempotency-Key


class Respuesta(NamedTuple):
    codigo: int
    body: dict | list
    headers: tuple = ()


class ErrorHTTP(Exception):
    def __init__(self, codigo, mensaje, headers=()):
        super().__init__(mensaje)
        self.codigo = codigo
        self.headers = headers


def ejecutar(pedido):
    """Corre la función de un caso hasta el final, sin pausas, como en un servidor real.
    Cada texto de un `yield` se anota en el registro: son los mismos pasos que en main.py."""
    registro.anotar("funcion", pedido.__name__, os.path.basename(pedido.gi_code.co_filename))
    return completar(pedido, lambda paso: registro.anotar("paso", paso))


# --------------------------------------------------------------------------
# Validación
# --------------------------------------------------------------------------

def _texto(body, campo):
    valor = body.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorHTTP(400, f"falta '{campo}' (texto)")
    return valor.strip()


def _entero(body, campo):
    valor = body.get(campo)
    if type(valor) is not int or not 0 < valor <= NUMERO_MAXIMO:   # isinstance dejaría pasar true, que en Python es un int
        raise ErrorHTTP(400, f"falta '{campo}' (número entero de 1 a {NUMERO_MAXIMO})")
    return valor


def _conductor(body):
    return _conductor_existente(_entero(body, "conductor_id"))


def _conductor_existente(conductor_id):
    if not fila("SELECT id FROM conductores WHERE id = ?", conductor_id):
        raise ErrorHTTP(404, f"no existe el conductor {conductor_id}")
    return conductor_id


# --------------------------------------------------------------------------
# Los endpoints
# --------------------------------------------------------------------------

def _asignar_con(funcion):
    """Los POST que piden un conductor para un pasajero: solo cambia la función del caso."""
    def endpoint(pedido):
        r = ejecutar(funcion(_texto(pedido.body, "pasajero"), _conductor(pedido.body)))
        return Respuesta(r["codigo"], r)
    return endpoint


def _pagar_con(funcion):
    """Duplicado o no, responde 200: es el ACK, para que el emisor no reintente más."""
    def endpoint(pedido):
        mensaje = {"id": _texto(pedido.body, "id_mensaje"), "monto": _entero(pedido.body, "monto"),
                   "conductor_id": _conductor(pedido.body)}
        return Respuesta(200, ejecutar(funcion(mensaje)))
    return endpoint


def _acreditar_con(funcion):
    def endpoint(pedido):
        conductor_id, monto = _conductor_existente(pedido.id), _entero(pedido.body, "monto")
        saldo = ejecutar(funcion(conductor_id, monto))
        return Respuesta(200, {"conductor_id": conductor_id, "acreditado": monto, "saldo": saldo})
    return endpoint


def post_reservas(pedido):
    if not pedido.clave:
        raise ErrorHTTP(400, "falta el header Idempotency-Key")
    r = ejecutar(reservar(pedido.clave, _texto(pedido.body, "pasajero"), _conductor(pedido.body)))
    headers = [("Idempotency-Key", pedido.clave)]
    if r.get("repetida"):
        headers.append(("Idempotent-Replayed", "true"))   # mismo nombre que usa Stripe
    return Respuesta(r["codigo"], r, tuple(headers))


def post_reset(_):
    reiniciar()
    return Respuesta(200, {"mensaje": "base reiniciada: Carlos (id 1) y Diana (id 2) disponibles, saldo $10000"})


def get_inicio(_):
    return Respuesta(200, {"endpoints": {
        "Caso 1": ["POST /reservas/sin-idempotencia", "POST /reservas  (header Idempotency-Key)"],
        "Caso 2": ["POST /pagos/sin-deduplicacion", "POST /pagos"],
        "Caso 3": ["POST /conductores/{id}/acreditar/sin-control", "POST /conductores/{id}/acreditar"],
        "Caso 4": ["POST /asignaciones/sin-control", "POST /asignaciones"],
        "Caso 5": ["POST /reservas  (header Idempotency-Key)"],
        "Consultas": ["GET /conductores", "GET /conductores/{id}", "GET /reservas", "GET /reservas/{id}"],
        "Reiniciar": ["POST /reset"],
    }})


def _listar(consulta):
    return lambda _: Respuesta(200, filas(consulta))


def _ver_uno(consulta, nombre):
    def endpoint(pedido):
        encontrado = fila(f"{consulta} WHERE id = ?", pedido.id)
        if not encontrado:
            raise ErrorHTTP(404, f"no existe {nombre} {pedido.id}")
        return Respuesta(200, encontrado)
    return endpoint


CONDUCTORES = "SELECT id, nombre, disponible, version, saldo FROM conductores"
RESERVAS = "SELECT id, pasajero, conductor_id FROM reservas"

RUTAS = [(metodo, re.compile(ruta.replace("{id}", r"(\d{1,18})")), endpoint) for metodo, ruta, endpoint in [
    ("GET", "/", get_inicio),
    ("GET", "/conductores", _listar(CONDUCTORES)),
    ("GET", "/conductores/{id}", _ver_uno(CONDUCTORES, "el conductor")),
    ("GET", "/reservas", _listar(RESERVAS)),
    ("GET", "/reservas/{id}", _ver_uno(RESERVAS, "la reserva")),
    ("POST", "/reservas/sin-idempotencia", _asignar_con(crear_reserva_sin_idempotencia)),
    ("POST", "/reservas", post_reservas),
    ("POST", "/pagos/sin-deduplicacion", _pagar_con(procesar_sin_deduplicacion)),
    ("POST", "/pagos", _pagar_con(procesar_con_deduplicacion)),
    ("POST", "/conductores/{id}/acreditar/sin-control", _acreditar_con(acreditar_ganancia)),
    ("POST", "/conductores/{id}/acreditar", _acreditar_con(acreditar_ganancia_atomica)),
    ("POST", "/asignaciones/sin-control", _asignar_con(asignar_sin_control)),
    ("POST", "/asignaciones", _asignar_con(asignar_con_bloqueo_optimista)),
    ("POST", "/reset", post_reset),
]]


def resolver(metodo, ruta):
    """El endpoint que atiende el pedido y el id que trae la ruta (o None)."""
    otros = []
    for m, patron, endpoint in RUTAS:
        coincide = patron.fullmatch(ruta)
        if coincide and m == metodo:
            return endpoint, int(coincide[1]) if coincide.groups() else None
        if coincide:
            otros.append(m)
    if otros:
        raise ErrorHTTP(405, f"{ruta} solo acepta {' y '.join(otros)}", (("Allow", ", ".join(otros)),))
    raise ErrorHTTP(404, f"no existe {ruta}")
