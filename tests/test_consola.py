"""Pruebas de lo que se ve en la terminal: que entre en el ancho y que las opciones respondan."""
import http.server
import re
import threading

import pytest

import main
from casos.caso5_todo_junto import reservar
from consola import guion, resumen
from web.cliente import api_activa


@pytest.mark.parametrize("columnas", [80, 120])
def test_cuatro_pedidos_y_el_resumen_entran_en_la_terminal(monkeypatch, capsys, columnas):
    monkeypatch.setenv("COLUMNS", str(columnas))
    pedidos = {f"{n} · intento {i}": reservar(f"{n}-1", n, 1) for n in ("Ana", "Beto") for i in (1, 2)}
    guion.paso_a_paso(pedidos, ["cian", "azul", "amarillo", "naranja"], formato=guion.formato_respuesta, pausar=False)
    guion.ver_tabla("idempotencia", "clave", "datos", "respuesta")
    resumen.resumen()

    salida = re.sub(r"\033\[[0-9;]*m", "", capsys.readouterr().out)
    assert "Beto · intento 2" in salida
    assert max(map(len, salida.splitlines())) <= columnas


def test_opcion_inexistente_avisa_y_termina_con_error(monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py", "9"])
    with pytest.raises(SystemExit, match="No existe la opción «9»"):
        main.main()


def test_otro_programa_en_el_puerto_no_se_toma_por_la_api():
    class Otro(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<html>otra cosa</html>")

        def log_message(self, *args):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), Otro) as servidor:
        hilo = threading.Thread(target=servidor.handle_request)
        hilo.start()
        assert api_activa(f"http://127.0.0.1:{servidor.server_port}") is False
        hilo.join()
