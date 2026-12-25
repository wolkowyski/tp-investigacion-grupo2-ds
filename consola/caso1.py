"""Guion del caso 1. La lógica está en casos/caso1_idempotencia.py."""
from casos.caso1_idempotencia import crear_reserva_con_idempotencia, crear_reserva_sin_idempotencia
from consola.guion import clave_nueva, formato_respuesta, paso_a_paso, ver_tabla
from consola.pantalla import bien, codigo, mal, nota, parrafo, pausa, seccion, titulo
from infraestructura.db import reiniciar, total_reservas
from infraestructura.planificador import con_hilos

COLORES = ["azul", "cian"]


def demo():
    reiniciar()
    titulo("CASO 1 · IDEMPOTENCIA  ·  Tema 9", "azul")
    parrafo("Pregunta guía: ¿cómo evitar efectos de negocio duplicados cuando un cliente REINTENTA una operación?", "azul")
    parrafo("Una operación es idempotente si hacerla 1 vez o N veces deja el sistema en el mismo estado. "
            "GET, PUT y DELETE lo son. POST no: cada POST crea algo nuevo.")
    parrafo("Escenario: la app de Ana manda “crear reserva”. La respuesta tarda, la app no sabe si llegó "
            "y REINTENTA. Al servidor le llegan 2 pedidos iguales casi al mismo tiempo.")
    pausa("Enter para ver el caso SIN idempotencia")

    seccion("A)  SIN idempotencia", "rojo")
    parrafo("El servidor no tiene forma de saber que los 2 pedidos son el mismo: cada uno crea una reserva.")
    paso_a_paso({f"Ana · intento {i}": crear_reserva_sin_idempotencia("Ana", 1) for i in (1, 2)},
                COLORES, formato=formato_respuesta)
    ver_tabla("reservas", "id", "pasajero", "conductor_id")
    mal(f"Ana quería UN viaje y quedó con {total_reservas()} reservas.")
    print()
    pausa("Enter para ver el caso CON idempotencia")

    reiniciar()
    clave = clave_nueva("ana")
    seccion("B)  CON idempotencia (Idempotency-Key)", "verde")
    parrafo(f"La app genera UNA clave por intención ({clave}) y la manda IGUAL en cada reintento. "
            "El servidor la guarda en la tabla idempotencia, donde la clave es PRIMARY KEY: "
            "solo el primer pedido la puede insertar. Los demás saben que son reintentos.")
    codigo(["INSERT INTO idempotencia (clave, datos) VALUES (?, ?)   -- clave = PRIMARY KEY"])
    paso_a_paso({f"Ana · intento {i}": crear_reserva_con_idempotencia(clave, "Ana", 1) for i in (1, 2)},
                COLORES, formato=formato_respuesta)
    ver_tabla("reservas", "id", "pasajero", "conductor_id")
    ver_tabla("idempotencia", "clave", "respuesta")
    bien("Una sola reserva, y los 2 intentos recibieron la MISMA respuesta.")
    print()
    pausa("Enter: ¿y si alguien reutiliza la clave con OTROS datos?")

    seccion("¿Y si la clave se reutiliza con otros datos?", "amarillo")
    parrafo("Ana manda la misma clave, pero ahora pide a Diana. Si le devolviéramos la reserva vieja, "
            "creería que reservó a Diana cuando en realidad tiene a Carlos.")
    paso_a_paso({"Ana · misma clave, otro conductor": crear_reserva_con_idempotencia(clave, "Ana", 2)},
                ["amarillo"], formato=formato_respuesta)
    bien("Se rechaza: esa clave ya pertenece a otra intención. Para un pedido nuevo, clave nueva.")
    print()
    pausa("Enter: comprobación con hilos reales (sin pausas)")

    seccion("Comprobación con hilos reales: 30 reintentos simultáneos", "cian")
    parrafo("Ahora sin pausas ni orden elegido: 30 hilos mandan la misma reserva a la vez.")
    reiniciar()
    con_hilos([crear_reserva_sin_idempotencia("Ana", 1) for _ in range(30)])
    mal(f"Sin idempotencia: {total_reservas()} reservas.")
    reiniciar()
    respuestas = con_hilos([crear_reserva_con_idempotencia("ana-real", "Ana", 1) for _ in range(30)])
    distintas = len({r["reserva_id"] for r in respuestas})
    bien(f"Con idempotencia: {total_reservas()} reserva; las 30 respuestas apuntan a {distintas} sola reserva.")
    print()
    nota("Idempotencia: la misma intención (misma clave) produce un solo efecto, aunque llegue muchas veces.")
