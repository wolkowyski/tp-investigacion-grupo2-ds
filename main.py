"""
TP de Investigación · Desarrollo de Software · UTN FRRe 2026 · Grupo 2
  Tema 9:  Idempotencia y deduplicación
  Tema 10: Condiciones de carrera y control de concurrencia

Demo por terminal: 4 casos, cada uno SIN y CON el concepto, y un caso 5 con todo junto.
Se avanza paso a paso con Enter.

Ejecutar:
    python main.py            menú
    python main.py 3          directo al caso 3
    python main.py todos      los 5 casos seguidos
    python main.py --auto     sin pausas (para ensayar)

Al arrancar, si no hay una API corriendo, la abre en su propia ventana (en Windows),
y al final de cada caso sigue con la parte HTTP: Postman y los mismos pedidos por
HTTP, muchos a la vez (prueba_http.py).
"""
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import prueba_http
from consola import caso1, caso2, caso3, caso4, caso5
from consola.pantalla import AUTO, color, limpiar, pausa, titulo
from consola.resumen import resumen
from web.cliente import api_activa

API = prueba_http.URL
PANEL = API + "/panel"

CASOS = {
    "1": ("Idempotencia", "Tema 9", "azul", caso1.demo),
    "2": ("Deduplicación", "Tema 9", "azul", caso2.demo),
    "3": ("Condición de carrera", "Tema 10", "naranja", caso3.demo),
    "4": ("Control de concurrencia", "Tema 10", "naranja", caso4.demo),
    "5": ("Todo junto", "Tema 9 + 10", "verde", caso5.demo),
}


# ==========================================================================
# La API HTTP: se levanta sola y cada caso termina con su parte HTTP
# ==========================================================================

def levantar_api():
    """Si no hay una API corriendo, la abre en su propia ventana (solo en Windows).
    Devuelve "ya estaba", "levantada" o None si no hay API."""
    if api_activa(API):
        return "ya estaba"
    if os.name != "nt" or AUTO:
        return None
    entorno = {k: v for k, v in os.environ.items() if k != "DB_PATH"}   # la API usa su propia base: api.db
    proceso = subprocess.Popen([sys.executable, "api.py"], cwd=Path(__file__).parent, env=entorno,
                               creationflags=subprocess.CREATE_NEW_CONSOLE)
    limite = time.monotonic() + 6
    while proceso.poll() is None and time.monotonic() < limite:
        if api_activa(API):
            return "levantada"
        time.sleep(0.15)
    return None


def linea_api(estado):
    if estado:
        detalle = "la abrí en otra ventana" if estado == "levantada" else "ya estaba corriendo"
        print(color(f"   API HTTP en {API} ({detalle})", "gris"))
        print(color(f"   Base en vivo: {PANEL}", "gris"))
    else:
        print(color("   API HTTP: no está corriendo. Abrila en otra terminal con  py api.py  "
                    "(o  docker compose up api).", "amarillo"))


def parte_http(clave):
    """Al final de cada caso: Postman y después los mismos pedidos por HTTP, muchos a la vez."""
    nombre = CASOS[clave][0]
    print()
    print(color(f"  ➜  Ahora como API real: en Postman, carpeta «Caso {clave} · {nombre}» (A y después B).", "cian", "negrita"))
    if AUTO:
        print(color(f"     Con pedidos HTTP a la vez:  py prueba_http.py {clave}", "gris"))
        return
    print(color("     Mientras mandás los pedidos, mirá la ventana de la API y el panel de la base.", "gris"))
    pausa("Enter cuando termines con Postman → los mismos pedidos por HTTP, muchos a la vez")
    print()
    with prueba_http.usar_api(API) as url:
        prueba_http.CASOS[clave](url)


# ==========================================================================
# El menú
# ==========================================================================

OPCIONES = [*CASOS, "6", "resumen", "t", "todos", "p"]


def correr(opcion):
    if opcion in CASOS:
        limpiar()
        CASOS[opcion][3]()
        parte_http(opcion)
    elif opcion in ("t", "todos"):
        for clave in CASOS:
            correr(clave)
            pausa("Enter para el siguiente caso")
        correr("resumen")
    elif opcion in ("6", "resumen"):
        limpiar()
        resumen()
    elif opcion == "p":
        if levantar_api():
            webbrowser.open(PANEL)
        else:
            linea_api(None)


def menu(estado_api):
    while True:
        limpiar()
        titulo("Demo · Grupo 2 · Idempotencia y concurrencia", "cian")
        linea_api(estado_api)
        print()
        for clave, (nombre, tema, col, _) in CASOS.items():
            print(f"   {color(clave, col, 'negrita')})  {nombre}  {color('· ' + tema, 'gris')}")
        print(f"   {color('6', 'gris', 'negrita')})  Resumen")
        print(f"   {color('t', 'cian', 'negrita')})  Todos seguidos")
        print(f"   {color('p', 'cian', 'negrita')})  Abrir el panel de la base en el navegador")
        print(f"   {color('0', 'gris', 'negrita')})  Salir")
        print()
        opcion = input(color("   Elegí una opción: ", "negrita")).strip().lower()
        if opcion in ("0", "q", "salir"):
            break
        if opcion not in OPCIONES:
            continue
        correr(opcion)
        print()
        pausa("Enter para volver al menú")


def main():
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    if argumentos and argumentos[0] not in OPCIONES:
        sys.exit(f"No existe la opción «{argumentos[0]}». Las que hay: {', '.join(OPCIONES)}.")
    estado_api = levantar_api()
    if estado_api == "levantada":
        webbrowser.open(PANEL)   # la primera vez abre también el panel de la base
    try:
        if argumentos:
            correr(argumentos[0])
        elif AUTO:
            correr("todos")
        else:
            menu(estado_api)
    except (KeyboardInterrupt, EOFError):
        print(color("\n  Demo terminada.", "gris"))


if __name__ == "__main__":
    main()
