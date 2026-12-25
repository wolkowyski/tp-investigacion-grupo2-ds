# Demo del Grupo 2 en un contenedor.
# Solo usa la biblioteca estándar de Python (SQLite incluido): no instala nada.
FROM python:3.15-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    DB_PATH=/tmp/demo.db

COPY main.py api.py prueba_http.py ./
COPY casos casos
COPY consola consola
COPY infraestructura infraestructura
COPY web web

USER 10001
CMD ["python", "main.py"]
