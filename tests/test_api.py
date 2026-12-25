"""
Pruebas de la API HTTP.  Ejecutar desde la carpeta del proyecto:  python -m pytest

Levantan la API en un hilo, en un puerto libre, y le mandan pedidos HTTP de
verdad, igual que Postman. Las de concurrencia mandan los pedidos desde muchos
hilos a la vez.
"""
import http.client
import socket
import struct
import threading
import time
import urllib.request
from contextlib import closing

import pytest

from infraestructura.db import saldo, total_reservas
from web import bloque
from web.cliente import en_paralelo, pedir
from web.servidor import Servidor, api_en_segundo_plano


@pytest.fixture(scope="module")
def url():
    with api_en_segundo_plano() as url:
        yield url


ANA = {"pasajero": "Ana", "conductor_id": 1}
PAGO = {"id_mensaje": "msg-V17", "conductor_id": 1, "monto": 1500}


# ---------------- GET y errores ----------------
def test_get_conductor_existente_y_404(url):
    codigo, body, _ = pedir(url, "GET", "/conductores/1")
    assert codigo == 200 and body["nombre"] == "Carlos" and body["version"] == 0
    codigo, _, _ = pedir(url, "GET", "/conductores/99")
    assert codigo == 404


def test_cliente_que_corta_la_conexion_no_ensucia_la_terminal(url, capsys):
    # HTTP/1.1 deja la conexión abierta; acá el cliente la corta de golpe (RST), como al cerrar Postman.
    host, puerto = url.removeprefix("http://").split(":")
    with socket.create_connection((host, int(puerto))) as s:
        s.sendall(b"GET /conductores/1 HTTP/1.1\r\nHost: x\r\n\r\n")
        assert s.recv(4096).startswith(b"HTTP/1.1 200")
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    time.sleep(0.3)   # que el hilo del servidor llegue a leer la conexión cortada
    assert "Traceback" not in capsys.readouterr().err
    assert pedir(url, "GET", "/conductores/1")[0] == 200   # y la API sigue atendiendo


def test_ruta_inexistente_y_metodo_equivocado(url):
    assert pedir(url, "GET", "/no-existe")[0] == 404
    assert pedir(url, "GET", "/reset")[0] == 405


@pytest.mark.parametrize("ruta, body", [
    ("/reservas", {"pasajero": "Ana"}),                                             # falta un campo
    ("/pagos", {"id_mensaje": "m", "conductor_id": 1, "monto": True}),              # true no es un número
    ("/conductores/1/acreditar", {"monto": 2**63 - 1}),                             # desbordaría el saldo
    ("/asignaciones", {"pasajero": "Ana", "conductor_id": 10**30}),
    ("/reservas", {"pasajero": "\ud800", "conductor_id": 1}),                       # no se puede guardar como texto
])
def test_body_invalido_400_y_no_toca_la_base(url, ruta, body):
    codigo, respuesta, _ = pedir(url, "POST", ruta, body, clave="k1")
    assert codigo == 400 and respuesta["error"]
    assert saldo() == 10000 and total_reservas() == 0
    assert pedir(url, "GET", "/estado")[1]["tablas"][2]["filas"] == []   # la clave tampoco quedó tomada


@pytest.mark.parametrize("metodo", ["PUT", "PATCH", "DELETE"])
def test_metodo_que_ninguna_ruta_acepta_405(url, metodo):
    codigo, _, headers = pedir(url, metodo, "/reservas")
    assert codigo == 405 and headers["Allow"] == "GET, POST"


def test_un_error_no_rompe_el_siguiente_pedido_de_la_conexion(url):
    # Postman reutiliza la conexión: el body de un pedido rechazado no puede quedar sin leer.
    conexion = http.client.HTTPConnection(url.removeprefix("http://"), timeout=5)
    with closing(conexion):
        codigos = []
        pedidos = [("POST", "/no-existe", b'{"a": 1}'), ("POST", "/pagos", b"\xff\xfe{"), ("GET", "/reservas", None)]
        for metodo, ruta, body in pedidos:
            conexion.request(metodo, ruta, body)
            respuesta = conexion.getresponse()
            respuesta.read()
            codigos.append(respuesta.status)
    assert codigos == [404, 400, 200]


@pytest.mark.parametrize("header", ["Content-Length: abc", "Content-Length: -1", "Content-Length: 99999999",
                                    "Transfer-Encoding: chunked"])
