"""Seguridad de las APIs generadas, probada contra el servidor en marcha.

- Límite de intentos del login (por IP y por cuenta) y del registro (por IP): el intento que
  pasa el límite responde 429; inventar X-Forwarded-For no lo saltea; detrás de un proxy
  (NUM_PROXIES=1, como en Railway) otra X-Real-IP cuenta aparte.
- Django (API y con plantillas): con DEBUG=False, check --deploy no avisa por HSTS, la
  redirección a https ni las cookies sin Secure, y lo que llega por http se redirige.

Express necesita Node y un npm install (--lento). Next.js full stack se prueba con sus propios
tests generados (test_login_navegador.py, también --lento).
"""

from __future__ import annotations

import importlib.util
import json
import re
import secrets
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from andamio.cli import main

from .apis import BACKENDS, api_en_marcha
from .test_django import manage, requiere_django

USUARIO = {"username": "ana", "email": "ana@ejemplo.com", "password": "una-clave-larga-123"}


def _post(url: str, datos: dict, encabezados: dict[str, str] | None = None):
    """(estado, JSON, encabezados de la respuesta: sin importar mayúsculas, como Retry-After)."""
    pedido = urllib.request.Request(
        url,
        data=json.dumps(datos).encode(),
        headers={"Content-Type": "application/json", **(encabezados or {})},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=60) as respuesta:
            return respuesta.status, json.loads(respuesta.read() or b"null"), respuesta.headers
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null"), error.headers


def _faltan_dependencias_del_login(backend: str) -> str | None:
    modulo = {"django": "rest_framework_simplejwt", "fastapi": "jwt"}.get(backend)
    if modulo and importlib.util.find_spec(modulo) is None:
        return f"falta {modulo} (lo agrega nuevo login)"
    return None


# Express hace npm install: solo con --lento.
BACKENDS_LIMITES = [p if p.id != "express" else pytest.param(*p.values, marks=[*p.marks, pytest.mark.lento], id=p.id) for p in BACKENDS]


@pytest.mark.parametrize("backend", BACKENDS_LIMITES)
def test_limites_del_login_y_del_registro(backend, tmp_path, monkeypatch):
    motivo = _faltan_dependencias_del_login(backend)
    if motivo:
        pytest.skip(motivo)
    # Como en Railway: un proxy delante que pisa X-Real-IP con la IP real.
    monkeypatch.setenv("NUM_PROXIES", "1")
    with api_en_marcha(backend, tmp_path, monkeypatch, [["nota", "texto"]], previas=[["login"]]) as url:
        estado, datos, _ = _post(f"{url}/registro/", USUARIO, {"X-Real-IP": "200.1.9.1"})
        assert estado == 201, datos

        def ingresar(ip: str, password: str = "otra", username: str = "ana", **otros: str):
            return _post(f"{url}/token/", {"username": username, "password": password}, {"X-Real-IP": ip, **otros})

        # Por IP: 5 intentos fallidos por minuto; el sexto, 429 (aunque cambie X-Forwarded-For).
        for numero in range(5):
            assert ingresar("200.1.1.1", **{"X-Forwarded-For": f"5.5.5.{numero}"})[0] == 401
        estado, datos, encabezados = ingresar("200.1.1.1", **{"X-Forwarded-For": "5.5.5.99"})
        assert estado == 429, datos
        assert "Demasiados intentos" in datos["detail"]
        assert int(encabezados.get("Retry-After", "0")) > 0
        assert ingresar("200.1.1.1", USUARIO["password"])[0] == 429  # bloqueada la IP, ni con la clave
        # Otra IP real cuenta aparte.
        assert ingresar("200.1.1.2")[0] == 401
        assert ingresar("200.1.1.3", USUARIO["password"])[0] == 200

        # Por cuenta: 20 fallidos por hora, desde cualquier IP (6 hasta acá).
        for numero in range(14):
            assert ingresar(f"200.1.2.{numero}")[0] == 401
        assert ingresar("200.1.3.1", USUARIO["password"])[0] == 429

        # Registro: 10 por hora desde una IP; el undécimo, 429 aunque cambie X-Forwarded-For.
        for numero in range(10):
            datos_registro = {**USUARIO, "username": f"persona{numero}"}
            estado, datos, _ = _post(f"{url}/registro/", datos_registro, {"X-Real-IP": "200.1.4.1", "X-Forwarded-For": f"6.6.6.{numero}"})
            assert estado == 201, datos
        estado, datos, _ = _post(f"{url}/registro/", {**USUARIO, "username": "otra"}, {"X-Real-IP": "200.1.4.1", "X-Forwarded-For": "6.6.6.99"})
        assert estado == 429
        assert "demasiadas cuentas" in datos["detail"]
        assert _post(f"{url}/registro/", {**USUARIO, "username": "otra"}, {"X-Real-IP": "200.1.4.2"})[0] == 201


