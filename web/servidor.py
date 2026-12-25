"""
El servidor HTTP de la demo: lee el pedido, lo pasa a rutas.py y escribe la respuesta.
Usa solo la biblioteca estándar de Python (http.server): no hay que instalar nada.

Además de los endpoints sirve el panel del navegador (/panel) y los datos que dibuja (/estado).
"""
import json
import os
import sys
import threading
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from infraestructura.db import reiniciar
from web import bloque, registro
from web.rutas import ErrorHTTP, Pedido, resolver

# La API usa su propia base, para que correr main.py al mismo tiempo no le borre los datos.
BASE = os.environ.get("DB_PATH", "api.db")
PANEL = Path(__file__).with_name("panel.html")
BODY_MAXIMO = 64 * 1024


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        # Estas tres rutas no se registran: el panel pide /estado cada 0,8 segundos.
        ruta = self._ruta()
        if ruta == "/panel":
            self._enviar(200, PANEL.read_bytes(), "text/html; charset=utf-8")
        elif ruta == "/estado":
            self._enviar(200, _json(registro.estado()), "application/json; charset=utf-8")
        elif ruta == "/favicon.ico":
            self._enviar(204, b"", "image/x-icon")
        else:
            self._atender()

    def do_POST(self):
        self._atender()

    do_PUT = do_PATCH = do_DELETE = do_POST   # ninguna ruta los acepta: responden 405 en JSON, como el resto

    def _ruta(self):
        return self.path.split("?")[0].rstrip("/") or "/"

    def _leer_body(self):
        # Hay que leerlo siempre, aunque la ruta no exista: la conexión sigue abierta y lo que
        # quede sin leer se tomaría como el principio del pedido siguiente.
        largo = self.headers.get("Content-Length", "0")
        if "Transfer-Encoding" in self.headers or not largo.isdecimal() or int(largo) > BODY_MAXIMO:
            raise ErrorHTTP(400, f"el body tiene que venir con Content-Length, de hasta {BODY_MAXIMO} bytes",
                            (("Connection", "close"),))
        return self.rfile.read(int(largo))

    def _atender(self):
        # La prueba con hilos (prueba_http.py) manda este header: de esos pedidos
        # se guarda una sola línea, para no llenar la terminal con 50 bloques.
        carga = self.headers.get("X-Prueba-Carga") == "1"
        antes = None if carga else registro.foto()
        crudo, error = b"", None
        with registro.captura() as eventos:
            try:
                crudo = self._leer_body()
                endpoint, id_en_ruta = resolver(self.command, self._ruta())
                codigo, body, extra = endpoint(Pedido(id_en_ruta, _leer_json(crudo), self.headers.get("Idempotency-Key")))
            except ErrorHTTP as e:
                codigo, extra, error = e.codigo, e.headers, str(e)
            except Exception as e:  # noqa: BLE001 - que un error inesperado no tire el servidor
                codigo, extra, error = 500, (), str(e)
        if error is not None:
            body = {"codigo": codigo, "error": error}
        cambios = [] if carga else registro.cambios(antes, registro.foto())

        datos = _json(body, indent=2)
        headers = self._enviar(codigo, datos, "application/json; charset=utf-8", extra)

        pedido = registro.guardar({
            "carga": carga, "metodo": self.command, "ruta": self.path.split("?")[0], "ruta_completa": self.path,
            "version": self.request_version, "headers_pedido": list(self.headers.items()),
            "body_pedido": crudo.decode("utf-8", "replace"), "clave": self.headers.get("Idempotency-Key"),
            "eventos": eventos, "cambios": cambios,
            "codigo": codigo, "frase": HTTPStatus(codigo).phrase, "error": error,
            "headers_respuesta": headers, "body_respuesta": datos.decode("utf-8"),
        })
        if not self.server.silencioso:
            bloque.imprimir(pedido)

    def _enviar(self, codigo, datos, tipo, extra=()):
        headers = [("Server", self.version_string()), ("Date", self.date_time_string()),
                   ("Content-Type", tipo), ("Content-Length", str(len(datos))), *extra]
        self.send_response_only(codigo)
        for nombre, valor in headers:
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(datos)
        return headers


def _json(valor, indent=None):
    return json.dumps(valor, ensure_ascii=False, indent=indent).encode("utf-8")


def _leer_json(crudo):
    try:
        body = json.loads(crudo or b"{}")
        _json(body)   # JSON permite un "\ud800" suelto, que no se puede guardar como texto
    except ValueError:
        raise ErrorHTTP(400, "el body no es un JSON válido") from None
    if not isinstance(body, dict):
        raise ErrorHTTP(400, "el body tiene que ser un objeto JSON")
    return body


class Servidor(ThreadingHTTPServer):   # un hilo por pedido: los pedidos se atienden a la vez
    request_queue_size = 128    # conexiones en espera (por defecto son 5 y con 50 pedidos a la vez se pierden)
    # En Windows, "reusar la dirección" deja que DOS servidores escuchen en el mismo puerto
    # sin avisar, y los pedidos le llegan a uno cualquiera. Lo apagamos: la segunda API falla.
    allow_reuse_address = os.name != "nt"

    def __init__(self, direccion, silencioso=False):
        super().__init__(direccion, Manejador)
        self.silencioso = silencioso
        reiniciar()

    def handle_error(self, request, client_address):
        # Con HTTP/1.1 la conexión queda abierta entre pedidos; si el cliente la corta de golpe
        # (cerrar Postman, terminar un script) no es un error de la API: no ensuciamos la terminal.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


@contextmanager
def api_en_segundo_plano():
    """Levanta la API en un hilo y en un puerto libre, y la cierra al salir. Entrega su dirección."""
    with Servidor(("127.0.0.1", 0), silencioso=True) as servidor:
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{servidor.server_port}"
        finally:
            servidor.shutdown()
