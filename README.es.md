<div align="center">

<img src="docs/img/logo.svg" alt="Dos pedidos que se turnan, un paso cada uno" width="120">

# Idempotencia y concurrencia, paso a paso

**Qué pasa adentro de un servidor cuando un pedido llega dos veces, o cuando llegan dos juntos.**

Apretás Enter y un pedido avanza un paso, contra una base SQLite real.<br>Corre en la terminal, con Python y sin instalar nada.

<a href="#en-windows"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/es/download-windows-dark.svg"><img src="docs/img/es/download-windows-light.svg" alt="Correr en Windows" height="46"></picture></a>
<a href="#en-linux-y-macos"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/es/download-linux-dark.svg"><img src="docs/img/es/download-linux-light.svg" alt="Correr en Linux" height="46"></picture></a>

<a href="https://github.com/wolkowyski/tp-investigacion-grupo2-ds/releases/latest"><img src="https://img.shields.io/github/v/release/wolkowyski/tp-investigacion-grupo2-ds?style=flat-square&color=2f81f7&label=versi%C3%B3n" alt="versión"></a>
<a href="https://github.com/wolkowyski/tp-investigacion-grupo2-ds/actions/workflows/pruebas.yml"><img src="https://img.shields.io/github/actions/workflow/status/wolkowyski/tp-investigacion-grupo2-ds/pruebas.yml?branch=main&style=flat-square&label=tests" alt="tests"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-6e7681?style=flat-square" alt="licencia: MIT"></a>

<img src="https://img.shields.io/badge/Python%203.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
<img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/JavaScript-8A6100?style=flat-square&logo=javascript&logoColor=white" alt="JavaScript">
<img src="https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="pytest">
<img src="https://img.shields.io/badge/Postman-FF6C37?style=flat-square&logo=postman&logoColor=white" alt="Postman">
<img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker">
<img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions">

[English](README.md) · **Español**

