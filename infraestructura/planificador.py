"""
Cómo se ejecutan los pedidos en la demo.

Cada pedido está escrito como una FUNCIÓN GENERADORA: en cada `yield` el pedido
hace una pausa y nos cuenta qué acaba de hacer. Eso nos permite:

  1) intercalar(): elegir el ORDEN en que avanzan los pedidos, de a un paso, para
     ver exactamente cómo se mezclan cuando llegan "al mismo tiempo". Las operaciones
     contra la base de datos son reales; lo único que controlamos es el orden, como
     en un depurador.

  2) con_hilos(): correr los mismos pedidos en hilos de verdad, todos a la vez
     y sin elegir el orden, para comprobar que el problema también aparece solo.

Cada `yield` marca un punto donde, en un sistema real, otro pedido podría
meterse en el medio.
"""
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial

LATENCIA = 0.01   # hasta cuánto tarda cada paso en con_hilos(), como la red o el procesamiento


def intercalar(pedidos, orden=(), antes=None, despues=None):
    """
    pedidos: {nombre: generador}
    orden:   nombres; cada elemento = un paso de ese pedido.
             Si se termina y quedan pedidos sin terminar, siguen por turnos.
    Devuelve {nombre: valor que devolvió el pedido (su "respuesta")}.
    """
    pendientes = dict(pedidos)
    resultados = {}

    def turnos():
        yield from orden
        while pendientes:
            yield from list(pendientes)

    numero = 0
    for nombre in turnos():
        if nombre not in pendientes:
            continue
        numero += 1
        if antes:
            antes(numero, nombre)
        try:
            texto, final = next(pendientes[nombre]), False
        except StopIteration as fin:
            texto, final = fin.value, True
            resultados[nombre] = fin.value
            del pendientes[nombre]
        if despues:
            despues(numero, nombre, texto, final)
    return resultados


def completar(pedido, en_cada_paso):
    """Corre un pedido hasta el final, sin pausas, y devuelve su respuesta."""
    while True:
        try:
            en_cada_paso(next(pedido))
        except StopIteration as fin:
            return fin.value


def a_la_vez(tareas):
    """Corre cada función en su propio hilo; ninguna arranca hasta que están todas listas."""
    largada = threading.Barrier(len(tareas))

    def correr(tarea):
        largada.wait()
        return tarea()

    with ThreadPoolExecutor(len(tareas)) as hilos:
        return list(hilos.map(correr, tareas))


def con_hilos(pedidos, escalonado=0.0):
    """Corre cada pedido en su propio hilo, todos a la vez y sin pausas.
    escalonado: demora al azar al arrancar (para que no lleguen todos en el mismo instante)."""
    def correr(pedido):
        time.sleep(random.uniform(0, escalonado))
        return completar(pedido, lambda _: time.sleep(random.uniform(0, LATENCIA)))

    return a_la_vez([partial(correr, p) for p in pedidos])
