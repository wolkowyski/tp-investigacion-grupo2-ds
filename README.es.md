<div align="center">

<img src="docs/img/banner.es.svg" alt="Idempotencia y concurrencia, paso a paso en la terminal. Ana y Beto leen la versión 0. El UPDATE de Ana cambia una fila y recibe un 201; el de Beto no cambia ninguna y recibe un 409" width="100%">

[English](README.md) &nbsp;|&nbsp; **Español**

**Qué pasa adentro de un servidor cuando un pedido llega dos veces, o cuando llegan dos juntos. Apretás Enter y ves cada paso.**

[![CI](https://img.shields.io/github/actions/workflow/status/wolkowyski/tp-investigacion-grupo2-ds/pruebas.yml?branch=main&style=flat-square&labelColor=141923&color=1f9e6c&label=CI)](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml)
[![Versión](https://img.shields.io/github/v/release/wolkowyski/tp-investigacion-grupo2-ds?style=flat-square&labelColor=141923&color=2587a8&label=versi%C3%B3n)](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases/latest)
![Dependencias: ninguna](https://img.shields.io/badge/dependencias-ninguna-b57614?style=flat-square&labelColor=141923)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-5f6880?style=flat-square&labelColor=141923)](LICENSE)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-141923?style=flat-square&logo=python&logoColor=4cc9f0)
![SQLite](https://img.shields.io/badge/SQLite-141923?style=flat-square&logo=sqlite&logoColor=f5b041)
![Docker](https://img.shields.io/badge/Docker-141923?style=flat-square&logo=docker&logoColor=6ea8fe)
![Postman](https://img.shields.io/badge/Postman-141923?style=flat-square&logo=postman&logoColor=ffa657)
![pytest](https://img.shields.io/badge/pytest-141923?style=flat-square&logo=pytest&logoColor=3ddc97)

[Los cinco casos](#los-cinco-casos) &nbsp;|&nbsp; [Ejecutarla](#ejecutarla) &nbsp;|&nbsp; [API y panel en vivo](#los-mismos-casos-como-api-real) &nbsp;|&nbsp; [Cómo funciona](#cómo-funciona) &nbsp;|&nbsp; [Límites](#decisiones-y-límites)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/demo.webp">
  <img src="docs/img/demo-anim.webp" alt="El caso 4 en la terminal. Sin control, Ana y Beto leen que Carlos está libre y los dos se lo quedan: dos reservas. Con la columna version los pasos son los mismos, pero el UPDATE de Beto cambia 0 filas y recibe un 409" width="100%">
</picture>

<sub>Una corrida real del caso 4.</sub>

</div>

| <img src="docs/img/icons/step.svg" alt="" width="44"><br>Un Enter, un paso | <img src="docs/img/icons/database.svg" alt="" width="44"><br>Una base real | <img src="docs/img/icons/threads.svg" alt="" width="44"><br>Después, hilos reales |
|---|---|---|
| Cada pedido tiene su columna, así que el orden en que se mezclan está siempre a la vista. | Cada paso ejecuta su SQL en SQLite. Al terminar cada parte se muestran las tablas como quedaron. | Las mismas funciones corren de nuevo con 10 a 50 pedidos a la vez y sin que nadie elija el orden. |

Es el trabajo de investigación del Grupo 2 para Desarrollo de Software (UTN FRRe, 2026). Cubre el tema 9, idempotencia y deduplicación, y el tema 10, condiciones de carrera y control de concurrencia. El escenario es una app de viajes: los pasajeros reservan conductores y a los conductores se les paga.

## Los cinco casos

Cada caso corre primero sin el mecanismo y después con él.

| | Caso | Sin el mecanismo | Con el mecanismo | Qué lo hace funcionar |
|:---:|---|---|---|---|
| <img src="docs/img/icons/idempotency.svg" alt="" width="36"> | **1. Idempotencia** | La app de Ana reintenta y Ana queda con 2 reservas | 1 reserva, y los dos intentos reciben la misma respuesta | La `Idempotency-Key` es `PRIMARY KEY` |
| <img src="docs/img/icons/deduplication.svg" alt="" width="36"> | **2. Deduplicación** | La cola entrega de nuevo un mensaje y a Carlos se le paga dos veces | La segunda entrega se reconoce y se descarta | El id del mensaje es `PRIMARY KEY` y se guarda en la misma transacción que el pago |
| <img src="docs/img/icons/race.svg" alt="" width="36"> | **3. Condición de carrera** | Dos acreditaciones se superponen y se pierde una | Se suman las dos | `saldo = saldo + ?`, que lee y escribe en una sola operación |
| <img src="docs/img/icons/version.svg" alt="" width="36"> | **4. Control de concurrencia** | Ana y Beto se quedan con el mismo conductor | Un `201` y un `409` | `UPDATE … WHERE id = ? AND version = ?` |
| <img src="docs/img/icons/together.svg" alt="" width="36"> | **5. Todo junto** | 4 pedidos, 4 reservas | 1 reserva, y nadie recibe dos respuestas distintas | El caso 1 envuelve al caso 4 |

### Por qué importa el orden

En el caso 3, acreditar un viaje lleva dos pasos: leer el saldo y escribir el nuevo. Si los dos viajes leen antes de que alguno escriba, el segundo pisa al primero.

<p align="center"><img src="docs/img/race.es.svg" alt="Uno después del otro, los viajes llevan el saldo de 10000 a 11500 y después a 13500. Al mismo tiempo, los dos leen 10000, uno escribe 11500 y el otro 12000, y se pierden 1500" width="720"></p>

<details>
<summary><b>Los casos 1, 2 y 3 en la terminal</b></summary>
<br>

**Caso 1.** El segundo intento encuentra la clave tomada, espera a que termine el primero y devuelve su respuesta.

<img src="docs/img/case-1.webp" alt="El segundo intento de Ana llega mientras corre el primero: la clave existe, espera y devuelve la misma reserva número 1" width="100%">

**Caso 2.** A la cola nunca le llegó la confirmación, así que entrega `msg-V17` otra vez. El segundo `INSERT` falla y no se paga nada.

<img src="docs/img/case-2.webp" alt="La cola entrega dos veces el mensaje msg-V17; la primera entrega paga 1500 y la segunda se descarta por duplicada" width="100%">

**Caso 3.** Los dos viajes leen $10000. El saldo final es $12000 y tendría que ser $13500.

<img src="docs/img/case-3.webp" alt="Las dos acreditaciones leen 10000; una escribe 11500 y la otra 12000, y se pierden 1500" width="100%">

</details>

### Los dos mecanismos a la vez

Un reintento es la *misma* intención que llega de nuevo, y lo resuelve la idempotencia. Dos pasajeros que quieren al mismo conductor son intenciones *distintas*, y solo una puede ganar. El caso 5 tiene los dos problemas, así que pone un mecanismo adentro del otro.

<p align="center"><img src="docs/img/together.es.svg" alt="Cuatro pedidos llegan a la Idempotency-Key. Los dos originales pasan al bloqueo optimista, donde uno recibe un 201 y el otro un 409. Los dos reintentos reciben la respuesta guardada, igual a la de su original" width="720"></p>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/case-5.webp">
  <img src="docs/img/case-5-anim.webp" alt="El caso 5 en cuatro columnas: los dos originales compiten por Carlos y después cada reintento recibe el 201 o el 409 de su original" width="100%">
</picture>

El `409` de Beto también se guarda. Si su app reintenta, recibe el mismo `409`, aunque para ese momento Carlos ya esté libre.

### Con hilos reales

Elegir el orden ayuda a explicar, pero puede parecer armado, así que cada caso termina con una comprobación donde nadie lo elige. Cada cuadrado es algo que quedó en la base.

<p align="center"><img src="docs/img/threads.es.svg" alt="Sin el mecanismo: 30 reservas, 10 pagos, 39 de 50 créditos perdidos, 11 reservas y 15 reservas. Con el mecanismo: 1 reserva, 1 pago, los 50 créditos, 1 reserva con 19 conflictos y 1 reserva" width="720"></p>

<details>
<summary><b>La corrida del gráfico</b></summary>
<br>

<img src="docs/img/threads.webp" alt="La salida de prueba_http.py con el resultado de los cinco casos, sin y con cada mecanismo" width="100%">

</details>

## Ejecutarla

Hace falta **Python 3.10 o más nuevo** y nada más, porque SQLite viene con Python.

```bash
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
python main.py
```

Elegí un caso en el menú y avanzá con Enter. En Windows el comando puede ser `py main.py`; ahí el programa además abre la API en otra ventana y el panel en el navegador.

| Comando | Qué hace |
|---|---|
| `python main.py 3` | Va directo al caso 3 |
| `python main.py todos` | Los cinco casos seguidos |
| `python main.py --auto` | Todo sin pausas, en 2 o 3 segundos |
| `python api.py` | La API HTTP y el panel |
| `python prueba_http.py 3` | El caso 3 por HTTP, con 50 pedidos a la vez |

<img src="docs/img/icons/docker.svg" alt="" width="24" align="top">&nbsp; **Con Docker**, sin instalar Python:

```bash
docker compose run --rm demo     # la demo en la terminal
docker compose up api            # la API, en http://localhost:5050
```

## Los mismos casos como API real

`python api.py` sirve las mismas funciones por HTTP en `http://127.0.0.1:5050`, solo con el `http.server` de Python. El panel, en `/panel`, muestra la base mientras llegan los pedidos:

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/panel.webp">
  <img src="docs/img/panel-anim.webp" alt="El panel recibe la reserva de Ana, su reintento, el pedido de Beto y un pago entregado dos veces. Las filas nuevas se iluminan en verde y los valores que cambian en ámbar, al lado del SQL de cada pedido" width="100%">
</picture>

Lee las cinco tablas de la base real cada 0,8 segundos e ilumina lo que cambió. Arriba separa el último pedido en cuatro etapas: el pedido, la lógica con su SQL, los cambios en la base y la respuesta.

| <img src="docs/img/panel-light.webp" alt="El panel con el tema claro" width="560"> | <img src="docs/img/panel-phone.webp" alt="El panel en un teléfono, con las cuatro etapas una debajo de la otra" width="230"> |
|:---:|:---:|
| Tema claro | En un teléfono |

<details>
<summary><b>Las mismas cuatro etapas en la terminal de la API</b></summary>
<br>

Es `msg-V17` cuando llega por segunda vez. El propio SQLite informa cada sentencia, con sus valores reales y el motivo por el que falló.

<img src="docs/img/log.webp" alt="Registro de POST /pagos: el INSERT del id falla con UNIQUE constraint failed, la transacción se deshace, la base no cambia y la API responde 200 con duplicado true" width="100%">

</details>

### Endpoints

| Caso | Sin el mecanismo | Con el mecanismo | Qué se ve |
|---|---|---|---|
| 1 | `POST /reservas/sin-idempotencia` | `POST /reservas` con `Idempotency-Key` | El reintento recibe el mismo `201` más `Idempotent-Replayed: true`. La clave con otros datos da `422`, y sin clave, `400` |
| 2 | `POST /pagos/sin-deduplicacion` | `POST /pagos` | La segunda entrega responde `"duplicado": true` y el saldo queda en $11500 |
| 3 | `POST /conductores/{id}/acreditar/sin-control` | `POST /conductores/{id}/acreditar` | De a uno los dos dan bien. La carrera aparece con `prueba_http.py 3` |
| 4 | `POST /asignaciones/sin-control` | `POST /asignaciones` | Ana recibe un `201`, Beto un `409`, y Carlos pasa de la versión 0 a la 1 |
| 5 | | `POST /reservas` con `Idempotency-Key` | Cada pasajero recibe la misma respuesta en todos sus intentos |

Para consultar están `GET /conductores`, `GET /conductores/{id}`, `GET /reservas` y `GET /reservas/{id}`. `POST /reset` deja la base como al principio.

```bash
curl -X POST http://127.0.0.1:5050/reservas \
  -H "Content-Type: application/json" -H "Idempotency-Key: ana-1" \
  -d '{"pasajero": "Ana", "conductor_id": 1}'
```

### Postman

<img src="docs/img/icons/postman.svg" alt="" width="24" align="top">&nbsp; Importá [`postman/Grupo2-demo.postman_collection.json`](postman/Grupo2-demo.postman_collection.json). Tiene una carpeta por caso, con las partes A y B, y cada carpeta empieza por reiniciar la base. Los 36 pedidos traen pruebas que se ponen en verde cuando la respuesta es la esperada, y la CI los corre con cada cambio.

Postman manda los pedidos de a uno, también en el Collection Runner. Por eso la carrera de los casos 3 y 4 necesita `prueba_http.py`.

> [!NOTE]
> En Windows, Hyper-V y Docker reservan rangos de puertos. Si el 5050 falla con `WinError 10013`, usá otro: `$env:PORT=6000; python api.py`, y cambiá `baseUrl` en Postman.

## Cómo funciona

Cada pedido es un generador de Python. Un `yield` marca un punto donde el pedido se pausa y donde, en un servidor real, otro podría meterse en el medio:

```python
def acreditar_ganancia(conductor_id, monto):
    with closing(conectar()) as con:
        nombre, saldo = con.execute("SELECT nombre, saldo FROM conductores "
                                    "WHERE id = ?", (conductor_id,)).fetchone()
        yield f"LEE el saldo de {nombre}: ${saldo}"

        nuevo = saldo + monto
        yield f"CALCULA ${saldo} + ${monto} = ${nuevo}"

        con.execute("UPDATE conductores SET saldo = ? WHERE id = ?",
                    (nuevo, conductor_id))
        yield f"ESCRIBE saldo = ${nuevo}"
```

El planificador decide quién avanza, como en un depurador. En el menú sigue un orden elegido para la explicación, un paso por Enter. En la comprobación, cada generador corre en su propio hilo con pausas chicas al azar. En la API corre de corrido. Las tres formas ejecutan la misma función, así que lo que explica la terminal es lo que hace la API.

<p align="center"><img src="docs/img/architecture.es.svg" alt="main.py usa consola; prueba_http.py y api.py usan web. Las dos llaman a las funciones de casos, que trabajan sobre infraestructura, con SQLite y el planificador" width="720"></p>

| Ruta | Qué tiene |
|---|---|
| [`main.py`](main.py), [`api.py`](api.py), [`prueba_http.py`](prueba_http.py) | Los tres comandos |
| [`casos/`](casos) | La lógica de cada caso, sin un solo `print`. Para leer el código, empezá por acá |
| [`consola/`](consola) | Colores, tablas, la línea de tiempo y el guion de cada caso |
| [`infraestructura/`](infraestructura) | La base (`db.py`) y el planificador (`planificador.py`) |
| [`web/`](web) | Rutas, servidor, registro de pedidos, cliente HTTP y `panel.html` |
| [`tests/`](tests), [`postman/`](postman) | Las pruebas automáticas y la colección de Postman |

<details>
<summary><b>La función y la línea clave de cada caso</b></summary>
<br>

| Caso | Sin | Con | Línea clave |
|---|---|---|---|
| 1 | `crear_reserva_sin_idempotencia` | `crear_reserva_con_idempotencia` | `INSERT INTO idempotencia …`, adentro de `con_idempotencia` |
| 2 | `procesar_sin_deduplicacion` | `procesar_con_deduplicacion` | `INSERT INTO mensajes_procesados …`, antes de pagar |
| 3 | `acreditar_ganancia` | `acreditar_ganancia_atomica` | `SET saldo = saldo + ?` |
| 4 | `asignar_sin_control` | `asignar_con_bloqueo_optimista` | `WHERE id = ? AND version = ?`, y después `rowcount == 0` |
| 5 | `asignar_sin_control` | `reservar` | `con_idempotencia(…, asignar_con_bloqueo_optimista(…))` |

</details>

## Qué cuesta cada técnica

| Técnica | A favor | En contra | Mejor no cuando |
|---|---|---|---|
| **Idempotency-Key** | Reintentar es seguro | Hay que guardar claves y respuestas, y purgarlas | El método ya es idempotente (`GET`, `PUT`, `DELETE`) o alcanza con un `UNIQUE` sobre los datos |
| **Deduplicación por id** | La cola puede entregar dos veces | La tabla de ids procesados no para de crecer | Un duplicado no molesta o los mensajes no tienen un id estable |
| **Operación atómica** | No hay hueco entre leer y escribir | Solo sirve si SQL puede hacer la cuenta | La decisión necesita lógica de la aplicación |
| **Bloqueo optimista** | Nadie espera; el conflicto se detecta al escribir | 19 de 20 pedidos reciben un `409` y el cliente tiene que manejarlo | Muchos compiten por la misma fila. Ahí conviene `SELECT … FOR UPDATE` |

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

Las 57 pruebas tardan unos 3 segundos. Corren cada caso con el mismo orden de la demo y también con hilos reales, y le mandan pedidos HTTP de verdad a la API. Cualquier warning cuenta como error, así que fallan si una conexión queda abierta. La CI las repite en Python 3.10 y 3.15, y después corre la demo, la API y la colección de Postman contra el contenedor de Docker.

## Decisiones y límites

- **SQLite escribe de a uno.** El bloqueo es de toda la base, algo que para una demo está bien y para un servicio es lento. El [proyecto hermano](https://github.com/wolkowyski/demo-idempotencia-concurrencia) muestra los mismos temas en PostgreSQL.
- **La base prefiere la velocidad a la durabilidad.** Usa WAL y no espera al disco, porque cada caso empieza por rehacerla. Una base real no debería hacerlo.
- **Las claves no vencen.** Si el primer pedido se cae antes de guardar su respuesta, los reintentos esperan unos 5 segundos y reciben un `409`, y esa clave queda tomada. Un sistema real les pone un vencimiento.
- **La API no pide contraseña.** `POST /reset` borra todo, así que tanto `api.py` como el contenedor escuchan solo en tu máquina.
- **La carrera no es determinista.** Cuánta plata se pierde en el caso 3 cambia en cada corrida, y una máquina muy rápida podría no perder nada. La versión paso a paso siempre pierde $1500.

<details>
<summary><b>Qué cambió desde la entrega</b></summary>
<br>

- Reutilizar una clave con otros datos en el caso 5 devolvía la primera respuesta. Ahora da `422`, como en el caso 1.
- Cada pedido dejaba abierta su conexión a SQLite.
- El código se separó en paquetes, y la lógica de idempotencia que repetían los casos 1 y 5 ahora es una sola función.
- La API rechaza los pedidos mal formados sin romper la conexión, y una segunda instancia ya no vacía la base de la primera.
- Correr todo sin pausas pasó de 11,3 a 2,4 segundos.

El detalle está en las [releases](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases).

</details>

## El proyecto hermano

[**demo-idempotencia-concurrencia**](https://github.com/wolkowyski/demo-idempotencia-concurrencia) lleva los mismos dos temas a una API REST con Java 21, Spring Boot y PostgreSQL. Bloquea con `SELECT … FOR UPDATE` donde este compara versiones, y su panel repite cada corrida en cámara lenta, con los pedidos dibujados como autos y los bloqueos como barreras. Este repo sirve más para entender los pasos, y aquel para verlos en PostgreSQL.

## Autores y licencia

Trabajo de investigación del **Grupo 2** para Desarrollo de Software, Ingeniería en Sistemas de Información, UTN Facultad Regional Resistencia, 2026. Este repositorio lo escribió [Braian Wolkowyski](https://github.com/wolkowyski), integrante del grupo.

[MIT](LICENSE) © 2026 Grupo 2, Desarrollo de Software, UTN FRRe
