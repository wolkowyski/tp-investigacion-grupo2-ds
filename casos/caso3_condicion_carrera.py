"""
CASO 3 · CONDICIÓN DE CARRERA (Tema 10)

Pregunta guía (1ra parte): ¿cómo se producen las condiciones de carrera al
modificar un recurso compartido?

Escenario: Carlos tiene $10000 y termina dos viajes casi al mismo tiempo:
uno de $1500 y otro de $2000. Cada acreditación hace LEER → CALCULAR → ESCRIBIR.
El saldo correcto al final es $13500.
"""
from contextlib import closing

from infraestructura.db import conectar, saldo_de


def acreditar_ganancia(conductor_id, monto):
    with closing(conectar()) as con:
        nombre, saldo = con.execute("SELECT nombre, saldo FROM conductores "
                                    "WHERE id = ?", (conductor_id,)).fetchone()
        yield f"LEE el saldo de {nombre}: ${saldo}"

        nuevo = saldo + monto
        yield f"CALCULA ${saldo} + ${monto} = ${nuevo}"

        con.execute("UPDATE conductores SET saldo = ? WHERE id = ?",
                    (nuevo, conductor_id))
        yield f"ESCRIBE saldo = ${nuevo}"

        return nuevo


def acreditar_ganancia_atomica(conductor_id, monto):
    """Versión corregida: la base lee y escribe en UNA sola operación."""
    with closing(conectar()) as con:
        con.execute("UPDATE conductores SET saldo = saldo + ? "
                    "WHERE id = ?", (monto, conductor_id))
        yield f"UPDATE saldo = saldo + {monto} (en un solo paso)"
        return saldo_de(con, conductor_id)
