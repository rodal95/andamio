"""Tests del login con JWT. Ejecutalos con: python -m pytest"""

import pytest

from app import config
from app.@@plural@@ import limites
from app.@@plural@@.modelo import Usuario
from app.@@plural@@.seguridad import hash_de, puede_ingresar

USUARIO = {"username": "ana", "email": "ana@ejemplo.com", "password": "una-clave-larga-123"}


@pytest.fixture(autouse=True)
def limites_de_cero(monkeypatch):
    """Los límites de intentos se cuentan en la memoria: cada test empieza de cero, sin proxy."""
    monkeypatch.setattr(config, "NUM_PROXIES", 0)
    limites.reiniciar_todos()
    yield
    limites.reiniciar_todos()


@pytest.fixture
def con_proxy(monkeypatch):
    """Como en Railway: un proxy delante (NUM_PROXIES=1), la IP sale de X-Real-IP."""
    monkeypatch.setattr(config, "NUM_PROXIES", 1)


def registrar(cliente):
    respuesta = cliente.post("/api/registro/", json=USUARIO)
    assert respuesta.status_code == 201, respuesta.json()
    return respuesta.json()


def tokens(cliente, password=USUARIO["password"]):
    return cliente.post("/api/token/", json={"username": "ana", "password": password})


def test_registro(cliente):
    usuario = registrar(cliente)
    assert usuario["username"] == "ana"
    assert "password" not in usuario and "password_hash" not in usuario


def test_registro_rechaza_una_clave_debil_y_un_usuario_repetido(cliente):
    respuesta = cliente.post("/api/registro/", json={**USUARIO, "password": "123"})
    assert respuesta.status_code == 400
    assert "password" in respuesta.json()
    registrar(cliente)
    respuesta = cliente.post("/api/registro/", json=USUARIO)
    assert respuesta.status_code == 400
    assert "username" in respuesta.json()


def test_login_devuelve_los_tokens(cliente):
    registrar(cliente)
    respuesta = tokens(cliente)
    assert respuesta.status_code == 200
    assert {"access", "refresh"} <= set(respuesta.json())


def test_login_con_clave_incorrecta(cliente):
    registrar(cliente)
    assert tokens(cliente, "otra").status_code == 401


def test_un_usuario_que_no_existe_o_desactivado_no_ingresa(cliente):
    # guía: Las dos respuestas son iguales (y tardan lo mismo): no dan pistas de qué usuarios existen.
    assert tokens(cliente).status_code == 401
    desactivado = Usuario(username="ana", password_hash=hash_de("una-clave-larga-123"), activo=False)
    assert not puede_ingresar(desactivado, "una-clave-larga-123")


def test_yo_con_y_sin_token(cliente):
    registrar(cliente)
    assert cliente.get("/api/yo/").status_code == 401
    acceso = tokens(cliente).json()["access"]
    respuesta = cliente.get("/api/yo/", headers={"Authorization": f"Bearer {acceso}"})
    assert respuesta.status_code == 200
    assert respuesta.json()["username"] == "ana"
    assert cliente.get("/api/yo/", headers={"Authorization": "Bearer no-es-un-token"}).status_code == 401


def test_renovar_el_token(cliente):
    registrar(cliente)
    refresco = tokens(cliente).json()["refresh"]
    respuesta = cliente.post("/api/token/refresh/", json={"refresh": refresco})
    assert respuesta.status_code == 200
    assert "access" in respuesta.json()
    # El de acceso no sirve para renovar.
    acceso = tokens(cliente).json()["access"]
    assert cliente.post("/api/token/refresh/", json={"refresh": acceso}).status_code == 401


def ingresar(cliente, password="otra", username="ana", **encabezados):
    return cliente.post("/api/token/", json={"username": username, "password": password}, headers=encabezados)


