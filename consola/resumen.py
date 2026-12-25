"""La pantalla final: los cinco casos en una tabla."""
from consola.pantalla import color, tabla, titulo

COLUMNAS = ["caso", "A)", "B)", "clave del mecanismo"]
FILAS = [
    ("1 Idempotencia", "sin clave: 2 reintentos → 2 reservas", "con Idempotency-Key: 1 reserva",
     "PRIMARY KEY sobre la clave"),
    ("2 Deduplicación", "sin dedup: se paga 2 veces", "con dedup: se paga 1 vez",
     "PRIMARY KEY sobre el id del mensaje"),
    ("3 Condición de carrera", "en serie: $13500 ✔", "a la vez: $12000 ✘",
     "leer y escribir separados"),
    ("4 Control de concurrencia", "sin control: doble asignación", "con versión: 1 éxito y 1 conflicto",
     "UPDATE … WHERE version = ?"),
    ("5 Todo junto", "sin nada: 4 reservas", "con los dos: 1 reserva, respuestas coherentes",
     "clave idempotente + version"),
]


def resumen():
    titulo("RESUMEN · los 5 casos", "verde")
    tabla("qué vimos", [dict(zip(COLUMNAS, f, strict=True)) for f in FILAS], COLUMNAS)
    print(color("  La idempotencia hace que la MISMA intención tenga un solo efecto.", "azul", "negrita"))
    print(color("  El control de concurrencia hace que intenciones DISTINTAS no se pisen.", "naranja", "negrita"))
    print()