[El problema](#-el-problema) &nbsp;·&nbsp;
[Qué hace](#-qué-hace) &nbsp;·&nbsp;
[Instalación](#-instalación) &nbsp;·&nbsp;
[Los cinco casos](#-los-cinco-casos) &nbsp;·&nbsp;
[Cómo funciona](#-cómo-funciona) &nbsp;·&nbsp;
[Límites](#-límites) &nbsp;·&nbsp;
[Contexto](#-contexto)

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/demo-phone.webp">
  <img src="docs/img/demo.webp" alt="El caso 4 en la terminal. Sin control, Ana y Beto leen que Carlos está libre y los dos se lo quedan: dos reservas. Con la columna version los pasos son los mismos, pero el UPDATE de Beto cambia 0 filas y recibe un 409" width="100%">
</picture>

<sub>Caso 4, una corrida real: dos personas piden al mismo conductor, primero sin control y después con él.</sub>

</div>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/problem-dark.svg"><img src="docs/img/icons/problem-light.svg" alt="" width="26" align="absmiddle"></picture> El problema

En una app de viajes, los pasajeros reservan conductores y a los conductores se les paga. Ahí fallan dos cosas, y ninguna muestra un error:

| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/branch-dark.svg"><img src="docs/img/icons/branch-light.svg" alt="" width="36" align="absmiddle"></picture><br>Lo mismo llega dos veces | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/activity-dark.svg"><img src="docs/img/icons/activity-light.svg" alt="" width="36" align="absmiddle"></picture><br>Dos cosas llegan juntas |
|:---:|:---:|
| La respuesta se pierde y la app reintenta, o una cola entrega de nuevo un mensaje. Ana termina con dos reservas, y a Carlos se le paga dos veces. | Cada pedido lee antes de que el otro escriba. Dos personas se quedan con el mismo conductor, o un pago desaparece del saldo. |

Leyendo el código no se ve: cada línea está bien, y falla solo cuando los pasos de dos pedidos se mezclan en cierto orden. Ese orden es lo que esta demo pone en la pantalla.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/what-dark.svg"><img src="docs/img/icons/what-light.svg" alt="" width="26" align="absmiddle"></picture> Qué hace

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/es/race-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/es/race-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/es/race-dark.svg">
  <img src="docs/img/es/race-light.svg" alt="Uno después del otro, los dos viajes dejan el saldo en 13500. Al mismo tiempo, los dos leen 10000, el segundo escribe encima del primero y se pierden 1500" width="100%">
</picture>

1. **Un Enter, un paso.** Cada pedido tiene su columna, así que ves quién avanzó y qué había leído ya el otro.
2. **Sin, y después con.** Cada caso corre primero sin el mecanismo, y después los mismos pasos en el mismo orden con él. Al final de cada parte aparecen las tablas de la base.
3. **Hilos reales.** Las mismas funciones corren de nuevo con 10 a 50 pedidos a la vez y sin que nadie elija el orden, para mostrar que el problema no estaba armado.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/install-dark.svg"><img src="docs/img/icons/install-light.svg" alt="" width="26" align="absmiddle"></picture> Instalación

Hace falta [Python](https://www.python.org/downloads/) 3.10 o más nuevo. SQLite ya viene incluido.

### En Windows

```powershell
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
py main.py
```

Además abre la API en otra ventana y su panel en el navegador.

### En Linux y macOS

```bash
git clone https://github.com/wolkowyski/tp-investigacion-grupo2-ds.git
cd tp-investigacion-grupo2-ds
python3 main.py
```

Para la API y el panel, corré `python3 api.py` en otra terminal.

<details>
<summary><b>Más comandos, y Docker</b></summary>

| Qué hace | Comando |
|---|---|
| Directo al caso 3 | `python main.py 3` |
| Los cinco casos seguidos | `python main.py todos` |
| Todo sin pausas, en 2 o 3 segundos | `python main.py --auto` |
| La API y el panel | `python api.py` |
| El caso 3 por HTTP, con 50 pedidos a la vez | `python prueba_http.py 3` |

Con Docker, sin instalar Python:

```bash
docker compose run --rm demo     # la demo en la terminal
docker compose up api            # la API, en http://localhost:5050
```

En Windows, Hyper-V y Docker reservan rangos de puertos. Si el 5050 falla con `WinError 10013`, usá otro: `$env:PORT=6000; py api.py`, y cambiá `baseUrl` en Postman.

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/features-dark.svg"><img src="docs/img/icons/features-light.svg" alt="" width="26" align="absmiddle"></picture> Los cinco casos

| Sin el mecanismo | Qué lo arregla |
|---|---|
| **1. Idempotencia**<br>La app reintenta y Ana tiene 2 reservas | La `Idempotency-Key` es `PRIMARY KEY`, así que el reintento recibe la primera respuesta |
| **2. Deduplicación**<br>La cola repite un mensaje y a Carlos se le paga dos veces | El id del mensaje se guarda en la misma transacción que el pago |
| **3. Condición de carrera**<br>Dos acreditaciones se superponen y se pierde una | `saldo = saldo + ?` lee y escribe en una sola operación |
| **4. Control de concurrencia**<br>Ana y Beto se quedan con el mismo conductor | `WHERE id = ? AND version = ?` da un `201` y un `409` |
| **5. Todo junto**<br>4 pedidos, 4 reservas | El caso 1 alrededor del caso 4: 1 reserva |

<details>
<summary><b>El caso 1 en la terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-1-phone.webp">
  <img src="docs/img/case-1.webp" alt="El segundo intento de Ana llega mientras corre el primero: la clave existe, espera y devuelve la misma reserva número 1" width="100%">
</picture>

</details>

<details>
<summary><b>El caso 2 en la terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-2-phone.webp">
  <img src="docs/img/case-2.webp" alt="La cola entrega dos veces el mensaje msg-V17; la primera entrega paga 1500 y la segunda se descarta por duplicada" width="100%">
</picture>

</details>

<details>
<summary><b>El caso 3 en la terminal</b></summary>

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/case-3-phone.webp">
  <img src="docs/img/case-3.webp" alt="Las dos acreditaciones leen 10000; una escribe 11500, la otra escribe 12000, y se pierden 1500" width="100%">
</picture>

</details>

### ¿Alcanza con uno de los dos?

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/es/together-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/es/together-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/es/together-dark.svg">
  <img src="docs/img/es/together-light.svg" alt="Cuatro pedidos llegan a la Idempotency-Key. Los dos originales pasan al bloqueo optimista, donde Ana recibe un 201 y Beto un 409. Cada reintento recibe la respuesta guardada de su original" width="100%">
</picture>

No. Un reintento es la *misma* intención que llega de nuevo, y la clave la reconoce. Dos personas que quieren al mismo conductor son intenciones *distintas*, y solo una puede ganar. El caso 5 tiene las dos cosas, así que pone un mecanismo adentro del otro. El `409` de Beto también se guarda: si su app reintenta recibe el mismo `409`, aunque para ese momento Carlos ya esté libre.

### ¿Pasa cuando nadie elige el orden?

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/es/threads-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/es/threads-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/es/threads-dark.svg">
  <img src="docs/img/es/threads-light.svg" alt="Sin el mecanismo: 30 reservas, 10 pagos, 43 de 50 acreditaciones perdidas, 6 reservas y 15 reservas. Con el mecanismo: 1 reserva, 1 pago, las 50 acreditaciones, 1 reserva y 1 reserva" width="100%">
</picture>

Sí. Esta es una corrida de `prueba_http.py`, que manda pedidos HTTP reales a la vez. Cada cuadrado es algo que quedó en la base. Las pérdidas de los casos 3 y 4 cambian cada vez; los resultados con el mecanismo, no.

### ¿Puedo ver cómo cambia la base?

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/panel-phone.webp">
  <img src="docs/img/panel.webp" alt="El panel recibe la reserva de Ana, su reintento, el pedido de Beto y un pago entregado dos veces. Las filas nuevas se iluminan en verde y los valores que cambian en ámbar, al lado del SQL de cada pedido" width="100%">
</picture>

`api.py` sirve las mismas funciones por HTTP, y su panel en [127.0.0.1:5050/panel](http://127.0.0.1:5050/panel) muestra las tablas mientras llegan los pedidos. El último se separa en cuatro etapas: qué se pidió, la lógica con su SQL, qué cambió en la base y la respuesta. También sale en la terminal de la API.

<details>
<summary><b>Endpoints y un ejemplo</b></summary>

| Caso | Endpoints | Qué se ve |
|---|---|---|
| 1 | `POST /reservas/sin-idempotencia`<br>`POST /reservas` con `Idempotency-Key` | El reintento recibe el mismo `201` más `Idempotent-Replayed: true`. La clave con otros datos da `422`, y sin clave, `400` |
| 2 | `POST /pagos/sin-deduplicacion`<br>`POST /pagos` | La segunda entrega responde `"duplicado": true` y el saldo queda en $11500 |
| 3 | `…/acreditar/sin-control`<br>`…/acreditar` | Después de `POST /conductores/{id}`. De a uno los dos dan bien: la carrera necesita `prueba_http.py 3` |
| 4 | `POST /asignaciones/sin-control`<br>`POST /asignaciones` | Ana recibe un `201`, Beto un `409`, y Carlos pasa de la versión 0 a la 1 |
| 5 | `POST /reservas` con `Idempotency-Key` | Cada persona recibe la misma respuesta en todos sus intentos |

Para mirar: `GET /conductores` y `GET /reservas`, o uno solo con `/{id}`. `POST /reset` deja la base como al principio.

```bash
curl -X POST http://127.0.0.1:5050/reservas \
  -H "Content-Type: application/json" -H "Idempotency-Key: ana-1" \
  -d '{"pasajero": "Ana", "conductor_id": 1}'
```

</details>

<details>
<summary><b>Las cuatro etapas en la terminal de la API</b></summary>

Es `msg-V17` cuando llega por segunda vez. El propio SQLite informa cada sentencia, con sus valores reales y el motivo por el que falló.

<picture>
  <source media="(max-width: 600px)" srcset="docs/img/log-phone.webp">
  <img src="docs/img/log.webp" alt="Registro de POST /pagos: el INSERT del id falla con UNIQUE constraint failed, la transacción se deshace, la base no cambia y la API responde 200 con duplicado true" width="100%">
</picture>

</details>

<details>
<summary><b>Postman</b></summary>

Importá [`Grupo2-demo.postman_collection.json`](postman/Grupo2-demo.postman_collection.json). Tiene una carpeta por caso, con las partes A y B, y cada carpeta empieza por reiniciar la base. Los 36 pedidos traen pruebas que se ponen en verde cuando la respuesta es la esperada.

Postman manda los pedidos de a uno, también en el Collection Runner. Por eso la carrera de los casos 3 y 4 necesita `prueba_http.py`.

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/how-dark.svg"><img src="docs/img/icons/how-light.svg" alt="" width="26" align="absmiddle"></picture> Cómo funciona

Cada pedido es un generador de Python. Un `yield` marca un punto donde el pedido se detiene y donde, en un servidor real, otro podría meterse en el medio:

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

El planificador decide quién avanza, como un depurador. En el menú sigue un orden elegido para la explicación. Con hilos, cada generador corre por su cuenta con pausas chicas al azar. En la API corre de corrido. Es la misma función en los tres lugares, así que lo que explica la terminal es lo que hace la API.

<details>
<summary><b>Cómo está organizado el código</b></summary>

```mermaid
flowchart TB
    main["main.py · el menú"] --> consola["consola/ · pantalla y guiones"]
    prueba["prueba_http.py · hilos reales"] --> web["web/ · rutas, servidor, panel"]
    api["api.py · la API"] --> web
    main -.-> prueba
    consola --> casos["casos/ · la lógica de cada caso"]
    web --> casos
    casos --> infra["infraestructura/ · SQLite y planificador"]
```

`casos/` no tiene un solo `print`: conviene empezar a leer por ahí.

| Caso | Función con el error, y sin él | Línea clave |
|---|---|---|
| 1 | `crear_reserva_sin_idempotencia`<br>`crear_reserva_con_idempotencia` | `INSERT INTO idempotencia …` |
| 2 | `procesar_sin_deduplicacion`<br>`procesar_con_deduplicacion` | `INSERT INTO mensajes_procesados …`, antes de pagar |
| 3 | `acreditar_ganancia`<br>`acreditar_ganancia_atomica` | `SET saldo = saldo + ?` |
| 4 | `asignar_sin_control`<br>`asignar_con_bloqueo_optimista` | `WHERE id = ? AND version = ?`, y después `rowcount == 0` |
| 5 | `asignar_sin_control`<br>`reservar` | `con_idempotencia(…)` alrededor del caso 4 |

</details>

<details>
<summary><b>Qué cuesta cada técnica, y cuándo no usarla</b></summary>

| Técnica | Qué cuesta | Mejor no cuando |
|---|---|---|
| **Idempotency-Key** | Guardar claves y respuestas, y borrar las viejas | El método ya es idempotente (`GET`, `PUT`, `DELETE`) o alcanza con un `UNIQUE` sobre los datos |
| **Deduplicación por id** | La tabla de ids procesados no para de crecer | Un duplicado no molesta, o los mensajes no tienen un id estable |
| **Operación atómica** | Casi nada | La decisión necesita lógica de la aplicación |
| **Bloqueo optimista** | 19 de 20 pedidos reciben un `409`, y el cliente tiene que manejarlo | Muchos compiten por la misma fila: ahí conviene `SELECT … FOR UPDATE` |

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/limits-dark.svg"><img src="docs/img/icons/limits-light.svg" alt="" width="26" align="absmiddle"></picture> Límites

- **SQLite escribe de a uno.** Bloquea toda la base: para una demo está bien, para un servicio es lento.
- **Prefiere la velocidad a la seguridad.** La base no espera al disco, porque cada caso empieza por rehacerla. Una real tendría que esperar.
- **Las claves no vencen.** Si el primer pedido se cae antes de guardar su respuesta, los reintentos esperan unos 5 segundos y reciben un `409`, y esa clave queda tomada.
- **La API no pide contraseña,** y `POST /reset` borra todo. Escucha solo en tu computadora.
- **La carrera no es determinista.** Una computadora muy rápida podría no perder nada en el caso 3 con hilos. La versión paso a paso siempre pierde $1500.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/dev-dark.svg"><img src="docs/img/icons/dev-light.svg" alt="" width="26" align="absmiddle"></picture> Contribuir

```bash
pip install -r requirements-dev.txt
python -m pytest      # 58 pruebas, unos 6 segundos
ruff check .
```

Las [pruebas](tests) corren cada caso en el orden de la demo y con hilos reales, y le mandan pedidos HTTP de verdad a la API. Cualquier warning cuenta como error, así que fallan si una conexión queda abierta. GitHub Actions las repite en Linux y en Windows con cada cambio, y corre la demo, la API y la colección de Postman en el contenedor de Docker.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/report-dark.svg"><img src="docs/img/icons/report-light.svg" alt="" width="26" align="absmiddle"></picture> Contexto

Trabajo de investigación del **Grupo 2** para *Desarrollo de Software*, Ingeniería en Sistemas de Información, UTN Facultad Regional Resistencia, 2026. Los temas fueron idempotencia y deduplicación (9), y condiciones de carrera y control de concurrencia (10). Este repositorio lo escribió [Braian Wolkowyski](https://github.com/wolkowyski), integrante del grupo.

Los mismos temas están en [demo-idempotencia-concurrencia](https://github.com/wolkowyski/demo-idempotencia-concurrencia) como una API REST con Java, Spring Boot y PostgreSQL, que bloquea con `SELECT … FOR UPDATE` donde esta compara versiones.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/license-dark.svg"><img src="docs/img/icons/license-light.svg" alt="" width="26" align="absmiddle"></picture> Licencia

[MIT](LICENSE) © 2026 Grupo 2, Desarrollo de Software, UTN FRRe

<sub>Las imágenes salen de corridas reales de la demo. Las del teléfono usan una terminal más angosta.</sub>
