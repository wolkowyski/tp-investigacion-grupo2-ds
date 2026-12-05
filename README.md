# TP de Investigación · Grupo 2 · Desarrollo de Software · UTN FRRe 2026

**Tema 9:** Idempotencia y deduplicación
**Tema 10:** Condiciones de carrera y control de concurrencia

[![Pruebas](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml/badge.svg)](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Grupo 2** · [Braian Wolkowyski](https://github.com/wolkowyski)

> **Repositorio hermano:** [demo-idempotencia-concurrencia](https://github.com/wolkowyski/demo-idempotencia-concurrencia) muestra los mismos temas sobre una API REST real (Java 21, Spring Boot y PostgreSQL), con panel visual. Este repo es la versión por terminal en Python, pensada para explicar paso a paso.

Demo por terminal, paso a paso: 4 casos, cada uno **sin** y **con** el concepto, y un caso 5 con todo junto. Cada Enter ejecuta un paso real contra la base de datos y se ve en qué orden avanzan los pedidos.

Escenario de todos los casos: la plataforma de movilidad del TPI (pasajeros que reservan conductores, pagos a conductores).

![Caso 4: los mismos dos pedidos sin control (doble asignación) y con bloqueo optimista (un éxito y un conflicto)](docs/caso4-bloqueo-optimista.png)

*Salida real de `python main.py 4 --auto` (recortada): el mismo orden de pasos en A y en B; lo único que cambia es la condición del `UPDATE`.*

## Los casos

| Caso | Archivo | A) sin el concepto | B) con el concepto |
|---|---|---|---|
| 1 · Idempotencia | `caso1_idempotencia.py` | La app reintenta → 2 reservas | Idempotency-Key → 1 reserva y la misma respuesta para los 2 intentos |
| 2 · Deduplicación | `caso2_deduplicacion.py` | La cola reentrega el mensaje → se paga 2 veces | Se guarda el id del mensaje → la reentrega se descarta |
| 3 · Condición de carrera | `caso3_condicion_carrera.py` | Dos acreditaciones en serie → saldo correcto | Las mismas, intercaladas → se pierde una (actualización perdida) |
| 4 · Control de concurrencia | `caso4_control_concurrencia.py` | Ana y Beto piden a Carlos → doble asignación | Bloqueo optimista con versión → un éxito y un conflicto |
| 5 · Todo junto | `caso5_todo_junto.py` | Ana y Beto piden a Carlos y cada app reintenta → 4 reservas | Idempotencia + bloqueo optimista → 1 reserva, y cada pasajero recibe siempre la misma respuesta |

Cada caso termina con una **comprobación con hilos reales** (20 a 50 pedidos a la vez, sin pausas) para mostrar que el problema aparece solo y que la solución lo resuelve.

## Requisitos

Solo **Python 3.10 o superior**. No hay que instalar nada más: la base de datos es SQLite, que viene con Python.
(Para las pruebas automáticas y el linter: `pip install -r requirements-dev.txt`.)

## Cómo ejecutarla

### Opción 1: VS Code

1. Abrir la carpeta del proyecto en VS Code.
2. Abrir la terminal: **Terminal → Nueva terminal**.
3. Ejecutar:

```bash
python main.py
```

Aparece un menú: se elige el caso (1 a 5), `t` para todos seguidos o `6` para el resumen. Después, **Enter** para avanzar cada paso.

Atajos:

```bash
python main.py 1        # directo al caso 1 (también 2, 3, 4, 5)
python main.py todos    # los 5 casos seguidos
python main.py --auto   # todo sin pausas (para ensayar)
```

### Opción 2: en un contenedor (Docker)

```bash
docker compose run --rm demo
```

Construye la imagen la primera vez y abre la demo en la terminal. Se usa `run` (y no `up`) para que la terminal quede conectada y funcionen los Enter. Para ir directo a un caso: `docker compose run --rm demo python main.py 3`.

## Pruebas automáticas

```bash
pip install -r requirements-dev.txt     # pytest y ruff, con la versión fijada
python -m pytest -v
ruff check .
```

Son 16 pruebas: cada caso se prueba con el mismo orden intercalado de la demo y con hilos reales. Las pruebas tratan cualquier warning como error, así que también fallan si una conexión a SQLite queda sin cerrar.

GitHub Actions corre las pruebas, ruff y la demo completa sin pausas con Python 3.10 (el mínimo) y 3.15, y la demo dentro del contenedor de Docker.

## Cómo está armado el código

| Archivo | Qué tiene |
|---|---|
| `main.py` | Menú y resumen |
| `caso1_…` a `caso5_…` | Arriba, **la lógica** que se explica (las funciones sin/con cada concepto). Abajo, la demo (solo textos y pantallas) |
| `planificador.py` | Cómo se ejecutan los pedidos: paso a paso con Enter, o en hilos reales |
| `db.py` | La base SQLite y sus tablas |
| `consola.py` | Colores, tablas y la línea de tiempo en columnas (solo presentación) |

```mermaid
sequenceDiagram
    participant Ana as Pedido de Ana
    participant DB as SQLite
    participant Beto as Pedido de Beto
    Ana->>DB: SELECT disponible, version (lee version = 0)
    Beto->>DB: SELECT disponible, version (lee version = 0)
    Ana->>DB: UPDATE … WHERE id = 1 AND version = 0
    DB-->>Ana: 1 fila: version pasa a 1, reserva #1 (201)
    Beto->>DB: UPDATE … WHERE id = 1 AND version = 0
    DB-->>Beto: 0 filas: otro ganó antes (409)
```

**Por qué los pedidos tienen `yield`:** cada pedido es una función generadora. Cada `yield` es un punto donde el pedido se pausa y donde, en un sistema real, otro pedido podría meterse en el medio. Eso permite elegir el orden y ver el intercalado paso a paso. Las operaciones contra la base son reales; lo único que se controla es el orden, como en un depurador. La comprobación con hilos reales muestra lo mismo sin controlar nada.

## Las funciones a mostrar en cada caso

| Caso | Sin | Con | La línea clave |
|---|---|---|---|
| 1 | `crear_reserva_sin_idempotencia` | `crear_reserva_con_idempotencia` | `INSERT INTO idempotencia …` (la clave es PRIMARY KEY) |
| 2 | `procesar_sin_deduplicacion` | `procesar_con_deduplicacion` | `INSERT INTO mensajes_procesados …` en la misma transacción que el pago |
| 3 | `acreditar_ganancia` (en serie) | `acreditar_ganancia` (intercalada) | leer → calcular → escribir separados; la solución, `saldo = saldo + ?` |
| 4 | `asignar_sin_control` | `asignar_con_bloqueo_optimista` | `UPDATE … WHERE id = ? AND version = ?` y `rowcount == 0` |
| 5 | `asignar_sin_control` | `reservar` | `yield from asignar_con_bloqueo_optimista(...)` dentro de la lógica de idempotencia |

## Cambios respecto de la entrega

- **Caso 5:** reutilizar una clave con otros datos devolvía la respuesta del primer pedido: a quien ahora pedía a Diana se le decía que tenía la reserva de Carlos. Ahora se rechaza con 422, igual que en el caso 1 (con prueba).
- **Conexiones:** cada pedido abría una conexión a SQLite y no la cerraba. Desde Python 3.13 eso avisa con `ResourceWarning` (más de 600 en una corrida de la demo). Ahora cada función usa `with closing(conectar()) as con:`.
- Se agregaron ruff, las dependencias de desarrollo fijadas, Python 3.15 en las pruebas y la prueba del contenedor.

## Límites

- Es una demo para explicar los conceptos, no un servidor: los "endpoints" son funciones y la base es SQLite, que serializa las escrituras de toda la base. Con PostgreSQL y una API real, los mismos casos están en el [repositorio hermano](https://github.com/wolkowyski/demo-idempotencia-concurrencia).
- La idempotencia no tiene vencimiento: las claves se guardan para siempre, y si el primer pedido se cayera después de guardar la clave y antes de guardar la respuesta, los reintentos esperarían indefinidamente. Un sistema real le pone un tiempo de expiración a la clave.
- La comprobación con hilos del caso 3 no es determinista: cuánto saldo se pierde cambia de una corrida a otra (de eso se trata).

## Licencia

[MIT](LICENSE).

---

Parte del portafolio de [Braian Wolkowyski](https://github.com/wolkowyski).