def test_login_tiene_un_limite_de_intentos_por_ip(cliente):
    registrar(cliente)
    # Entrar bien no cuenta: muchas personas desde la misma red (un aula) no se bloquean.
    for _ in range(6):
        assert ingresar(cliente, USUARIO["password"]).status_code == 200
    for _ in range(5):
        assert ingresar(cliente).status_code == 401
    respuesta = ingresar(cliente)
    assert respuesta.status_code == 429
    assert "Demasiados intentos" in respuesta.json()["detail"]
    assert int(respuesta.headers["Retry-After"]) > 0
    # Bloqueado, ni con la contraseña correcta; inventar X-Forwarded-For o X-Real-IP no sirve.
    assert ingresar(cliente, USUARIO["password"]).status_code == 429
    assert ingresar(cliente, **{"X-Forwarded-For": "1.2.3.4"}).status_code == 429
    assert ingresar(cliente, **{"X-Real-IP": "1.2.3.4"}).status_code == 429


def test_login_detras_de_railway_cuenta_por_x_real_ip(cliente, con_proxy):
    for numero in range(5):
        respuesta = ingresar(cliente, **{"X-Forwarded-For": f"5.5.5.{numero}", "X-Real-IP": "200.1.1.1"})
        assert respuesta.status_code == 401
    assert ingresar(cliente, **{"X-Forwarded-For": "5.5.5.99", "X-Real-IP": "200.1.1.1"}).status_code == 429
    # Otra IP real cuenta aparte.
    assert ingresar(cliente, **{"X-Real-IP": "200.1.1.2"}).status_code == 401


def test_login_tiene_un_limite_de_intentos_por_cuenta(cliente, con_proxy):
    registrar(cliente)
    # Cada intento desde otra IP: el límite por IP no alcanza, el de la cuenta sí.
    for numero in range(20):
        assert ingresar(cliente, **{"X-Real-IP": f"200.1.2.{numero}"}).status_code == 401
    assert ingresar(cliente, USUARIO["password"], "ANA", **{"X-Real-IP": "200.1.3.1"}).status_code == 429
    # Otra cuenta, desde una IP nueva, sí puede.
    cliente.post("/api/registro/", json={**USUARIO, "username": "beto"}, headers={"X-Real-IP": "200.1.3.9"})
    assert ingresar(cliente, USUARIO["password"], "beto", **{"X-Real-IP": "200.1.3.2"}).status_code == 200


def test_registro_tiene_un_limite_por_ip(cliente, con_proxy):
    for numero in range(10):
        datos = {**USUARIO, "username": f"ana{numero}"}
        respuesta = cliente.post("/api/registro/", json=datos, headers={"X-Real-IP": "200.1.1.1", "X-Forwarded-For": f"5.5.5.{numero}"})
        assert respuesta.status_code == 201
    falsa = cliente.post("/api/registro/", json={**USUARIO, "username": "otra"}, headers={"X-Real-IP": "200.1.1.1", "X-Forwarded-For": "9.9.9.9"})
    assert falsa.status_code == 429
    assert "demasiadas cuentas" in falsa.json()["detail"]
    # Otra IP real sí puede.
    otra = cliente.post("/api/registro/", json={**USUARIO, "username": "beto"}, headers={"X-Real-IP": "200.1.1.2"})
    assert otra.status_code == 201


def test_ip_real_sin_proxy_no_cree_en_los_encabezados(cliente):
    for numero in range(10):
        cliente.post("/api/registro/", json={**USUARIO, "username": f"ana{numero}"}, headers={"X-Real-IP": f"200.1.1.{numero}"})
    # Sin proxies (NUM_PROXIES=0), X-Real-IP lo puede mandar cualquiera: cuenta la conexión.
    assert cliente.post("/api/registro/", json={**USUARIO, "username": "otra"}, headers={"X-Real-IP": "200.1.1.99"}).status_code == 429


def test_num_proxies_por_defecto():
    """1 en Railway (RAILWAY_ENVIRONMENT_NAME), 0 en otro lado; si NUM_PROXIES está, manda ella."""
    assert config.num_proxies({}) == 0
    assert config.num_proxies({"RAILWAY_ENVIRONMENT_NAME": "production"}) == 1
    assert config.num_proxies({"RAILWAY_ENVIRONMENT_NAME": "production", "NUM_PROXIES": "0"}) == 0
    assert config.num_proxies({"NUM_PROXIES": "1"}) == 1
