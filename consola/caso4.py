"""Guion del caso 4. La lógica está en casos/caso4_control_concurrencia.py."""
from casos.caso4_control_concurrencia import asignar_con_bloqueo_optimista, asignar_sin_control
from consola.guion import formato_respuesta, paso_a_paso, ver_tabla
from consola.pantalla import bien, codigo, mal, nota, parrafo, pausa, seccion, titulo
from infraestructura.db import reiniciar, total_reservas
from infraestructura.planificador import con_hilos

ANA, BETO = "Pedido de Ana", "Pedido de Beto"
COLORES = ["cian", "amarillo"]


def _los_dos_piden_a_carlos(asignar):
    paso_a_paso({ANA: asignar("Ana", 1), BETO: asignar("Beto", 1)}, COLORES,
                orden=[ANA, BETO] * 4, formato=formato_respuesta)
    ver_tabla("conductores", "id", "nombre", "disponible", "version")
    ver_tabla("reservas", "id", "pasajero", "conductor_id")


def demo():
    reiniciar()
    titulo("CASO 4 · CONTROL DE CONCURRENCIA  ·  Tema 10", "naranja")
    parrafo("Pregunta guía: ¿qué mecanismos garantizan una actualización consistente de un recurso compartido?", "naranja")
    parrafo("Mecanismos: transacciones, bloqueo pesimista (SELECT … FOR UPDATE: bloquea antes de leer), "
            "bloqueo optimista (una columna version: solo se escribe si nadie la cambió) y restricciones UNIQUE. "
            "Acá usamos BLOQUEO OPTIMISTA.")
    parrafo("Escenario: Ana y Beto piden a Carlos al mismo tiempo. Cada pedido hace “verificar y después actuar”: "
            "lee si Carlos está disponible, calcula la tarifa y recién después lo asigna.")
    pausa("Enter para ver el caso SIN control de concurrencia")

    seccion("A)  SIN control de concurrencia", "rojo")
    parrafo("Los dos verifican antes de que el otro actúe, y al actuar nadie vuelve a verificar.")
    _los_dos_piden_a_carlos(asignar_sin_control)
    mal(f"DOBLE ASIGNACIÓN: Carlos quedó con {total_reservas()} reservas.")
    print()
    pausa("Enter para ver el caso CON control de concurrencia")

    reiniciar()
    seccion("B)  CON control de concurrencia: bloqueo optimista", "verde")
    parrafo("La tabla conductores tiene una columna version. Al escribir se pide: “actualizá solo si la versión "
            "sigue siendo la que leí”, y se incrementa. El que escribe segundo ya no la encuentra.")
    codigo(["UPDATE conductores SET disponible = 0, version = version + 1",
            "WHERE id = ? AND version = ?        -- la versión que se leyó"])
    _los_dos_piden_a_carlos(asignar_con_bloqueo_optimista)
    bien("Un éxito y un conflicto controlado: una sola reserva, y Beto sabe que perdió (409).")
    nota("Mismo orden, mismas lecturas que en A. Lo único que cambió es la condición en el UPDATE.")
    print()
    pausa("Enter: comprobación con hilos reales (sin pausas)")

    seccion("Comprobación con hilos reales: 20 pasajeros piden a Carlos a la vez", "cian")
    reiniciar()
    con_hilos([asignar_sin_control(f"P{i}", 1) for i in range(20)])
    mal(f"Sin control: Carlos quedó asignado {total_reservas()} veces.")
    reiniciar()
    respuestas = con_hilos([asignar_con_bloqueo_optimista(f"P{i}", 1) for i in range(20)])
    conflictos = sum(r["codigo"] == 409 for r in respuestas)
    bien(f"Con bloqueo optimista: {total_reservas()} reserva y {conflictos} rechazos controlados (409).")
    print()
    nota("Alternativa: bloqueo pesimista (SELECT … FOR UPDATE en PostgreSQL), que hace esperar a los demás. "
         "Conviene cuando hay mucha competencia; el optimista, cuando los conflictos son raros.")
