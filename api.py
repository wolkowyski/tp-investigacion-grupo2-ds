"""
API HTTP de la demo · Grupo 2

Los mismos casos de la terminal, pero como endpoints HTTP de verdad, para
probarlos con Postman (o curl) y ver los métodos, headers, bodies JSON y
códigos de estado reales. La lista de endpoints está en web/rutas.py.

Ejecutar:
    python api.py               escucha en http://127.0.0.1:5050
    PORT=6000 python api.py     en otro puerto (en PowerShell: $env:PORT=6000; python api.py)
"""
import os
import sys

from consola.pantalla import color
from infraestructura import db
from web.servidor import BASE, Servidor

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "5050"))


def main():
    db.RUTA = BASE
    try:
        servidor = Servidor((HOST, PORT))
    except OSError as e:
        # En Windows, Hyper-V/Docker reservan rangos de puertos (WinError 10013) y
        # a veces el puerto ya está en uso (WinError 10048 / EADDRINUSE).
        print(color(f"\n  No se pudo usar el puerto {PORT}: {e}", "rojo", "negrita"))
        print(color("  ¿Ya hay otra API corriendo en otra terminal? Cerrala (Ctrl+C) y volvé a probar.", "gris"))
        print(color("  Si no, probá con otro puerto, por ejemplo en PowerShell:  $env:PORT=6000; py api.py", "gris"))
        print(color("  (y cambiá la variable baseUrl en Postman a ese puerto)\n", "gris"))
        raise SystemExit(1) from e
    if os.name == "nt" and sys.stdout.isatty():
        os.system(f"title API Grupo 2 · puerto {PORT}")   # el nombre de la ventana
    print(color(f"\n  API de la demo escuchando en http://{HOST}:{PORT}", "cian", "negrita"))
    print(color(f"  Base de datos en vivo: http://127.0.0.1:{PORT}/panel", "cian"))
    print(color("  Probala con Postman (postman/Grupo2-demo.postman_collection.json) o con curl.", "gris"))
    print(color("  Cada pedido aparece acá: ① pedido → ② lógica → ③ base de datos → ④ respuesta.", "gris"))
    print(color("  Ctrl+C para cortar.\n", "gris"))
    with servidor:
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print(color("\n  API detenida.", "gris"))


if __name__ == "__main__":
    main()