# --- Django con DEBUG=False: https, HSTS y cookies seguras -------------------------------

AVISOS_DE_HTTPS = ("security.W004", "security.W008", "security.W012", "security.W016")


def _entorno_de_produccion() -> dict[str, str]:
    # El entorno pisa al .env (load_dotenv no reemplaza lo que ya está definido).
    return {"DEBUG": "False", "SECRET_KEY": secrets.token_urlsafe(60), "ALLOWED_HOSTS": "testserver,localhost"}


PRUEBA_DE_REDIRECCION = """
from django.test import Client
cliente = Client()
http = cliente.get("/admin/login/")
https = cliente.get("/admin/login/", HTTP_X_FORWARDED_PROTO="https")
print("http", http.status_code, http.get("Location", ""))
print("https", https.status_code, https.get("Strict-Transport-Security", ""))
"""


@requiere_django
@pytest.mark.django
@pytest.mark.parametrize("stack", ["django", "django-web"])
def test_django_en_produccion_va_por_https(stack, en_carpeta, monkeypatch):
    assert main(["crear", stack, "sitio"]) == 0
    raiz = en_carpeta / "sitio"
    for variable, valor in _entorno_de_produccion().items():
        monkeypatch.setenv(variable, valor)
    resultado = manage(raiz, "check", "--deploy")
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    salida = resultado.stdout + resultado.stderr
    for aviso in AVISOS_DE_HTTPS:
        assert aviso not in salida, salida
    # Lo que llega por http se redirige a https; por https (lo avisa el proxy), HSTS.
    resultado = manage(raiz, "shell", "-c", PRUEBA_DE_REDIRECCION)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "http 301 https://testserver/admin/login/" in resultado.stdout, resultado.stdout
    assert "https 200 max-age=31536000" in resultado.stdout, resultado.stdout
    # Para probar con DEBUG=False en la PC, sin https: SECURE_SSL_REDIRECT=False.
    monkeypatch.setenv("SECURE_SSL_REDIRECT", "False")
    resultado = manage(raiz, "shell", "-c", PRUEBA_DE_REDIRECCION)
    assert "http 200" in resultado.stdout, resultado.stdout


@requiere_django
@pytest.mark.django
def test_django_con_debug_no_cambia(en_carpeta, monkeypatch):
    """En la PC (DEBUG=True) no hay redirección ni cookies Secure: runserver sigue por http."""
    assert main(["crear", "django", "api"]) == 0
    raiz = en_carpeta / "api"
    monkeypatch.setenv("DEBUG", "True")
    monkeypatch.setenv("ALLOWED_HOSTS", "testserver,localhost")
    resultado = manage(raiz, "shell", "-c", PRUEBA_DE_REDIRECCION)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "http 200" in resultado.stdout, resultado.stdout


def test_las_plantillas_no_leen_x_forwarded_for_para_la_ip():
    """La IP de los límites sale de X-Real-IP o de la conexión, nunca de X-Forwarded-For
    (Railway lo reenvía tal como lo manda quien pide: se puede inventar entero)."""
    import andamio

    lectura = re.compile(r"""(META|headers|req)\.get\(\s*['"](HTTP_X_FORWARDED_FOR|x-forwarded-for)['"]|req\.ips\b""", re.IGNORECASE)
    plantillas = Path(andamio.__file__).parent / "plantillas"
    for archivo in plantillas.rglob("*"):
        if archivo.suffix in {".py", ".ts", ".js", ".tsx", ".jsx"}:
            assert not lectura.search(archivo.read_text(encoding="utf-8")), archivo
    # La forma de DRF por defecto (que con NUM_PROXIES lee X-Forwarded-For) ya no se usa.
    limites = (plantillas / "django/login/@@plural@@/limites.py").read_text(encoding="utf-8")
    assert "get_ident(request)" not in limites.replace("self.get_ident(request)", "")
