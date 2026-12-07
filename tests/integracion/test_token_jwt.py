"""El http de React y Vue manda el token del login JWT (para los recursos --protegido). El de
Next.js no lo toca: pasa por /api/ de la misma app y el token va en una cookie httpOnly."""

import pytest

from andamio.cli import main

CASOS = [
    ("react", "ts", "src/services/http.ts"),
    ("react", "js", "src/services/http.js"),
    ("vue", "", "src/services/http.js"),
]

CASOS_NEXT = [
    ("next", "ts", "services/http.ts"),
    ("next", "js", "services/http.js"),
    ("next-fullstack", "ts", "services/http.ts"),
    ("next-fullstack", "js", "services/http.js"),
]


@pytest.mark.parametrize("pieza", ["crud", "servicio"])
@pytest.mark.parametrize("clave, variante, ruta", CASOS, ids=lambda v: v or "-")
def test_http_manda_el_token(clave, variante, ruta, pieza, en_carpeta, monkeypatch):
    assert main(["crear", clave, "web", *(["--variante", variante] if variante else [])]) == 0
    monkeypatch.chdir(en_carpeta / "web")
    assert main(["nuevo", pieza, "producto", "nombre:str", "precio:decimal"]) == 0
    http = (en_carpeta / "web" / ruta).read_text(encoding="utf-8")
    for esperado in ("export function guardarToken(", "export function borrarToken(", "export function leerToken(",
                     "resultado.Authorization = `Bearer ${token}`;", "headers: encabezados(datos),",
                     "typeof localStorage === 'undefined'", "'detail' in detalle"):  # fmt: skip
        assert esperado in http, (clave, variante, esperado)
    # La misma clave que la web HTML: el token sirve para todas las webs de andamio.
    assert "const CLAVE_TOKEN = 'token';" in http


@pytest.mark.parametrize("pieza", ["crud", "servicio"])
@pytest.mark.parametrize("clave, variante, ruta", CASOS_NEXT)
def test_el_http_de_next_no_toca_el_token(clave, variante, ruta, pieza, en_carpeta, monkeypatch):
    assert main(["crear", clave, "web", "--variante", variante]) == 0
    monkeypatch.chdir(en_carpeta / "web")
    assert main(["nuevo", pieza, "producto", "nombre:str", "precio:decimal"]) == 0
    http = (en_carpeta / "web" / ruta).read_text(encoding="utf-8")
    assert "export const API_URL = '/api';" in http and "'detail' in detalle" in http
    for prohibido in ("localStorage", "guardarToken", "Authorization", "NEXT_PUBLIC_API_URL"):
        assert prohibido not in http, (clave, variante, prohibido)
