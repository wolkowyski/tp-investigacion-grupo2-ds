<div align="center">

<img src="docs/img/logo.svg" alt="Two requests that take turns, one step each" width="120">

# Idempotency and concurrency, step by step

**What happens inside a server when a request arrives twice, or when two arrive together.**

Press Enter and one request moves one step, against a real SQLite database.<br>It runs in the terminal, with Python and nothing to install.

<a href="#on-windows"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/en/download-windows-dark.svg"><img src="docs/img/en/download-windows-light.svg" alt="Run on Windows" height="46"></picture></a>
<a href="#on-linux-and-macos"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/en/download-linux-dark.svg"><img src="docs/img/en/download-linux-light.svg" alt="Run on Linux" height="46"></picture></a>

<a href="https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases/latest"><img src="https://img.shields.io/github/v/release/wolkowyski/tp-investigacion-grupo2-ds?style=flat-square&color=2f81f7&label=version" alt="version"></a>
<a href="https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml"><img src="https://img.shields.io/github/actions/workflow/status/wolkowyski/tp-investigacion-grupo2-ds/pruebas.yml?branch=main&style=flat-square&label=tests" alt="tests"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-6e7681?style=flat-square" alt="license: MIT"></a>

<img src="https://img.shields.io/badge/Python%203.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
<img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/JavaScript-8A6100?style=flat-square&logo=javascript&logoColor=white" alt="JavaScript">
<img src="https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="pytest">
<img src="https://img.shields.io/badge/Postman-FF6C37?style=flat-square&logo=postman&logoColor=white" alt="Postman">
<img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker">
<img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions">

**English** · [Español](README.es.md)

