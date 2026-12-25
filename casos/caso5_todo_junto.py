"""
CASO 5 · TODO JUNTO (Tema 9 + Tema 10)

Escenario: Ana y Beto piden a Carlos al mismo tiempo, y la app de cada uno
reintenta (2 pedidos por pasajero, 4 en total).

  - La IDEMPOTENCIA (caso 1) agrupa los reintentos de cada pasajero: misma clave.
  - El BLOQUEO OPTIMISTA (caso 4) decide quién se queda con Carlos.

Y muestra por qué se necesitan los dos: la idempotencia sola, con pedidos en
paralelo, también necesita control de concurrencia (la PRIMARY KEY de la clave).
"""
from casos.caso1_idempotencia import con_idempotencia
from casos.caso4_control_concurrencia import asignar_con_bloqueo_optimista


def reservar(clave, pasajero, conductor_id):
    """Los dos mecanismos juntos."""
    yield f"recibe POST /reservas con clave {clave}"
    return (yield from con_idempotencia(                          # TEMA 9: la misma clave, un solo efecto
        clave, {"pasajero": pasajero, "conductor_id": conductor_id},
        asignar_con_bloqueo_optimista(pasajero, conductor_id)))   # TEMA 10: uno solo se queda con Carlos