def test_body_sin_un_largo_valido_400_y_corta(url, header):
    host, puerto = url.removeprefix("http://").split(":")
    with socket.create_connection((host, int(puerto)), timeout=5) as s:
        s.sendall(f"POST /pagos HTTP/1.1\r\nHost: x\r\n{header}\r\n\r\n".encode())
        respuesta = b"".join(iter(lambda: s.recv(4096), b""))   # termina porque la API cierra la conexión
    assert respuesta.startswith(b"HTTP/1.1 400")


def test_abrir_una_segunda_api_no_borra_la_base_de_la_primera(url):
    pedir(url, "POST", "/reservas", ANA, clave="k-ana")
    puerto = int(url.rsplit(":", 1)[1])
    with pytest.raises(OSError):
        Servidor(("127.0.0.1", puerto))
    assert total_reservas() == 1


# ---------------- Reservas: idempotencia + bloqueo optimista ----------------
def test_sin_idempotency_key_400(url):
    codigo, body, _ = pedir(url, "POST", "/reservas", ANA)
    assert codigo == 400 and "Idempotency-Key" in body["error"]
    assert total_reservas() == 0


def test_reintento_con_la_misma_clave_devuelve_la_misma_respuesta(url):
    c1, b1, h1 = pedir(url, "POST", "/reservas", ANA, clave="k-ana")
    c2, b2, h2 = pedir(url, "POST", "/reservas", ANA, clave="k-ana")
    assert (c1, c2) == (201, 201)
    assert b1["reserva_id"] == b2["reserva_id"]
    assert "Idempotent-Replayed" not in h1 and h2["Idempotent-Replayed"] == "true"
    assert total_reservas() == 1


def test_misma_clave_con_otros_datos_422(url):
    pedir(url, "POST", "/reservas", ANA, clave="k-ana")
    codigo, _, _ = pedir(url, "POST", "/reservas", {"pasajero": "Ana", "conductor_id": 2}, clave="k-ana")
    assert codigo == 422
    assert total_reservas() == 1


def test_otro_pasajero_por_el_mismo_conductor_409(url):
    pedir(url, "POST", "/reservas", ANA, clave="k-ana")
    codigo, _, _ = pedir(url, "POST", "/reservas", {"pasajero": "Beto", "conductor_id": 1}, clave="k-beto")
    assert codigo == 409
    assert pedir(url, "GET", "/conductores/1")[1]["version"] == 1


def test_sin_idempotencia_cada_reintento_crea_otra_reserva(url):
    pedir(url, "POST", "/reservas/sin-idempotencia", ANA)
    pedir(url, "POST", "/reservas/sin-idempotencia", ANA)
    assert total_reservas() == 2


# ---------------- Pagos: deduplicación ----------------
def test_pagos_con_deduplicacion(url):
    _, b1, _ = pedir(url, "POST", "/pagos", PAGO)
    _, b2, _ = pedir(url, "POST", "/pagos", PAGO)
    assert b1["duplicado"] is False and b2["duplicado"] is True
    assert saldo() == 11500


def test_pagos_sin_deduplicacion(url):
    pedir(url, "POST", "/pagos/sin-deduplicacion", PAGO)
    pedir(url, "POST", "/pagos/sin-deduplicacion", PAGO)
    assert saldo() == 13000


# ---------------- Caso 3: acreditar ----------------
def test_acreditar_de_a_uno_da_bien_con_y_sin_control(url):
    pedir(url, "POST", "/conductores/1/acreditar/sin-control", {"monto": 1500})
    codigo, body, _ = pedir(url, "POST", "/conductores/1/acreditar", {"monto": 2000})
    assert codigo == 200 and body["saldo"] == 13500
    assert pedir(url, "POST", "/conductores/99/acreditar", {"monto": 100})[0] == 404
    assert pedir(url, "POST", "/conductores/1/acreditar", {"monto": -5})[0] == 400


# ---------------- Caso 4: asignaciones ----------------
def test_asignaciones_un_exito_y_un_409(url):
    assert pedir(url, "POST", "/asignaciones", ANA)[0] == 201
    assert pedir(url, "POST", "/asignaciones", {"pasajero": "Beto", "conductor_id": 1})[0] == 409
    assert pedir(url, "GET", "/conductores/1")[1]["version"] == 1


