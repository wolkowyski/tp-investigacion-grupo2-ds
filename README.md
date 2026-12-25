<div align="center">

<img src="docs/img/banner.en.svg" alt="Idempotency and concurrency, one step at a time in the terminal. Ana and Beto both read version 0. Ana's UPDATE changes one row and gets a 201; Beto's changes none and gets a 409" width="100%">

**English** &nbsp;|&nbsp; [Español](README.es.md)

**What happens inside a server when a request arrives twice, or when two arrive together. You press Enter and watch each step.**

[![CI](https://img.shields.io/github/actions/workflow/status/wolkowyski/tp-investigacion-grupo2-ds/pruebas.yml?branch=main&style=flat-square&labelColor=141923&color=1f9e6c&label=CI)](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml)
[![Release](https://img.shields.io/github/v/release/wolkowyski/tp-investigacion-grupo2-ds?style=flat-square&labelColor=141923&color=2587a8&label=release)](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases/latest)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-b57614?style=flat-square&labelColor=141923)
[![License: MIT](https://img.shields.io/badge/license-MIT-5f6880?style=flat-square&labelColor=141923)](LICENSE)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-141923?style=flat-square&logo=python&logoColor=4cc9f0)
![SQLite](https://img.shields.io/badge/SQLite-141923?style=flat-square&logo=sqlite&logoColor=f5b041)
![Docker](https://img.shields.io/badge/Docker-141923?style=flat-square&logo=docker&logoColor=6ea8fe)
![Postman](https://img.shields.io/badge/Postman-141923?style=flat-square&logo=postman&logoColor=ffa657)
![pytest](https://img.shields.io/badge/pytest-141923?style=flat-square&logo=pytest&logoColor=3ddc97)

[The five cases](#the-five-cases) &nbsp;|&nbsp; [Run it](#run-it) &nbsp;|&nbsp; [API and live panel](#the-same-cases-as-a-real-api) &nbsp;|&nbsp; [How it works](#how-it-works) &nbsp;|&nbsp; [Limits](#decisions-and-limits)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/demo.webp">
  <img src="docs/img/demo-anim.webp" alt="Case 4 in the terminal. Without control, Ana and Beto both read that Carlos is free and both get him: two bookings. With the version column the steps are the same, but Beto's UPDATE changes 0 rows and gets a 409" width="100%">
</picture>

<sub>A real run of case 4. The program speaks Spanish: <i>pedido</i> is a request, <i>reserva</i> a booking and <i>saldo</i> a balance.</sub>

</div>

| <img src="docs/img/icons/step.svg" alt="" width="44"><br>One Enter, one step | <img src="docs/img/icons/database.svg" alt="" width="44"><br>A real database | <img src="docs/img/icons/threads.svg" alt="" width="44"><br>Then, real threads |
|---|---|---|
| Each request has its own column, so the order in which they mix is always in sight. | Every step runs its SQL on SQLite. After each part, the tables are printed as they are. | The same functions run again with 10 to 50 requests at once and nobody choosing the order. |

This is the research project of Group 2 for *Desarrollo de Software* (Software Development, UTN FRRe, 2026). It covers topic 9, idempotency and deduplication, and topic 10, race conditions and concurrency control. The setting is a ride app: riders book drivers, and drivers get paid.

## The five cases

Each case runs first without the mechanism and then with it.

| | Case | Without it | With it | What makes it work |
|:---:|---|---|---|---|
| <img src="docs/img/icons/idempotency.svg" alt="" width="36"> | **1. Idempotency** | Ana's app retries and Ana ends up with 2 bookings | 1 booking, and both tries get the same answer | The `Idempotency-Key` is a `PRIMARY KEY` |
| <img src="docs/img/icons/deduplication.svg" alt="" width="36"> | **2. Deduplication** | The queue delivers a message again and Carlos is paid twice | The second delivery is recognized and dropped | The message id is a `PRIMARY KEY`, saved in the same transaction as the payment |
| <img src="docs/img/icons/race.svg" alt="" width="36"> | **3. Race condition** | Two credits overlap and one is lost | Both are added | `saldo = saldo + ?`, read and written in one operation |
| <img src="docs/img/icons/version.svg" alt="" width="36"> | **4. Concurrency control** | Ana and Beto both get the same driver | One `201` and one `409` | `UPDATE … WHERE id = ? AND version = ?` |
| <img src="docs/img/icons/together.svg" alt="" width="36"> | **5. All together** | 4 requests, 4 bookings | 1 booking, and nobody gets two different answers | Case 1 wrapped around case 4 |

### Why the order matters

In case 3, crediting a trip takes two steps: read the balance and write the new one. If both trips read before either writes, the second overwrites the first.

<p align="center"><img src="docs/img/race.en.svg" alt="One after the other, the trips take the balance from 10000 to 11500 and then to 13500. At the same time, both read 10000, one writes 11500 and the other 12000, so 1500 are lost" width="720"></p>

<details>
<summary><b>Cases 1, 2 and 3 in the terminal</b></summary>
<br>

**Case 1.** The second try finds the key taken, waits for the first one to finish and returns its answer.

<img src="docs/img/case-1.webp" alt="Ana's second try arrives while the first is running: the key exists, it waits, and it returns the same booking number 1" width="100%">

**Case 2.** The queue never got the confirmation, so it delivers `msg-V17` again. The second `INSERT` fails and nothing is paid.

<img src="docs/img/case-2.webp" alt="The queue delivers message msg-V17 twice; the first delivery pays 1500 and the second is dropped as a duplicate" width="100%">

**Case 3.** Both trips read $10000. The final balance is $12000 when it should be $13500.

<img src="docs/img/case-3.webp" alt="Both credits read 10000; one writes 11500 and the other 12000, and 1500 are lost" width="100%">

</details>

### Both mechanisms at once

A retry is the *same* intention arriving again, and idempotency answers it. Two riders who want one driver are *different* intentions, and only one can win. Case 5 has both problems, so it puts one mechanism inside the other.

<p align="center"><img src="docs/img/together.en.svg" alt="Four requests reach the Idempotency-Key. The two originals go on to the optimistic lock, where one gets a 201 and the other a 409. The two retries get the stored response, the same as their original" width="720"></p>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/case-5.webp">
  <img src="docs/img/case-5-anim.webp" alt="Case 5 in four columns: the two originals compete for Carlos, then both retries get back the 201 and the 409 of their original" width="100%">
</picture>

Beto's `409` is stored too. If his app retries, it gets the same `409` even if Carlos is free again by then.

### With real threads

Choosing the order helps to explain, but it can look staged, so every case ends with a check where nobody chooses it. Each square is something that was left in the database.

<p align="center"><img src="docs/img/threads.en.svg" alt="Without the mechanism: 30 bookings, 10 payments, 39 of 50 credits lost, 11 bookings and 15 bookings. With it: 1 booking, 1 payment, all 50 credits, 1 booking with 19 conflicts and 1 booking" width="720"></p>

<details>
<summary><b>The run behind the chart</b></summary>
<br>

<img src="docs/img/threads.webp" alt="Output of prueba_http.py with the result of the five cases, without and with each mechanism" width="100%">

</details>

## Run it

You need **Python 3.10 or later** and nothing else, because SQLite comes with Python.

```bash
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
python main.py
```

Choose a case in the menu and press Enter to advance. On Windows the command may be `py main.py`; there, the program also opens the API in a second window and the panel in the browser.

| Command | What it does |
|---|---|
| `python main.py 3` | Goes straight to case 3 |
| `python main.py todos` | The five cases in a row |
| `python main.py --auto` | Everything without pauses, in 2 or 3 seconds |
| `python api.py` | The HTTP API and the panel |
| `python prueba_http.py 3` | Case 3 over HTTP, with 50 requests at once |

<img src="docs/img/icons/docker.svg" alt="" width="24" align="top">&nbsp; **With Docker**, without installing Python:

```bash
docker compose run --rm demo     # the terminal demo
docker compose up api            # the API, on http://localhost:5050
```

## The same cases as a real API

`python api.py` serves the same functions over HTTP on `http://127.0.0.1:5050`, using only Python's `http.server`. The panel at `/panel` shows the database while the requests arrive:

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/panel.webp">
  <img src="docs/img/panel-anim.webp" alt="The panel receives Ana's booking, her retry, Beto's request and a payment delivered twice. New rows light up in green and changed values in amber, next to the SQL of each request" width="100%">
</picture>

It reads the five tables from the real database every 0.8 seconds and lights up what changed. Above them it splits the last request into four stages: the request, the logic with its SQL, the changes in the database and the response.

| <img src="docs/img/panel-light.webp" alt="The panel with the light theme" width="560"> | <img src="docs/img/panel-phone.webp" alt="The panel on a phone, with the four stages one below the other" width="230"> |
|:---:|:---:|
| Light theme | On a phone |

<details>
<summary><b>The same four stages in the API's terminal</b></summary>
<br>

This is `msg-V17` arriving for the second time. SQLite itself reports each statement, with its real values and the reason it failed.

<img src="docs/img/log.webp" alt="Log of POST /pagos: the INSERT of the message id fails with UNIQUE constraint failed, the transaction rolls back, the database does not change and the API answers 200 with duplicado true" width="100%">

</details>

### Endpoints

The routes are in Spanish: *reservas* are bookings, *pagos* payments, *conductores* drivers and *asignaciones* assignments.

| Case | Without the mechanism | With it | What you see |
|---|---|---|---|
| 1 | `POST /reservas/sin-idempotencia` | `POST /reservas` with `Idempotency-Key` | The retry gets the same `201` plus `Idempotent-Replayed: true`. The key with other data gets a `422`, and no key a `400` |
| 2 | `POST /pagos/sin-deduplicacion` | `POST /pagos` | The second delivery answers `"duplicado": true` and the balance stays at $11500 |
| 3 | `POST /conductores/{id}/acreditar/sin-control` | `POST /conductores/{id}/acreditar` | One by one both are right. The race shows up with `prueba_http.py 3` |
| 4 | `POST /asignaciones/sin-control` | `POST /asignaciones` | Ana gets a `201`, Beto a `409`, and Carlos goes from version 0 to 1 |
| 5 | | `POST /reservas` with `Idempotency-Key` | Each rider gets the same answer on every try |

To look around there are `GET /conductores`, `GET /conductores/{id}`, `GET /reservas` and `GET /reservas/{id}`. `POST /reset` puts the database back as it was.

```bash
curl -X POST http://127.0.0.1:5050/reservas \
  -H "Content-Type: application/json" -H "Idempotency-Key: ana-1" \
  -d '{"pasajero": "Ana", "conductor_id": 1}'
```

### Postman

<img src="docs/img/icons/postman.svg" alt="" width="24" align="top">&nbsp; Import [`postman/Grupo2-demo.postman_collection.json`](postman/Grupo2-demo.postman_collection.json). It has one folder per case, with parts A and B, and each folder starts by resetting the database. The 36 requests carry tests that turn green when the answer is the expected one, and the CI runs them on every change.

Postman sends requests one at a time, even in the Collection Runner. That is why the race in cases 3 and 4 needs `prueba_http.py`.

> [!NOTE]
> On Windows, Hyper-V and Docker reserve ranges of ports. If 5050 fails with `WinError 10013`, use another one: `$env:PORT=6000; python api.py`, and change `baseUrl` in Postman.

## How it works

Each request is a Python generator. A `yield` marks a point where the request pauses and where, on a real server, another one could get in between:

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

The scheduler decides who moves next, much like a debugger. In the menu it follows an order chosen for the explanation, one step per Enter. In the check, each generator runs in its own thread with small random pauses. In the API it runs straight through. The three ways execute the same function, so what the terminal explains is what the API does.

<p align="center"><img src="docs/img/architecture.en.svg" alt="main.py uses consola; prueba_http.py and api.py use web. Both call the functions in casos, which work on infraestructura, with SQLite and the scheduler" width="720"></p>

| Path | What it holds |
|---|---|
| [`main.py`](main.py), [`api.py`](api.py), [`prueba_http.py`](prueba_http.py) | The three commands |
| [`casos/`](casos) | The logic of each case, without a single `print`. Start here to read the code |
| [`consola/`](consola) | Colors, tables, the timeline and the script of each case |
| [`infraestructura/`](infraestructura) | The database (`db.py`) and the scheduler (`planificador.py`) |
| [`web/`](web) | Routes, server, request log, HTTP client and `panel.html` |
| [`tests/`](tests), [`postman/`](postman) | Automatic tests and the Postman collection |

<details>
<summary><b>The function and the key line of each case</b></summary>
<br>

| Case | Without | With | Key line |
|---|---|---|---|
| 1 | `crear_reserva_sin_idempotencia` | `crear_reserva_con_idempotencia` | `INSERT INTO idempotencia …`, inside `con_idempotencia` |
| 2 | `procesar_sin_deduplicacion` | `procesar_con_deduplicacion` | `INSERT INTO mensajes_procesados …`, before paying |
| 3 | `acreditar_ganancia` | `acreditar_ganancia_atomica` | `SET saldo = saldo + ?` |
| 4 | `asignar_sin_control` | `asignar_con_bloqueo_optimista` | `WHERE id = ? AND version = ?`, then `rowcount == 0` |
| 5 | `asignar_sin_control` | `reservar` | `con_idempotencia(…, asignar_con_bloqueo_optimista(…))` |

</details>

## What each technique costs

| Technique | In its favor | Against it | Better not when |
|---|---|---|---|
| **Idempotency-Key** | Retrying is safe | Keys and answers have to be stored and purged | The method is already idempotent (`GET`, `PUT`, `DELETE`), or a `UNIQUE` on the data is enough |
| **Deduplication by id** | The queue can deliver twice | The table of processed ids keeps growing | A duplicate does no harm, or messages have no stable id |
| **Atomic operation** | No gap between reading and writing | Only works if SQL can do the calculation | The decision needs application logic |
| **Optimistic lock** | Nobody waits; the conflict is found on writing | 19 of 20 requests get a `409` and the client has to handle it | Many compete for the same row. There, `SELECT … FOR UPDATE` fits better |

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

The 57 tests take about 3 seconds. They run each case in the same order as the demo and also with real threads, and send real HTTP requests to the API. Any warning counts as an error, so a connection left open makes them fail. The CI repeats them on Python 3.10 and 3.15, and then runs the demo, the API and the Postman collection against the Docker container.

## Decisions and limits

- **SQLite writes one at a time.** The lock covers the whole database, which is fine for a demo and slow for a service. The [sister project](https://github.com/wolkowyski/demo-idempotencia-concurrencia) shows the same topics on PostgreSQL.
- **The database favors speed over durability.** It uses WAL and does not wait for the disk, because every case starts by rebuilding it. A real one should not do that.
- **Keys never expire.** If the first request dies before storing its answer, the retries wait about 5 seconds and get a `409`, and that key stays taken. A real system gives keys an expiry time.
- **The API has no login.** `POST /reset` deletes everything, so both `api.py` and the container listen only on your own machine.
- **The race is not deterministic.** How much money is lost in case 3 changes on every run, and a fast enough machine could lose none. The step-by-step version always loses $1500.

<details>
<summary><b>What changed since it was handed in</b></summary>
<br>

- Reusing a key with other data in case 5 returned the first answer. Now it gets a `422`, as in case 1.
- Every request left its SQLite connection open.
- The code was split into packages, and the idempotency logic that cases 1 and 5 repeated is now one function.
- The API rejects malformed requests without breaking the connection, and a second instance no longer empties the first one's database.
- Running everything without pauses went from 11.3 to 2.4 seconds.

The [releases](https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases) have the details.

</details>

## The sister project

[**demo-idempotencia-concurrencia**](https://github.com/wolkowyski/demo-idempotencia-concurrencia) takes the same two topics to a REST API with Java 21, Spring Boot and PostgreSQL. It locks with `SELECT … FOR UPDATE` where this one compares versions, and its panel replays each run in slow motion, with the requests drawn as cars and the locks as barriers. This repo is the better place to understand the steps, and that one to see them under PostgreSQL.

## Authors and license

Research project by **Group 2** for *Desarrollo de Software*, Information Systems Engineering, UTN Facultad Regional Resistencia, 2026. This repository was written by [Braian Wolkowyski](https://github.com/wolkowyski), member of the group.

[MIT](LICENSE) © 2026 Grupo 2, Desarrollo de Software, UTN FRRe
