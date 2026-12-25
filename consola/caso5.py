"""Guion del caso 5. La lógica está en casos/caso5_todo_junto.py."""
from casos.caso4_control_concurrencia import asignar_sin_control
from casos.caso5_todo_junto import reservar
from consola.guion import clave_nueva, coherentes, formato_respuesta, paso_a_paso, ver_tabla
from consola.pantalla import bien, codigo, mal, nota, parrafo, pausa, seccion, titulo
from infraestructura.db import reiniciar, total_reservas
from infraestructura.planificador import con_hilos

A1, A2, B1, B2 = "Ana · intento 1", "Ana · intento 2", "Beto · intento 1", "Beto · intento 2"
COLORES = ["cian", "azul", "amarillo", "naranja"]


def demo():
    reiniciar()
    titulo("CASO 5 · TODO JUNTO  ·  Tema 9 + Tema 10", "verde")
    parrafo("Ana y Beto piden a Carlos al mismo tiempo, y la app de cada uno REINTENTA: "
            "llegan 4 pedidos (2 de Ana y 2 de Beto) casi a la vez.")
    parrafo("Hay dos problemas mezclados: reintentos de la MISMA intención (tema 9) "
            "e intenciones DISTINTAS que compiten por Carlos (tema 10).")
    pausa("Enter para ver qué pasa SIN ningún mecanismo")

    seccion("A)  SIN ningún mecanismo", "rojo")
    parrafo("Se ejecuta de una vez (sin pausas), intercalando los 4 pedidos:")
    paso_a_paso({A1: asignar_sin_control("Ana", 1), A2: asignar_sin_control("Ana", 1),
                 B1: asignar_sin_control("Beto", 1), B2: asignar_sin_control("Beto", 1)},
                COLORES, formato=formato_respuesta, pausar=False)
    ver_tabla("reservas", "id", "pasajero", "conductor_id")
    mal(f"Carlos quedó con {total_reservas()} reservas: duplicados Y doble asignación.")
    print()
    pausa("Enter para ver el caso CON los dos mecanismos")

    reiniciar()
    clave_ana, clave_beto = clave_nueva("ana"), clave_nueva("beto")
    seccion("B)  CON idempotencia + bloqueo optimista", "verde")
    parrafo(f"Primero compiten los pedidos originales de Ana y Beto; después llegan los reintentos. "
            f"Ana usa la clave {clave_ana} en sus 2 intentos y Beto, {clave_beto}. "
            "La función reservar() pone la asignación con bloqueo optimista del caso 4 "
            "adentro de la idempotencia del caso 1:")
    codigo(["con_idempotencia(clave, datos,",
            "    asignar_con_bloqueo_optimista(pasajero, conductor_id))"])
    # Primero compiten los pedidos originales; los reintentos llegan después
    # (la app reintenta porque la respuesta no le llegó a tiempo).
    paso_a_paso({A1: reservar(clave_ana, "Ana", 1), A2: reservar(clave_ana, "Ana", 1),
                 B1: reservar(clave_beto, "Beto", 1), B2: reservar(clave_beto, "Beto", 1)},
                COLORES, orden=[A1, B1] * 7 + [A2, B2] * 4, formato=formato_respuesta)
    ver_tabla("reservas", "id", "pasajero", "conductor_id")
    ver_tabla("idempotencia", "clave", "respuesta")
    bien("1 sola reserva. Ana recibió 201 en sus 2 intentos; Beto, 409 en sus 2 intentos.")
    nota("La idempotencia agrupó los reintentos de cada uno (misma respuesta) y el bloqueo optimista "
         "decidió quién se queda con Carlos. Fijate que el 409 también se guarda: el reintento de quien "
         "perdió recibe el mismo 409, no un resultado distinto.")
    print()
    pausa("Enter: comprobación con hilos reales (sin pausas)")

    seccion("Comprobación con hilos reales: 5 pasajeros × 3 reintentos, todos a la vez", "cian")
    pasajeros = [f"P{i}" for i in range(5) for _ in range(3)]
    reiniciar()
    con_hilos([asignar_sin_control(p, 1) for p in pasajeros])
    mal(f"Sin mecanismos: Carlos quedó con {total_reservas()} reservas.")
    reiniciar()
    respuestas = con_hilos([reservar(f"{p}-viaje", p, 1) for p in pasajeros])
    iguales = coherentes(pasajeros, [r["codigo"] for r in respuestas])
    bien(f"Con los dos: {total_reservas()} reserva, y {iguales} de 5 pasajeros recibieron siempre "
         "la misma respuesta en sus 3 intentos.")
    print()
    nota("Idempotencia: la misma intención, un solo efecto. Control de concurrencia: intenciones distintas, sin pisarse.")
