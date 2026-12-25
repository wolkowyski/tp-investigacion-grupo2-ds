"""
CASO 4 · CONTROL DE CONCURRENCIA (Tema 10)

Pregunta guía (2da parte): ¿qué mecanismos garantizan una actualización consistente?

Escenario: Ana y Beto piden al mismo conductor, Carlos, al mismo tiempo.
Cada pedido hace "verificar y después actuar": lee si Carlos está disponible,
calcula la tarifa y recién después lo asigna.
"""
from contextlib import closing

from infraestructura.db import conectar


def asignar_sin_control(pasajero, conductor_id):
    with closing(conectar()) as con:
        c = con.execute("SELECT nombre, disponible FROM conductores "
                        "WHERE id = ?", (conductor_id,)).fetchone()
        disp = "sí" if c["disponible"] else "no"
        yield f"LEE a {c['nombre']}: disponible = {disp}"   # 1) verificar
        if not c["disponible"]:
            return {"codigo": 409, "error": "no disponible"}

        yield "calcula la tarifa…"  # otro pedido puede leer lo mismo

        con.execute("BEGIN IMMEDIATE")                           # 2) actuar
        con.execute("UPDATE conductores SET disponible = 0 "
                    "WHERE id = ?", (conductor_id,))
        cur = con.execute(
            "INSERT INTO reservas (pasajero, conductor_id) "
            "VALUES (?, ?)", (pasajero, conductor_id))
        con.execute("COMMIT")
        yield f"ASIGNA sin volver a verificar → reserva #{cur.lastrowid}"

        return {"codigo": 201, "reserva_id": cur.lastrowid}


def asignar_con_bloqueo_optimista(pasajero, conductor_id):
    with closing(conectar()) as con:
        c = con.execute("SELECT nombre, disponible, version FROM conductores "
                        "WHERE id = ?", (conductor_id,)).fetchone()
        disp, v = ("sí" if c["disponible"] else "no"), c["version"]
        yield f"LEE a {c['nombre']}: disponible = {disp}, versión = {v}"
        if not c["disponible"]:
            return {"codigo": 409, "error": "no disponible"}

        yield "calcula la tarifa…"

        con.execute("BEGIN IMMEDIATE")
        # Solo actualiza si la versión SIGUE siendo la que leyó
        cur = con.execute(
            "UPDATE conductores "
            "SET disponible = 0, version = version + 1 "
            "WHERE id = ? AND version = ?", (conductor_id, v))
        if cur.rowcount == 0:
            con.execute("ROLLBACK")
            yield f"UPDATE … version = {v}: 0 filas, otro ganó antes"
            return {"codigo": 409, "error": "conflicto"}

        cur = con.execute(
            "INSERT INTO reservas (pasajero, conductor_id) "
            "VALUES (?, ?)", (pasajero, conductor_id))
        con.execute("COMMIT")
        yield f"UPDATE … version = {v}: 1 fila → reserva #{cur.lastrowid}"

        return {"codigo": 201, "reserva_id": cur.lastrowid}
