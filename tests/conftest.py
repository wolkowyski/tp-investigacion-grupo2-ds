import pytest

from infraestructura import db


@pytest.fixture(scope="session", autouse=True)
def base_de_prueba(tmp_path_factory):
    db.RUTA = str(tmp_path_factory.mktemp("base") / "pruebas.db")


@pytest.fixture(autouse=True)
def base_limpia(base_de_prueba):
    db.reiniciar()
