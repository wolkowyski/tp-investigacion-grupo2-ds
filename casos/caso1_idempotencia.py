"""
CASO 1 · IDEMPOTENCIA (Tema 9)

Pregunta guía: ¿cómo evitar efectos duplicados cuando un cliente REINTENTA una operación?

Escenario: la app de Ana manda "crear reserva", la respuesta tarda, la app no sabe
si llegó y reintenta. Al servidor le llegan 2 pedidos iguales casi al mismo tiempo.

Cada función representa el endpoint POST /reservas. Cada `yield` es un paso.
"""
import json
import sqlite3
import time
from contextlib import closing

from infraestructura.db import conectar

ESPERAS_MAXIMAS = 500   # unos 5 segundos: si el primer pedido se cayó, sus reintentos no esperan para siempre


def insertar_reserva(pasajero, conductor_id):
    with closing(conectar()) as con:
        cur = con.execute(
            "INSERT INTO reservas (pasajero, conductor_id) "
            "VALUES (?, ?)", (pasajero, conductor_id))
        yield f"INSERT en reservas: crea la reserva #{cur.lastrowid}"

        return {"codigo": 201, "reserva_id": cur.lastrowid}


def crear_reserva_sin_idempotencia(pasajero, conductor_id):
    yield f"recibe POST /reservas ({pasajero})"
    return (yield from insertar_reserva(pasajero, conductor_id))


def crear_reserva_con_idempotencia(clave, pasajero, conductor_id):
    yield f"recibe POST /reservas con Idempotency-Key: {clave}"
    return (yield from con_idempotencia(
        clave, {"pasajero": pasajero, "conductor_id": conductor_id},
        insertar_reserva(pasajero, conductor_id)))


def con_idempotencia(clave, datos, operacion):
    """Hace la operación UNA vez por clave. Los reintentos reciben la respuesta guardada.
    La usa también el caso 5, con otra operación."""
    datos = json.dumps(datos)
    with closing(conectar()) as con:
        # 1) Guardar la clave. Es PRIMARY KEY: entra UNO solo,
        #    aunque lleguen varios pedidos a la vez.
        try:
            con.execute("INSERT INTO idempotencia (clave, datos) "
                        "VALUES (?, ?)", (clave, datos))
        except sqlite3.IntegrityError:
            yield "la clave YA EXISTE: es un reintento"
            return (yield from _respuesta_del_primero(con, clave, datos))
        yield "guarda la clave: es la primera vez que la ve"

        # 2) Es el primero: hacer la operación de verdad
        respuesta = yield from operacion

        # 3) Guardar la respuesta junto a la clave, para los reintentos
        con.execute("UPDATE idempotencia SET respuesta = ? "
                    "WHERE clave = ?", (json.dumps(respuesta), clave))
        yield f"guarda la respuesta ({respuesta['codigo']}) junto a la clave"

        return respuesta


def _respuesta_del_primero(con, clave, datos):
    for _ in range(ESPERAS_MAXIMAS):
        fila = con.execute(
            "SELECT datos, respuesta FROM idempotencia "
            "WHERE clave = ?", (clave,)).fetchone()
        if fila["datos"] != datos:
            yield "pero los datos son OTROS: se rechaza"
            return {"codigo": 422, "error": "datos distintos"}
        if fila["respuesta"]:
            yield "devuelve la MISMA respuesta del primero"
            return {**json.loads(fila["respuesta"]), "repetida": True}
        yield "el primer pedido todavía no terminó: espera"
        time.sleep(0.01)
    return {"codigo": 409, "error": "el primer pedido sigue sin terminar"}