[The problem](#-the-problem) &nbsp;·&nbsp;
[What it does](#-what-it-does) &nbsp;·&nbsp;
[Installation](#-installation) &nbsp;·&nbsp;
[The five cases](#-the-five-cases) &nbsp;·&nbsp;
[How it works](#-how-it-works) &nbsp;·&nbsp;
[Limits](#-limits) &nbsp;·&nbsp;
[Context](#-context)

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/demo-phone.webp">
  <img src="docs/img/demo.webp" alt="Case 4 in the terminal. Without control, Ana and Beto both read that Carlos is free and both take him: two bookings. With the version column the steps are the same, but Beto's UPDATE changes 0 rows and he gets a 409" width="100%">
</picture>

<sub>Case 4, a real run: two people ask for the same driver, first without control and then with it. The demo is in Spanish.</sub>

</div>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/problem-dark.svg"><img src="docs/img/icons/problem-light.svg" alt="" width="26" align="absmiddle"></picture> The problem

In a ride app, passengers book drivers and drivers get paid. Two things go wrong there, and neither one shows an error:

| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/branch-dark.svg"><img src="docs/img/icons/branch-light.svg" alt="" width="36" align="absmiddle"></picture><br>The same thing arrives twice | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/activity-dark.svg"><img src="docs/img/icons/activity-light.svg" alt="" width="36" align="absmiddle"></picture><br>Two things arrive together |
|:---:|:---:|
| The answer is lost and the app tries again, or a queue delivers a message again. Ana ends up with two bookings, and Carlos is paid twice. | Each request reads before the other one writes. Two people get the same driver, or a payment disappears from the balance. |

Reading the code does not show it: every line is right, and it fails only when the steps of two requests mix in a certain order. That order is what this demo puts on the screen.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/what-dark.svg"><img src="docs/img/icons/what-light.svg" alt="" width="26" align="absmiddle"></picture> What it does

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/en/race-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/en/race-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/en/race-dark.svg">
  <img src="docs/img/en/race-light.svg" alt="One after the other, both trips leave the balance at 13500. At the same time, both read 10000, the second one writes over the first and 1500 are lost" width="100%">
</picture>

1. **One Enter, one step.** Each request has its own column, so you see who moved and what the other one had already read.
2. **Without, and then with.** Each case runs first without the mechanism, and then the same steps in the same order with it. The tables of the database appear at the end of each part.
3. **Real threads.** The same functions run again with 10 to 50 requests at once and nobody choosing the order, to show that the problem was not staged.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/install-dark.svg"><img src="docs/img/icons/install-light.svg" alt="" width="26" align="absmiddle"></picture> Installation

You need [Python](https://www.python.org/downloads/) 3.10 or newer. SQLite comes with it.

### On Windows

```powershell
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
py main.py
```

It also opens the API in another window and its panel in the browser.

### On Linux and macOS

```bash
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
python3 main.py
```

For the API and the panel, run `python3 api.py` in another terminal.

<details>
<summary><b>More commands, and Docker</b></summary>

| What it does | Command |
|---|---|
| Straight to case 3 | `python main.py 3` |
| The five cases in a row | `python main.py todos` |
| Everything without pauses, in 2 or 3 seconds | `python main.py --auto` |
| The API and the panel | `python api.py` |
| Case 3 by HTTP, with 50 requests at once | `python prueba_http.py 3` |

With Docker, without installing Python:

```bash
docker compose run --rm demo     # the demo in the terminal
docker compose up api            # the API, on http://localhost:5050
```

On Windows, Hyper-V and Docker reserve ranges of ports. If 5050 fails with `WinError 10013`, use another one: `$env:PORT=6000; py api.py`, and change `baseUrl` in Postman.

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/features-dark.svg"><img src="docs/img/icons/features-light.svg" alt="" width="26" align="absmiddle"></picture> The five cases

| Without the mechanism | What fixes it |
|---|---|
| **1. Idempotency**<br>The app tries again and Ana has 2 bookings | The `Idempotency-Key` is a `PRIMARY KEY`, so the retry gets the first answer |
| **2. Deduplication**<br>The queue repeats a message and Carlos is paid twice | The id of the message is saved in the same transaction as the payment |
| **3. Race condition**<br>Two credits overlap and one is lost | `saldo = saldo + ?` reads and writes in one operation |
| **4. Concurrency control**<br>Ana and Beto get the same driver | `WHERE id = ? AND version = ?` gives one `201` and one `409` |
| **5. All together**<br>4 requests, 4 bookings | Case 1 around case 4: 1 booking |

<details>
<summary><b>Case 1 in the terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-1-phone.webp">
  <img src="docs/img/case-1.webp" alt="Ana's second try arrives while the first one is running: the key exists, it waits and returns the same booking number 1" width="100%">
</picture>

</details>

<details>
<summary><b>Case 2 in the terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-2-phone.webp">
  <img src="docs/img/case-2.webp" alt="The queue delivers the message msg-V17 twice; the first delivery pays 1500 and the second one is dropped as a duplicate" width="100%">
</picture>

</details>

<details>
<summary><b>Case 3 in the terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-3-phone.webp">
  <img src="docs/img/case-3.webp" alt="Both credits read 10000; one writes 11500, the other one writes 12000, and 1500 are lost" width="100%">
</picture>

</details>

### Is one of the two enough?

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/en/together-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/en/together-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/en/together-dark.svg">
  <img src="docs/img/en/together-light.svg" alt="Four requests reach the Idempotency-Key. The two originals go on to the optimistic lock, where Ana gets a 201 and Beto a 409. Each retry gets the stored answer of its original" width="100%">
</picture>

No. A retry is the *same* intention that arrives again, and the key recognizes it. Two people who want the same driver are *different* intentions, and only one can win. Case 5 has both, so it puts one mechanism inside the other. Beto's `409` is stored too: if his app tries again it gets the same `409`, even if Carlos is free by then.

### Does it happen when nobody chooses the order?

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/en/threads-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/en/threads-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/en/threads-dark.svg">
  <img src="docs/img/en/threads-light.svg" alt="Without the mechanism: 30 bookings, 10 payments, 43 of 50 credits lost, 6 bookings and 15 bookings. With it: 1 booking, 1 payment, the 50 credits, 1 booking and 1 booking" width="100%">
</picture>

Yes. This is one run of `prueba_http.py`, which sends real HTTP requests at once. Each square is something left in the database. The losses of cases 3 and 4 change every time; the results with the mechanism do not.

### Can I watch the database change?

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/panel-phone.webp">
  <img src="docs/img/panel.webp" alt="The panel gets Ana's booking, her retry, Beto's request and a payment delivered twice. New rows light up in green and changed values in amber, next to the SQL of each request" width="100%">
</picture>

`api.py` serves the same functions by HTTP, and its panel at [127.0.0.1:5050/panel](http://127.0.0.1:5050/panel) shows the tables as requests arrive. The last request is split into four stages: what was asked, the logic with its SQL, what changed in the database and the answer. It is also printed in the terminal of the API.

<details>
<summary><b>Endpoints and an example</b></summary>

| Case | Endpoints | What you see |
|---|---|---|
| 1 | `POST /reservas/sin-idempotencia`<br>`POST /reservas` with `Idempotency-Key` | The retry gets the same `201` plus `Idempotent-Replayed: true`. The key with other data gives `422`, and without a key, `400` |
| 2 | `POST /pagos/sin-deduplicacion`<br>`POST /pagos` | The second delivery answers `"duplicado": true` and the balance stays at $11500 |
| 3 | `…/acreditar/sin-control`<br>`…/acreditar` | After `POST /conductores/{id}`. One at a time both are right: the race needs `prueba_http.py 3` |
| 4 | `POST /asignaciones/sin-control`<br>`POST /asignaciones` | Ana gets a `201`, Beto a `409`, and Carlos goes from version 0 to 1 |
| 5 | `POST /reservas` with `Idempotency-Key` | Each person gets the same answer on every try |

To look: `GET /conductores` and `GET /reservas`, or one with `/{id}`. `POST /reset` leaves the database as it was at the start.

```bash
curl -X POST http://127.0.0.1:5050/reservas \
  -H "Content-Type: application/json" -H "Idempotency-Key: ana-1" \
  -d '{"pasajero": "Ana", "conductor_id": 1}'
```

</details>

<details>
<summary><b>Four stages in the terminal of the API</b></summary>

This is `msg-V17` when it arrives for the second time. SQLite itself reports each statement, with its real values and the reason why it failed.

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/log-phone.webp">
  <img src="docs/img/log.webp" alt="Log of POST /pagos: the INSERT of the id fails with UNIQUE constraint failed, the transaction is undone, the database does not change and the API answers 200 with duplicado true" width="100%">
</picture>

</details>

<details>
<summary><b>Postman</b></summary>

Import [`Grupo2-demo.postman_collection.json`](postman/Grupo2-demo.postman_collection.json). It has a folder for each case, with parts A and B, and each folder starts by resetting the database. The 36 requests have tests that turn green when the answer is the expected one.

Postman sends one request at a time, also in the Collection Runner. That is why the race of cases 3 and 4 needs `prueba_http.py`.

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/how-dark.svg"><img src="docs/img/icons/how-light.svg" alt="" width="26" align="absmiddle"></picture> How it works

Each request is a Python generator. A `yield` marks a point where the request stops and where, in a real server, another one could get in the middle:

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

The scheduler decides who moves, like a debugger. In the menu it follows an order picked for the explanation. With threads, each generator runs on its own with small random pauses. In the API it runs straight through. It is the same function in the three places, so what the terminal explains is what the API does.

<details>
<summary><b>How the code is organized</b></summary>

```mermaid
flowchart TB
    main["main.py · the menu"] --> consola["consola/ · screen and scripts"]
    prueba["prueba_http.py · real threads"] --> web["web/ · routes, server, panel"]
    api["api.py · the API"] --> web
    main -.-> prueba
    consola --> casos["casos/ · the logic of each case"]
    web --> casos
    casos --> infra["infraestructura/ · SQLite and scheduler"]
```

`casos/` does not have a single `print`: it is the place to start reading.

| Case | Function with the bug, and without it | Key line |
|---|---|---|
| 1 | `crear_reserva_sin_idempotencia`<br>`crear_reserva_con_idempotencia` | `INSERT INTO idempotencia …` |
| 2 | `procesar_sin_deduplicacion`<br>`procesar_con_deduplicacion` | `INSERT INTO mensajes_procesados …`, before paying |
| 3 | `acreditar_ganancia`<br>`acreditar_ganancia_atomica` | `SET saldo = saldo + ?` |
| 4 | `asignar_sin_control`<br>`asignar_con_bloqueo_optimista` | `WHERE id = ? AND version = ?`, then `rowcount == 0` |
| 5 | `asignar_sin_control`<br>`reservar` | `con_idempotencia(…)` around case 4 |

</details>

<details>
<summary><b>What each technique costs, and when not to use it</b></summary>

| Technique | What it costs | Better not when |
|---|---|---|
| **Idempotency-Key** | Storing keys and answers, and deleting the old ones | The method is already idempotent (`GET`, `PUT`, `DELETE`) or a `UNIQUE` on the data is enough |
| **Deduplication by id** | The table of processed ids never stops growing | A duplicate does no harm, or the messages have no stable id |
| **Atomic operation** | Almost nothing | The decision needs logic of the application |
| **Optimistic lock** | 19 of 20 requests get a `409`, and the client has to handle it | Many compete for the same row: `SELECT … FOR UPDATE` is better there |

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/limits-dark.svg"><img src="docs/img/icons/limits-light.svg" alt="" width="26" align="absmiddle"></picture> Limits

- **SQLite writes one at a time.** It locks the whole database: fine for a demo, slow for a service.
- **It prefers speed to safety.** The database does not wait for the disk, because each case starts by making it again. A real one should wait.
- **The keys do not expire.** If the first request crashes before storing its answer, the retries wait for about 5 seconds and get a `409`, and that key stays taken.
- **The API has no password,** and `POST /reset` deletes everything. It only listens on your own computer.
- **The race is not deterministic.** A very fast computer could lose nothing in case 3 with threads. The version step by step always loses $1500.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/dev-dark.svg"><img src="docs/img/icons/dev-light.svg" alt="" width="26" align="absmiddle"></picture> Contributing

```bash
pip install -r requirements-dev.txt
python -m pytest      # 58 tests, about 6 seconds
ruff check .
```

The [tests](tests) run each case in the order of the demo and with real threads, and send real HTTP requests to the API. Any warning counts as an error, so they fail if a connection is left open. GitHub Actions repeats them on Linux and Windows with every change, and runs the demo, the API and the Postman collection in the Docker container.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/report-dark.svg"><img src="docs/img/icons/report-light.svg" alt="" width="26" align="absmiddle"></picture> Context

Research project by **Group 2** for *Desarrollo de Software* (Software Development), Information Systems Engineering, UTN Facultad Regional Resistencia, 2026. The topics were idempotency and deduplication (9), and race conditions and concurrency control (10). This repository was written by [Braian Wolkowyski](https://github.com/wolkowyski), member of the group.

The same topics are in [demo-idempotencia-concurrencia](https://github.com/wolkowyski/demo-idempotencia-concurrencia) as a REST API with Java, Spring Boot and PostgreSQL, which locks with `SELECT … FOR UPDATE` where this one compares versions.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/license-dark.svg"><img src="docs/img/icons/license-light.svg" alt="" width="26" align="absmiddle"></picture> License

[MIT](LICENSE) © 2026 Grupo 2, Desarrollo de Software, UTN FRRe

<sub>The pictures were made from real runs of the demo. The ones for phones use a narrower terminal.</sub>
