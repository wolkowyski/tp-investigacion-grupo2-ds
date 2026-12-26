"""
Pruebas de los 5 casos.  Ejecutar desde la carpeta del proyecto:  python -m pytest

Cada caso se prueba de dos formas:
  - con el MISMO orden intercalado que se muestra en la demo (determinista)
  - con hilos reales, sin pausas
"""
from contextlib import closing

from casos import caso1_idempotencia
from casos.caso1_idempotencia import crear_reserva_con_idempotencia, crear_reserva_sin_idempotencia
from casos.caso2_deduplicacion import procesar_con_deduplicacion, procesar_sin_deduplicacion
from casos.caso3_condicion_carrera import acreditar_ganancia, acreditar_ganancia_atomica
from casos.caso4_control_concurrencia import asignar_con_bloqueo_optimista, asignar_sin_control
from casos.caso5_todo_junto import reservar
from consola.caso2 import MENSAJE
from consola.guion import coherentes
from infraestructura.db import saldo, total_reservas
from infraestructura.planificador import con_hilos, intercalar


# ---------------- Caso 1 · Idempotencia ----------------
def test_sin_idempotencia_cada_reintento_crea_una_reserva():
    intercalar({i: crear_reserva_sin_idempotencia("Ana", 1) for i in range(3)})
    assert total_reservas() == 3


def test_con_idempotencia_los_reintentos_reciben_la_misma_respuesta():
    r = intercalar({i: crear_reserva_con_idempotencia("k1", "Ana", 1) for i in range(3)})
    assert total_reservas() == 1
    assert {x["reserva_id"] for x in r.values()} == {1}
    assert sum(bool(x.get("repetida")) for x in r.values()) == 2


def test_misma_clave_con_otros_datos_se_rechaza():
    intercalar({"a": crear_reserva_con_idempotencia("k1", "Ana", 1)})
    r = intercalar({"b": crear_reserva_con_idempotencia("k1", "Ana", 2)})
    assert r["b"]["codigo"] == 422
    assert total_reservas() == 1


def test_si_el_primer_pedido_se_cae_el_reintento_no_espera_para_siempre(monkeypatch):
    monkeypatch.setattr(caso1_idempotencia, "ESPERAS_MAXIMAS", 3)
    primero = crear_reserva_con_idempotencia("k1", "Ana", 1)
    next(primero), next(primero)   # guarda la clave…
    primero.close()                # …y se corta antes de responder
    r = intercalar({"reintento": crear_reserva_con_idempotencia("k1", "Ana", 1)})
    assert r["reintento"]["codigo"] == 409
    assert total_reservas() == 0


def test_idempotencia_con_hilos_reales():
    con_hilos([crear_reserva_con_idempotencia("k1", "Ana", 1) for _ in range(30)])
    assert total_reservas() == 1


# ---------------- Caso 2 · Deduplicación ----------------
def test_sin_deduplicacion_se_paga_dos_veces():
    intercalar({1: procesar_sin_deduplicacion(MENSAJE)})
    intercalar({2: procesar_sin_deduplicacion(MENSAJE)})
    assert saldo() == 13000


def test_con_deduplicacion_se_paga_una_vez():
    intercalar({1: procesar_con_deduplicacion(MENSAJE)})
    r = intercalar({2: procesar_con_deduplicacion(MENSAJE)})
    assert saldo() == 11500
    assert r[2]["duplicado"] is True


def test_deduplicacion_con_hilos_reales():
    con_hilos([procesar_con_deduplicacion(MENSAJE) for _ in range(10)])
    assert saldo() == 11500


# ---------------- Caso 3 · Condición de carrera ----------------
def test_en_serie_no_hay_carrera():
    intercalar({1: acreditar_ganancia(1, 1500), 2: acreditar_ganancia(1, 2000)}, orden=[1] * 4 + [2] * 4)
    assert saldo() == 13500


def test_intercalado_pierde_una_actualizacion():
    intercalar({1: acreditar_ganancia(1, 1500), 2: acreditar_ganancia(1, 2000)}, orden=[1, 2] * 4)
    assert saldo() == 12000


def test_operacion_atomica_con_hilos_reales():
    con_hilos([acreditar_ganancia_atomica(1, 100) for _ in range(50)])
    assert saldo() == 15000


# ---------------- Caso 4 · Control de concurrencia ----------------
def test_sin_control_hay_doble_asignacion():
    intercalar({"a": asignar_sin_control("Ana", 1), "b": asignar_sin_control("Beto", 1)}, orden=["a", "b"] * 4)
    assert total_reservas() == 2


def test_bloqueo_optimista_un_exito_y_un_conflicto():
    r = intercalar({"a": asignar_con_bloqueo_optimista("Ana", 1), "b": asignar_con_bloqueo_optimista("Beto", 1)},
                   orden=["a", "b"] * 4)
    assert sorted(x["codigo"] for x in r.values()) == [201, 409]
    assert total_reservas() == 1


def test_los_pasos_nombran_al_conductor_que_se_pidio():
    pago = {"id": "msg-1", "conductor_id": 2, "monto": 1500}
    for pedido in (procesar_sin_deduplicacion(pago), procesar_con_deduplicacion(pago),
                   acreditar_ganancia(2, 100), asignar_sin_control("Ana", 2), asignar_con_bloqueo_optimista("Ana", 2)):
        with closing(pedido):
            assert "Diana" in next(pedido)


def test_bloqueo_optimista_con_hilos_reales():
    r = con_hilos([asignar_con_bloqueo_optimista(f"P{i}", 1) for i in range(20)])
    assert total_reservas() == 1
    assert sum(x["codigo"] == 409 for x in r) == 19


# ---------------- Caso 5 · Todo junto ----------------
def test_todo_junto_una_reserva_y_respuestas_coherentes():
    r = intercalar({
        "a1": reservar("k-ana", "Ana", 1), "a2": reservar("k-ana", "Ana", 1),
        "b1": reservar("k-beto", "Beto", 1), "b2": reservar("k-beto", "Beto", 1),
    })
    assert total_reservas() == 1
    assert r["a1"]["codigo"] == r["a2"]["codigo"]
    assert r["b1"]["codigo"] == r["b2"]["codigo"]
    assert sorted([r["a1"]["codigo"], r["b1"]["codigo"]]) == [201, 409]


def test_todo_junto_con_hilos_reales():
    pasajeros = [f"P{i}" for i in range(5) for _ in range(3)]
    respuestas = con_hilos([reservar(f"{p}-viaje", p, 1) for p in pasajeros])
    assert total_reservas() == 1
    assert coherentes(pasajeros, [r["codigo"] for r in respuestas]) == 5


def test_todo_junto_misma_clave_con_otros_datos_se_rechaza():
    # Como en el caso 1: una clave ya usada para Carlos no puede devolver esa reserva
    # a un pedido que ahora es para Diana.
    intercalar({"a": reservar("k1", "Ana", 1)})
    r = intercalar({"b": reservar("k1", "Ana", 2)})
    assert r["b"]["codigo"] == 422
    assert total_reservas() == 1
