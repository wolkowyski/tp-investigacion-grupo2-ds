"""
Registro de la API: qué pasó dentro de cada pedido HTTP.

De cada pedido guarda la función del caso que se ejecutó, sus pasos (los mismos
`yield` que se ven en main.py), cada sentencia SQL real con su resultado y qué
filas cambiaron. Con eso, bloque.py lo imprime en la terminal y panel.html lo
dibuja en el navegador.

El SQL lo informa el propio SQLite (db.observador_sql), con los valores reales.
Los cambios salen de comparar las tablas antes y después del pedido.
"""
import threading
import time
from collections import deque
from contextlib import closing, contextmanager
from pathlib import Path

from infraestructura import db

# --------------------------------------------------------------------------
# Captura de lo que pasa DENTRO de un pedido (cada pedido corre en su hilo)
# --------------------------------------------------------------------------

_hilo = threading.local()


@contextmanager
def captura():
    """Mientras dura el bloque, junta en una lista lo que anota este hilo."""
    _hilo.eventos = []
    try:
        yield _hilo.eventos
    finally:
        _hilo.eventos = None


def anotar(tipo, *datos):
    """tipo: "funcion" (nombre y archivo), "paso" (el texto de un yield), "sql" (una sentencia),
    "filas" (cuántas tocó) o "error" (por qué falló)."""
    eventos = getattr(_hilo, "eventos", None)
    if eventos is not None:
        eventos.append([tipo, *datos])


def _anotar_sql(tipo, dato):
    anotar(tipo, " ".join(dato.split()) if tipo == "sql" else dato)


db.observador_sql = _anotar_sql   # SQLite nos avisa cada sentencia que ejecuta y su resultado


# --------------------------------------------------------------------------
# La base antes y después: qué filas cambiaron
# --------------------------------------------------------------------------

def foto():
    """Todas las filas de todas las tablas (son pocas), por clave primaria: la primera columna."""
    with closing(db.conectar()) as con:
        return {t: {f[0]: dict(f) for f in con.execute(f"SELECT * FROM {t}")} for t in db.TABLAS}


def cambios(antes, despues):
    """Las diferencias entre dos fotos."""
    resultado = []

    def anotar_cambio(tabla, tipo, clave, fila, **extra):
        resultado.append({"tabla": tabla, "tipo": tipo, "pk": next(iter(fila)), "clave": clave, "fila": fila, **extra})

    for tabla in db.TABLAS:
        viejas, nuevas = antes[tabla], despues[tabla]
        for clave, fila in nuevas.items():
            if clave not in viejas:
                anotar_cambio(tabla, "INSERT", clave, fila)
            elif fila != viejas[clave]:
                distintas = {c: [viejas[clave][c], v] for c, v in fila.items() if viejas[clave][c] != v}
                anotar_cambio(tabla, "UPDATE", clave, fila, columnas=distintas)
        for clave, fila in viejas.items():
            if clave not in nuevas:
                anotar_cambio(tabla, "DELETE", clave, fila)
    return resultado


# --------------------------------------------------------------------------
# Los últimos pedidos y el estado que dibuja el panel
# --------------------------------------------------------------------------

_cerrojo = threading.Lock()
_historial = deque(maxlen=60)
_contador = 0


def guardar(pedido):
    """Numera el pedido, le pone la hora y lo suma al historial."""
    global _contador
    with _cerrojo:
        _contador += 1
        pedido = {"numero": _contador, "hora": time.strftime("%H:%M:%S"), **pedido}
        _historial.appendleft(pedido)
    return pedido


def estado():
    """Las tablas, leídas de la base real con PRAGMA y SELECT, y los últimos pedidos."""
    with closing(db.conectar()) as con:
        tablas = [{
            "nombre": t,
            "sql": f"SELECT * FROM {t}",
            "columnas": [{"nombre": c["name"], "tipo": c["type"], "pk": bool(c["pk"])}
                         for c in con.execute(f"PRAGMA table_info({t})")],
            "filas": [dict(f) for f in con.execute(f"SELECT * FROM {t}")],
        } for t in db.TABLAS]
    with _cerrojo:
        return {"base": Path(db.RUTA).name, "contador": _contador, "tablas": tablas, "pedidos": list(_historial)}