# ---------------- Registro y panel ----------------
def test_panel_y_estado(url):
    with urllib.request.urlopen(url + "/panel") as r:
        assert r.status == 200 and "text/html" in r.headers["Content-Type"]
        assert b"base de datos en vivo" in r.read()
    pedir(url, "POST", "/pagos", PAGO)
    _, estado, _ = pedir(url, "GET", "/estado")
    assert [t["nombre"] for t in estado["tablas"]] == ["conductores", "reservas", "idempotencia",
                                                       "mensajes_procesados", "pagos"]
    ultimo = estado["pedidos"][0]
    assert ultimo["ruta"] == "/pagos" and ultimo["codigo"] == 200
    assert ["funcion", "procesar_con_deduplicacion", "caso2_deduplicacion.py"] in ultimo["eventos"]
    assert {(c["tabla"], c["tipo"]) for c in ultimo["cambios"]} == {
        ("conductores", "UPDATE"), ("mensajes_procesados", "INSERT"), ("pagos", "INSERT")}


def test_registro_muestra_el_sql_y_el_error_de_la_primary_key(url, capsys):
    pedir(url, "POST", "/pagos", PAGO)
    pedir(url, "POST", "/pagos", PAGO)
    _, estado, _ = pedir(url, "GET", "/estado")
    reentrega = estado["pedidos"][0]
    eventos = [tuple(e) for e in reentrega["eventos"]]
    assert ("sql", "INSERT INTO mensajes_procesados (id_mensaje) VALUES ('msg-V17')") in eventos
    assert any(e[0] == "error" and "UNIQUE constraint failed" in e[1] for e in eventos)
    assert ("sql", "ROLLBACK") in eventos and reentrega["cambios"] == []
    bloque.imprimir(reentrega)
    salida = capsys.readouterr().out
    assert "① PEDIDO" in salida and "④ RESPUESTA" in salida and "sin cambios" in salida


# ---------------- Concurrencia por HTTP ----------------
def test_http_50_acreditaciones_atomicas_a_la_vez(url):
    en_paralelo(url, [("POST", "/conductores/1/acreditar", {"monto": 100}, None)] * 50)
    assert saldo() == 15000


def test_http_50_acreditaciones_sin_control_nunca_suman_de_mas(url):
    # Sin control se PUEDE perder plata, pero no siempre: una carrera depende de cómo se
    # intercalen los hilos (en una máquina rápida puede no pasar). Lo seguro es que nunca
    # suma de más. La pérdida determinista se prueba en test_casos.py con el orden de la demo.
    en_paralelo(url, [("POST", "/conductores/1/acreditar/sin-control", {"monto": 100}, None)] * 50)
    assert 10100 <= saldo() <= 15000


def test_http_20_asignaciones_con_bloqueo_optimista(url):
    pedidos = [("POST", "/asignaciones", {"pasajero": f"P{i}", "conductor_id": 1}, None) for i in range(20)]
    codigos = sorted(c for c, _, _ in en_paralelo(url, pedidos))
    assert codigos == [201] + [409] * 19
    assert total_reservas() == 1


def test_http_30_reintentos_a_la_vez_una_reserva(url):
    respuestas = en_paralelo(url, [("POST", "/reservas", ANA, "k-ana")] * 30)
    assert total_reservas() == 1
    assert {b["reserva_id"] for _, b, _ in respuestas} == {1}


def test_http_20_pasajeros_a_la_vez_un_exito_y_19_conflictos(url):
    pedidos = [("POST", "/reservas", {"pasajero": f"P{i}", "conductor_id": 1}, f"k{i}") for i in range(20)]
    codigos = sorted(c for c, _, _ in en_paralelo(url, pedidos))
    assert codigos == [201] + [409] * 19
    assert total_reservas() == 1


def test_http_10_entregas_a_la_vez_se_paga_una(url):
    en_paralelo(url, [("POST", "/pagos", PAGO, None)] * 10)
    assert saldo() == 11500


def test_leer_mientras_se_reinicia_la_base_no_falla(url):
    # El panel pide /estado cada 0,8 s: un /reset en ese momento no puede dejarlo sin tablas.
    reinicios = threading.Thread(target=lambda: [pedir(url, "POST", "/reset", carga=True) for _ in range(40)])
    reinicios.start()
    codigos = set()
    while reinicios.is_alive():
        codigos |= {pedir(url, "GET", ruta, carga=True)[0] for ruta in ("/estado", "/conductores/1")}
    reinicios.join()
    assert codigos == {200}
