"""Guion del caso 2. La lógica está en casos/caso2_deduplicacion.py."""
from casos.caso2_deduplicacion import procesar_con_deduplicacion, procesar_sin_deduplicacion
from consola.guion import paso_a_paso, ver_tabla
from consola.pantalla import bien, codigo, mal, nota, parrafo, pausa, seccion, titulo
from infraestructura.db import reiniciar, saldo
from infraestructura.planificador import con_hilos

MENSAJE = {"id": "msg-V17", "conductor_id": 1, "monto": 1500}

COLA, ENTREGA_1, ENTREGA_2 = "Cola de mensajes", "Pagos · entrega 1", "Pagos · entrega 2"
ORDEN = [COLA] + [ENTREGA_1] * 3 + [COLA] * 2 + [ENTREGA_2] * 3 + [COLA]
COLORES = ["gris", "azul", "violeta"]


def cola_que_reentrega(id_mensaje):
    """La cola de mensajes (no es parte de nuestra solución: así se comporta la infraestructura)."""
    yield f"entrega {id_mensaje} a Pagos y espera la confirmación (ACK)"
    yield "✘ el ACK nunca llega: se perdió en la red"
    yield f"no sabe si se procesó → VUELVE a entregar {id_mensaje}"
    return {"ack": "✔ ahora sí recibe el ACK"}


def _entregar_dos_veces(procesar):
    paso_a_paso({COLA: cola_que_reentrega(MENSAJE["id"]), ENTREGA_1: procesar(MENSAJE), ENTREGA_2: procesar(MENSAJE)},
                COLORES, orden=ORDEN, formato=lambda r: r["ack"])
    ver_tabla("conductores", "nombre", "saldo", donde="WHERE id = 1")
    ver_tabla("pagos", "id", "mensaje_id", "monto")


def demo():
    reiniciar()
    titulo("CASO 2 · DEDUPLICACIÓN  ·  Tema 9", "azul")
    parrafo("Pregunta guía: ¿cómo evitar efectos de negocio duplicados cuando un MENSAJE se entrega más de una vez?", "azul")
    parrafo("Entre módulos se usan colas de mensajes, que garantizan entrega “al menos una vez”: "
            "un mensaje puede llegar repetido. Deduplicar es reconocer que un mensaje ya se procesó "
            "(por su id) y descartarlo.")
    parrafo("Escenario: termina un viaje y el módulo de Viajes publica ViajeFinalizado (id msg-V17). "
            "El módulo de Pagos lo consume y le acredita $1500 a Carlos, que tiene $10000.")
    pausa("Enter para ver el caso SIN deduplicación")

    seccion("A)  SIN deduplicación", "rojo")
    _entregar_dos_veces(procesar_sin_deduplicacion)
    mal(f"Carlos cobró DOS veces: saldo ${saldo()} en vez de $11500.")
    print()
    pausa("Enter para ver el caso CON deduplicación")

    reiniciar()
    seccion("B)  CON deduplicación (id de mensaje procesado)", "verde")
    parrafo("Pagos guarda el id de cada mensaje que procesa en una tabla donde es PRIMARY KEY, "
            "en la MISMA transacción que el pago. Si el mensaje vuelve, el INSERT falla y se descarta.")
    codigo(["BEGIN",
            "INSERT INTO mensajes_procesados (id_mensaje) VALUES ('msg-V17')   -- PRIMARY KEY",
            "UPDATE conductores SET saldo = saldo + 1500 WHERE id = 1",
            "COMMIT"])
    _entregar_dos_veces(procesar_con_deduplicacion)
    ver_tabla("mensajes_procesados", "id_mensaje")
    bien("Carlos cobró UNA vez ($11500). La segunda entrega se reconoció y se descartó.")
    nota("¿Por qué en la misma transacción? Si se pagara y se cayera antes de registrar el id, "
         "la reentrega volvería a pagar. Juntos, o se hacen los dos o ninguno.")
    print()
    pausa("Enter: comprobación con hilos reales (sin pausas)")

    seccion("Comprobación con hilos reales: el mismo mensaje entregado 10 veces a la vez", "cian")
    reiniciar()
    con_hilos([procesar_sin_deduplicacion(MENSAJE) for _ in range(10)])
    mal(f"Sin deduplicación: saldo ${saldo()} (se pagó {(saldo() - 10000) // 1500} veces).")
    reiniciar()
    con_hilos([procesar_con_deduplicacion(MENSAJE) for _ in range(10)])
    bien(f"Con deduplicación: saldo ${saldo()} (se pagó 1 vez).")
    print()
    nota("Diferencia con el caso 1: la idempotencia la pide el CLIENTE con una clave en la API; "
         "la deduplicación la hace el CONSUMIDOR de mensajes con el id de cada mensaje. "
         "Las dos usan la misma idea: una PRIMARY KEY que solo deja pasar al primero.")
