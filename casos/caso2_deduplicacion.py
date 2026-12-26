"""
CASO 2 · DEDUPLICACIÓN (Tema 9)

Pregunta guía: ¿cómo evitar efectos duplicados cuando un MENSAJE se entrega más de una vez?

Escenario: al terminar un viaje, el módulo de Viajes publica el mensaje
"ViajeFinalizado" (id msg-V17). El módulo de Pagos lo consume y le acredita
$1500 a Carlos. La cola garantiza entrega "al menos una vez": si Pagos procesa
el mensaje pero la confirmación (ACK) se pierde, la cola lo vuelve a entregar.
"""
import sqlite3
from contextlib import closing

from infraestructura.db import conectar, nombre_de, saldo_de


def _pagar(con, mensaje):
    con.execute("UPDATE conductores SET saldo = saldo + ? "
                "WHERE id = ?", (mensaje["monto"], mensaje["conductor_id"]))
    con.execute("INSERT INTO pagos (mensaje_id, conductor_id, monto) "
                "VALUES (?, ?, ?)", (mensaje["id"], mensaje["conductor_id"], mensaje["monto"]))


def procesar_sin_deduplicacion(mensaje):
    with closing(conectar()) as con:
        nombre = nombre_de(con, mensaje["conductor_id"])
        yield f"recibe {mensaje['id']}: acreditar ${mensaje['monto']} a {nombre}"

        con.execute("BEGIN IMMEDIATE")
        _pagar(con, mensaje)
        con.execute("COMMIT")
        saldo = saldo_de(con, mensaje["conductor_id"])
        yield f"acredita ${mensaje['monto']} → saldo de {nombre}: ${saldo}"

        return {"ack": "envía ACK", "duplicado": False, "saldo": saldo}


def procesar_con_deduplicacion(mensaje):
    with closing(conectar()) as con:
        nombre = nombre_de(con, mensaje["conductor_id"])
        yield f"recibe {mensaje['id']}: acreditar ${mensaje['monto']} a {nombre}"

        con.execute("BEGIN IMMEDIATE")
        # 1) Registrar el id. Es PRIMARY KEY: si ya se procesó, falla
        try:
            con.execute("INSERT INTO mensajes_procesados (id_mensaje) "
                        "VALUES (?)", (mensaje["id"],))
        except sqlite3.IntegrityError:
            con.execute("ROLLBACK")
            yield f"{mensaje['id']} YA FUE PROCESADO: se descarta, no se paga"
            return {"ack": "envía ACK (duplicado descartado)", "duplicado": True,
                    "saldo": saldo_de(con, mensaje["conductor_id"])}

        # 2) Recién ahí se paga, en la MISMA transacción
        _pagar(con, mensaje)
        con.execute("COMMIT")
        saldo = saldo_de(con, mensaje["conductor_id"])
        yield f"registra {mensaje['id']} y acredita ${mensaje['monto']} → saldo de {nombre}: ${saldo}"

        return {"ack": "envía ACK", "duplicado": False, "saldo": saldo}
