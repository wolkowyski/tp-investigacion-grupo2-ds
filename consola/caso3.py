"""Guion del caso 3. La lógica está en casos/caso3_condicion_carrera.py."""
from casos.caso3_condicion_carrera import acreditar_ganancia, acreditar_ganancia_atomica
from consola.guion import paso_a_paso, ver_tabla
from consola.pantalla import bien, codigo, mal, nota, parrafo, pausa, seccion, titulo
from infraestructura.db import reiniciar, saldo
from infraestructura.planificador import con_hilos

V1, V2 = "Viaje 1 · +$1500", "Viaje 2 · +$2000"
COLORES = ["naranja", "amarillo"]


def _acreditar_los_dos_viajes(orden):
    paso_a_paso({V1: acreditar_ganancia(1, 1500), V2: acreditar_ganancia(1, 2000)}, COLORES,
                orden=orden, formato=lambda s: f"terminó (saldo ${s})")
    ver_tabla("conductores", "nombre", "saldo", donde="WHERE id = 1")


def demo():
    reiniciar()
    titulo("CASO 3 · CONDICIÓN DE CARRERA  ·  Tema 10", "naranja")
    parrafo("Pregunta guía: ¿cómo se producen las condiciones de carrera al modificar un recurso compartido?", "naranja")
    parrafo("Hay condición de carrera cuando el resultado depende del ORDEN en que se intercalan "
            "dos operaciones sobre un dato compartido. Hacen falta tres cosas a la vez: "
            "un dato compartido, acceso concurrente y al menos una escritura.")
    parrafo("Escenario: Carlos tiene $10000 y termina dos viajes casi al mismo tiempo, uno de $1500 "
            "y otro de $2000. Cada acreditación hace LEER → CALCULAR → ESCRIBIR. "
            "El saldo correcto al final es $13500.")
    pausa("Enter para ver el caso SIN condición de carrera")

    seccion("A)  SIN condición de carrera: uno después del otro", "verde")
    parrafo("Si las acreditaciones no se pisan en el tiempo, el segundo lee el saldo que dejó el primero.")
    _acreditar_los_dos_viajes([V1] * 4 + [V2] * 4)
    bien(f"Saldo final ${saldo()}: correcto.")
    print()
    pausa("Enter para ver el caso CON condición de carrera")

    reiniciar()
    seccion("B)  CON condición de carrera: los dos al mismo tiempo", "rojo")
    parrafo("Ahora las dos acreditaciones se intercalan: las dos LEEN antes de que la otra ESCRIBA.")
    _acreditar_los_dos_viajes([V1, V2] * 4)
    mal(f"Saldo final ${saldo()} en vez de $13500: se perdieron ${13500 - saldo()}.")
    nota("Es una ACTUALIZACIÓN PERDIDA: el viaje 2 calculó con un saldo viejo y su escritura pisó la del viaje 1. "
         "El código es el mismo que en A; lo único que cambió es el orden.")
    print()
    pausa("Enter: comprobación con hilos reales (sin pausas)")

    seccion("Comprobación con hilos reales: 50 viajes de $100 terminan a la vez", "cian")
    for corrida in (1, 2):
        reiniciar()
        con_hilos([acreditar_ganancia(1, 100) for _ in range(50)], escalonado=0.15)
        mal(f"Corrida {corrida}: saldo ${saldo()} (esperado $15000, se perdieron ${15000 - saldo()}).")
    nota("El resultado depende de cómo se intercalaron los hilos, así que puede cambiar de una corrida a otra: "
         "las condiciones de carrera no son deterministas. Por eso casi nunca aparecen en una prueba simple y sí bajo carga.")
    print()
    pausa("Enter: ¿cómo se evita?")

    seccion("¿Cómo se evita?", "verde")
    parrafo("Haciendo que leer y escribir no se puedan separar: con control de concurrencia (caso 4). "
            "En este caso alcanza con que la base haga la suma en una sola operación atómica:")
    codigo(["UPDATE conductores SET saldo = saldo + ? WHERE id = ?"])
    reiniciar()
    con_hilos([acreditar_ganancia_atomica(1, 100) for _ in range(50)])
    bien(f"Con la operación atómica y 50 hilos: saldo ${saldo()}.")
