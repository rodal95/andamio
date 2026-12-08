"""Stacks next (frontend que usa una API) y next-fullstack (con su API y su base de datos)."""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from andamio import stacks
from andamio.cli import main
from andamio.nucleo.deteccion import buscar_proyecto

from .apis import NODE, api_en_marcha, puerto_libre, requiere
from .node import NPM, NPX, ejecutar, npm_install, requiere_node, resultado_de_node_test
from .test_coherencia import CAMPOS
from .test_crud_navegador import SCRIPT as SCRIPT_NAVEGADOR
from .test_crud_navegador import requiere_playwright

SCRIPT_BUSQUEDA = Path(__file__).with_name("crud_busqueda_navegador.js")

EXT = {"ts": ("ts", "tsx"), "js": ("js", "jsx")}


def leer(ruta):
    return ruta.read_text(encoding="utf-8")


def _archivos(raiz):
    return {p.relative_to(raiz).as_posix() for p in raiz.rglob("*") if p.is_file()}


@pytest.fixture(params=["ts", "js"])
def variante(request):
    return request.param


@pytest.fixture
def web(en_carpeta, monkeypatch, variante):
    assert main(["crear", "next", "Mi Web", "--variante", variante]) == 0
    monkeypatch.chdir(en_carpeta / "mi-web")
    return en_carpeta / "mi-web"


@pytest.fixture
def app(en_carpeta, monkeypatch, variante):
    assert main(["crear", "next-fullstack", "Mi App", "--variante", variante]) == 0
    monkeypatch.chdir(en_carpeta / "mi-app")
    return en_carpeta / "mi-app"


# --- Estructura ----------------------------------------------------------------------


def test_proyecto_frontend(web, variante):
    ext, extx = EXT[variante]
    esperados = {
        ".env",
        ".env.example",
        ".gitignore",
        "andamio-guia.html",
        "README.md",
        "package.json",
        "jsconfig.json" if variante == "js" else "tsconfig.json",
        "next.config.ts" if variante == "ts" else "next.config.mjs",
        f"app/layout.{extx}",
        f"app/page.{extx}",
        "app/globals.css",
        f"components/index.{ext}",
        *(f"components/{c}/{c}.{extx}" for c in ("Navbar", "Footer", "Layout")),
        *(f"components/{c}/{c}.module.css" for c in ("Navbar", "Footer", "Layout")),
        *(f"components/{c}/index.{ext}" for c in ("Navbar", "Footer", "Layout")),
        "hooks/.gitkeep",
        "services/.gitkeep",
        "public/.gitkeep",
    }
    assert _archivos(web) == esperados
    paquete = json.loads(leer(web / "package.json"))
    assert paquete["name"] == "mi-web" and "next" in paquete["dependencies"]
    assert "prisma" not in json.dumps(paquete)
    assert ("typescript" in paquete.get("devDependencies", {})) == (variante == "ts")
    # La dirección de la API es solo del servidor: las páginas piden a /api/ (el puente).
    assert "API_URL=http://localhost:8000/api" in leer(web / ".env") and "NEXT_PUBLIC_" not in leer(web / ".env").split("# Dirección")[1]
    assert ".env.example" not in leer(web / ".gitignore")  # .env.example se sube a git
    assert "next/font/google" not in leer(web / f"app/layout.{extx}")  # no descarga fuentes al compilar
    # El menú y el pie son componentes; app/layout los muestra con el Layout.
    assert "<Layout>{children}</Layout>" in leer(web / f"app/layout.{extx}")
    assert "andamio:enlaces" in leer(web / f"components/Navbar/Navbar.{extx}")
    assert "<Navbar />" in leer(web / f"components/Layout/Layout.{extx}")
    for archivo in web.rglob("*"):
        if archivo.is_file():
            assert "@@" not in leer(archivo), archivo


def test_enlaces_en_un_proyecto_sin_navbar(web, variante):
    """Un proyecto de una versión anterior (el menú en app/layout): los enlaces van ahí."""
    _, extx = EXT[variante]
    layout = web / f"app/layout.{extx}"
    layout.write_text(
        "import Link from 'next/link';\n\nexport default function RootLayout({ children }) {\n  return (\n    <html>\n      <body>\n"
        "        <nav>\n          <Link href=\"/\">Inicio</Link>\n          {/* --- andamio:enlaces (no borrar esta línea) --- */}\n"
        "        </nav>\n        {children}\n      </body>\n    </html>\n  );\n}\n",
        encoding="utf-8",
    )
    for carpeta in ("Navbar", "Footer", "Layout"):
        for archivo in (web / "components" / carpeta).iterdir():
            archivo.unlink()
        (web / "components" / carpeta).rmdir()
    assert main(["nuevo", "pagina", "Contacto"]) == 0
    assert '<Link href="/contacto">Contacto</Link>\n          {/* --- andamio:enlaces' in leer(layout)


def test_proyecto_fullstack_extiende_al_frontend(app, variante):
    ext, extx = EXT[variante]
    archivos = _archivos(app)
    # Lo del frontend...
    for comun in (f"app/layout.{extx}", f"app/page.{extx}", "app/globals.css", f"components/index.{ext}"):
        assert comun in archivos, comun
    # ...más la API y la base de datos.
    for propio in (
        "prisma/schema.prisma",
        f"prisma.config.{ext}",
        f"proxy.{ext}",
        f"tests/api.{ext}",
        *(f"lib/{n}.{ext}" for n in ("db", "errores", "fechas", "validacion")),
    ):
        assert propio in archivos, propio
    paquete = json.loads(leer(app / "package.json"))
    assert paquete["type"] == "module"
    assert "@prisma/client" in paquete["dependencies"]
    assert "prisma generate" in paquete["scripts"]["postinstall"]
    assert "--force-reset" not in paquete["scripts"]["pretest"]
    assert "trailingSlash: true" in leer(app / ("next.config.ts" if variante == "ts" else "next.config.mjs"))
    assert "generated/" in leer(app / ".gitignore") and "datos.db" in leer(app / ".gitignore")
    for archivo in app.rglob("*"):
        if archivo.is_file():
            assert "@@" not in leer(archivo).replace("@@map", ""), archivo


# --- Piezas de interfaz (las mismas en los dos) -----------------------------------------


@pytest.mark.parametrize("stack", ["next", "next-fullstack"])
def test_piezas_de_interfaz(stack, variante, en_carpeta, monkeypatch):
    ext, extx = EXT[variante]
    assert main(["crear", stack, "proyecto", "--variante", variante]) == 0
    raiz = en_carpeta / "proyecto"
    monkeypatch.chdir(raiz)
    for argumentos in (["componente", "Tarjeta"], ["pagina", "Contacto"], ["hook", "contador"], ["crud", "producto", *CAMPOS]):
        assert main(["nuevo", *argumentos]) == 0, argumentos
    assert (raiz / f"components/Tarjeta/Tarjeta.{extx}").is_file()
    assert (raiz / f"hooks/useContador.{ext}").is_file()
    assert (raiz / f"app/contacto/page.{extx}").is_file()
    for ruta in ("page", "nuevo/page", "[id]/page", "[id]/editar/page", "ProductoFormulario"):
        assert (raiz / f"app/productos/{ruta}.{extx}").is_file(), ruta
    navbar = leer(raiz / f"components/Navbar/Navbar.{extx}")
    assert '<Link href="/contacto">Contacto</Link>\n      <Link href="/productos">Productos</Link>' in navbar
    indice = leer(raiz / f"components/index.{ext}")
    assert "export { Tarjeta } from './Tarjeta';" in indice and "export { ProductoDetalle } from './ProductoDetalle';" in indice
    lista = leer(raiz / f"app/productos/page.{extx}")
    assert lista.startswith("'use client';") and "export default function ProductosPage()" in lista
    assert "from 'next/navigation'" in leer(raiz / f"app/productos/ProductoFormulario.{extx}")
    # Las páginas piden a /api/ de esta app: en full stack, su API; en next, el puente.
    http = leer(raiz / f"services/http.{ext}")
    assert "export const API_URL = '/api';" in http and "localStorage" not in http
    puente = (raiz / f"app/api/[...ruta]/route.{ext}", raiz / f"lib/apiExterna.{ext}")
    if stack == "next":
        for archivo in puente:
            assert archivo.is_file(), archivo
        externa = leer(raiz / f"lib/apiExterna.{ext}")
        assert "process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api'" in externa
    else:
        assert not any(archivo.exists() for archivo in puente)  # la API es la propia


def test_crud_busca_y_pagina(web, variante):
    """La lista del crud: búsqueda con espera (?search=), páginas (?page=) y estados vacíos."""
    ext, extx = EXT[variante]
    assert main(["nuevo", "crud", "producto", *CAMPOS]) == 0
    servicio = leer(web / f"services/productoService.{ext}")
    assert "  buscar: (busqueda = '', pagina = 1) => pedirPagina" in servicio and "from './paginas'" in servicio
    paginas = leer(web / f"services/paginas.{ext}")
    assert "export const POR_PAGINA = 20;" in paginas and "page_size: String(POR_PAGINA)" in paginas
    assert "datos.slice((pagina - 1) * POR_PAGINA" in paginas and "datos.results" in paginas  # las dos formas de lista
    lista = leer(web / f"app/productos/page.{extx}")
    for esperado in (
        "useSearchParams()",
        "<Suspense",
        "productoService.buscar(busqueda, pagina), [busqueda, pagina]",
        "setTimeout(",
        "router.replace(destino)",
        "Todavía no hay registros.",
        '<Link href="/productos/nuevo">Crear el primero</Link>',
        "No hay resultados para",
        "Página {pagina} de {datos.paginas}",
    ):
        assert esperado in lista, esperado
    css = leer(web / "app/productos/productos.module.css")
    assert ".buscar" in css and ".paginas" in css and ".vacio" in css


def test_crud_con_un_servicio_anterior(web, variante, capsys):
    """Un servicio generado antes no tiene buscar(): el crud dice qué agregar."""
    ext, _ = EXT[variante]
    assert main(["nuevo", "servicio", "producto", *CAMPOS]) == 0
    servicio = web / f"services/productoService.{ext}"
    servicio.write_text("\n".join(l for l in leer(servicio).splitlines() if "buscar" not in l), encoding="utf-8")
    capsys.readouterr()
    assert main(["nuevo", "crud", "producto", *CAMPOS]) == 1
    error = capsys.readouterr().err
    assert "no tiene buscar()" in error and "pedirPagina(RUTA, busqueda, pagina)" in error
    assert not (web / "app/productos").exists()


def test_servicio_solo_crear_no_lleva_buscar(web, variante):
    ext, _ = EXT[variante]
    assert main(["nuevo", "servicio", "producto", "nombre", "--solo", "crear"]) == 0
    assert "buscar" not in leer(web / f"services/productoService.{ext}").split(" = {")[1]
    assert main(["nuevo", "servicio", "cliente", "nombre", "--solo", "listar"]) == 0
    assert "  buscar: " in leer(web / f"services/clienteService.{ext}")


@pytest.mark.parametrize("argumentos, esperado", [(["pagina", "Api"], "app/api"), (["crud", "api", "nombre", "--plural", "api"], "app/api")])
def test_rutas_reservadas(web, capsys, argumentos, esperado):
    capsys.readouterr()
    assert main(["nuevo", *argumentos]) == 1
    assert esperado in capsys.readouterr().err


def test_el_frontend_no_tiene_recurso(web, capsys):
    # La API va en otro proyecto (Django, FastAPI o Express) o en uno full stack.
    capsys.readouterr()
    assert main(["nuevo", "recurso", "producto", "nombre"]) == 1
    assert "recurso" in capsys.readouterr().err


# --- Recurso (full stack) ---------------------------------------------------------------


def test_recurso_fullstack(app, variante):
    ext = EXT[variante][0]
    assert main(["nuevo", "recurso", "producto", *CAMPOS]) == 0
    for archivo in (f"app/api/productos/route.{ext}", f"app/api/productos/[id]/route.{ext}", f"app/api/productos/esquema.{ext}", f"tests/productos.test.{ext}"):
        assert (app / archivo).is_file(), archivo
    assert "model Producto {" in leer(app / "prisma/schema.prisma")
    lista = leer(app / f"app/api/productos/route.{ext}")
    assert "export async function GET(request" in lista and "export async function POST(request" in lista
    detalle = leer(app / f"app/api/productos/[id]/route.{ext}")
    parametros = "request: Request, contexto: Contexto" if variante == "ts" else "request, contexto"
    for metodo in ("GET", "PUT", "PATCH", "DELETE"):
        assert f"export async function {metodo}({parametros})" in detalle, metodo
    esquema = leer(app / f"app/api/productos/esquema.{ext}")
    assert "from '@/lib/validacion'" in esquema and "publicado: fechaHora()," in esquema
    if variante == "js":
        assert "import type" not in lista + detalle + esquema


def test_recurso_y_crud_se_sugieren_mutuamente(app, capsys):
    capsys.readouterr()
    assert main(["nuevo", "crud", "producto", "nombre", "precio:decimal"]) == 0
    salida = capsys.readouterr().out
    assert "python -m andamio nuevo recurso producto nombre:str precio:decimal --migrar" in salida
    assert main(["nuevo", "recurso", "cliente", "nombre"]) == 0
    assert main(["nuevo", "crud", "cliente", "nombre"]) == 0
    assert "nuevo recurso cliente" not in capsys.readouterr().out  # ya existe: no lo sugiere


@pytest.mark.parametrize(
    "argumentos, esperado",
    [
        (["recurso", "generado", "nombre", "--plural", "generated"], "cliente de Prisma"),
        (["recurso", "producto", "search"], "?search="),
        (["recurso", "productos", "nombre"], "parece estar en plural"),
    ],
)
def test_recurso_nombres_no_permitidos(app, capsys, argumentos, esperado):
    capsys.readouterr()
    assert main(["nuevo", *argumentos]) == 1
    assert esperado in capsys.readouterr().err


def test_recurso_repetido_no_toca_nada(app, capsys):
    assert main(["nuevo", "recurso", "producto", "nombre"]) == 0
    antes = {p: p.read_bytes() for p in app.rglob("*") if p.is_file()}
    capsys.readouterr()
    assert main(["nuevo", "recurso", "producto", "nombre"]) == 1
    assert antes == {p: p.read_bytes() for p in app.rglob("*") if p.is_file()}


def test_exportar_piezas_heredadas(app):
    # crud vive en las plantillas de next: next-fullstack las exporta igual.
    assert main(["plantillas", "exportar", "crud"]) == 0
    assert list((app / ".andamio/plantillas/next-fullstack/crud").rglob("page.*"))


# --- Detección y menú ----------------------------------------------------------------------


def test_deteccion(en_carpeta):
    assert main(["crear", "next", "mi-web"]) == 0
    assert main(["crear", "next-fullstack", "mi-app"]) == 0
    web, app = en_carpeta / "mi-web", en_carpeta / "mi-app"
    next_, fullstack = stacks.por_clave("next"), stacks.por_clave("next-fullstack")
    assert buscar_proyecto(web / "app") == (next_, web)
    assert buscar_proyecto(app / "app") == (fullstack, app)
    assert buscar_proyecto(app / "prisma") == (fullstack, app)


def test_menu(en_carpeta, respuestas):
    respuestas(["10", "1", "mi app", "s"])  # 10: full stack, 1: TypeScript
    assert main([]) == 0
    assert (en_carpeta / "mi-app/proxy.ts").is_file()
    respuestas(["9", "2", "mi web", "s"])  # 9: frontend, 2: JavaScript
    assert main([]) == 0
    assert (en_carpeta / "mi-web/app/layout.jsx").is_file()


# --- Con Node: instalar, compilar y usar en el navegador ----------------------------------


def _esperar(url: str, proceso: subprocess.Popen) -> None:
    for _ in range(120):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except urllib.error.HTTPError:
            return
        except OSError:
            if proceso.poll() is not None:
                pytest.fail("Next.js terminó al arrancar")
            time.sleep(0.5)
    pytest.fail(f"No respondió {url}")


def _compilar_y_probar(raiz: Path, puerto: int, entorno: dict | None = None, url_api: str = "") -> None:
    """next build, next start y el CRUD en Chromium (el mismo script que para React). Con
    url_api, además la búsqueda y las páginas de la lista (carga 25 productos en esa API)."""
    ejecutar([NPM, "run", "build"], raiz, env=entorno)
    servidor = subprocess.Popen(
        [NODE, "node_modules/next/dist/bin/next", "start", "-p", str(puerto), "-H", "127.0.0.1"],
        cwd=raiz,
        # API_URL la lee el servidor al atender cada pedido (el puente), no al compilar.
        env={**os.environ, **(entorno or {})},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        url = f"http://127.0.0.1:{puerto}"
        _esperar(url, servidor)
        resultado = ejecutar(["node", str(SCRIPT_NAVEGADOR), url], raiz, env={"NO_PROXY": "127.0.0.1,localhost"})
        assert resultado.stdout.count("ok - ") == 10, resultado.stdout
        if url_api:
            resultado = ejecutar(["node", str(SCRIPT_BUSQUEDA), url, url_api], raiz, env={"NO_PROXY": "127.0.0.1,localhost"})
            assert resultado.stdout.count("ok - ") == 6, resultado.stdout
    finally:
        servidor.terminate()
        servidor.wait(timeout=30)


@pytest.mark.lento
@requiere_node
@requiere_playwright
def test_fullstack_instala_migra_pasa_tests_y_funciona_en_el_navegador(app, variante):
    npm_install(app)
    if variante == "js":
        assert main(["nuevo", "recurso", "producto", *CAMPOS, "--migrar"]) == 0
    else:
        assert main(["nuevo", "recurso", "producto", *CAMPOS]) == 0
        ejecutar([NPX, "prisma", "migrate", "dev", "--name", "productos"], app)
    assert main(["nuevo", "crud", "producto", *CAMPOS]) == 0
    resultado = ejecutar([NPM, "test"], app)
    assert resultado_de_node_test(resultado.stdout) == (5, 0), resultado.stdout[-3000:]
    _compilar_y_probar(app, puerto_libre())


@pytest.mark.lento
@requiere_node
@requiere_playwright
# Django manda la lista por páginas ({count, results}); FastAPI, entera (se corta en la web).
@pytest.mark.parametrize("backend", ["django", "fastapi"])
def test_frontend_compila_y_usa_la_api_en_el_navegador(backend, web, variante, en_carpeta, monkeypatch):
    pytest.importorskip(backend)
    for argumentos in (["componente", "Tarjeta"], ["pagina", "Contacto"], ["hook", "contador"], ["servicio", "cliente", "nombre"], ["crud", "producto", *CAMPOS]):
        assert main(["nuevo", *argumentos]) == 0
    npm_install(web)
    puerto = puerto_libre()
    # La API tiene que aceptar pedidos de la web (CORS), que va a estar en ese puerto.
    with api_en_marcha(backend, en_carpeta, monkeypatch, [["producto", *CAMPOS]], cors=f"http://127.0.0.1:{puerto}") as url_api:
        # La dirección de la API la usa el servidor de Next.js (el puente app/api/[...ruta]).
        _compilar_y_probar(web, puerto, {"API_URL": url_api}, url_api=url_api)



# --- Login (next: contra la API de Django, FastAPI o Express) -----------------------------


def test_login(web, variante):
    ext, extx = EXT[variante]
    assert main(["nuevo", "login"]) == 0
    for archivo in (
        f"services/authService.{ext}",
        f"sesion/sesion.{ext}",
        f"sesion/RutaProtegida.{extx}",
        f"sesion/MenuSesion.{extx}",
        f"sesion/index.{ext}",
        f"app/ingresar/page.{extx}",
        f"app/ingresar/FormularioIngreso.{extx}",
        f"app/registro/page.{extx}",
        f"app/registro/FormularioRegistro.{extx}",
    ):
        assert (web / archivo).is_file(), archivo
    # Lo que usa hooks es del navegador; la página de /ingresar, del servidor.
    for archivo in (f"sesion/sesion.{ext}", f"sesion/RutaProtegida.{extx}", f"sesion/MenuSesion.{extx}", f"app/ingresar/FormularioIngreso.{extx}"):
        assert leer(web / archivo).startswith("'use client';"), archivo
    assert not leer(web / f"app/ingresar/page.{extx}").startswith("'use client'")
    assert "await searchParams" in leer(web / f"app/ingresar/page.{extx}")
    # El servidor no sabe quién ingresó: useSesion() tiene lo que ve el servidor.
    sesion = leer(web / f"sesion/sesion.{ext}")
    assert "() => EN_EL_SERVIDOR)" in sesion and "alVencerLaSesion(() => cambiar(" in sesion
    assert "import { alVencerLaSesion } from '@/services/http';" in sesion
    # BFF: el token no toca el navegador. /api/token deja una cookie httpOnly y el puente la
    # convierte en Authorization: Bearer para la API.
    for texto in (sesion, leer(web / f"services/authService.{ext}"), leer(web / f"services/http.{ext}")):
        assert "localStorage" not in texto and "guardarToken" not in texto
    for archivo in (f"app/api/token/route.{ext}", f"app/api/salir/route.{ext}", f"app/api/[...ruta]/route.{ext}", f"lib/apiExterna.{ext}"):
        assert (web / archivo).is_file(), archivo
    token = leer(web / f"app/api/token/route.{ext}")
    assert "cookieDeSesion(access, request)" in token and "status: 204" in token  # el token no vuelve a la página
    externa = leer(web / f"lib/apiExterna.{ext}")
    assert "HttpOnly; SameSite=Lax" in externa and "Authorization', `Bearer ${token}`" in externa
    # La IP para el límite de registros: X-Real-IP (Railway la pisa con la real; X-Forwarded-For
    # lo reenvía como viene). Y un POST de otro sitio no se reenvía.
    assert "request.headers.get('x-real-ip')?.trim()" in externa and "cabeceras.set('X-Real-IP', ip)" in externa
    assert "X-Forwarded-For'," not in externa  # Railway lo reenvía como viene: se puede inventar
    assert "request.headers.get('x-forwarded-host') ?? request.headers.get('host')" in externa
    assert "status: 403" in externa
    navbar = leer(web / f"components/Navbar/Navbar.{extx}")
    assert "import { MenuSesion } from '@/sesion';" in navbar and "<MenuSesion />" in navbar
    # El Layout no cambia sin --obligatorio.
    assert "'use client'" not in leer(web / f"components/Layout/Layout.{extx}")


def test_pagina_y_crud_protegidos(web, variante):
    _, extx = EXT[variante]
    assert main(["nuevo", "login"]) == 0
    assert main(["nuevo", "pagina", "Perfil", "--protegido"]) == 0
    assert main(["nuevo", "pagina", "Contacto"]) == 0
    assert main(["nuevo", "crud", "producto", *CAMPOS, "--protegido"]) == 0
    assert "<RutaProtegida>{children}</RutaProtegida>" in leer(web / f"app/perfil/layout.{extx}")
    assert not (web / f"app/contacto/layout.{extx}").exists()
    for ruta in ("nuevo", "[id]/editar"):
        assert "<RutaProtegida>" in leer(web / f"app/productos/{ruta}/layout.{extx}")
    assert not (web / f"app/productos/layout.{extx}").exists()  # la lista y el detalle son libres
    # El enlace de la página protegida va en el menú de la sesión; los demás, en el Navbar.
    assert '<Link href="/perfil">Perfil</Link>' in leer(web / f"sesion/MenuSesion.{extx}")
    navbar = leer(web / f"components/Navbar/Navbar.{extx}")
    assert "/perfil" not in navbar and '<Link href="/contacto">' in navbar and '<Link href="/productos">' in navbar


def test_protegido_sin_login(web, capsys):
    assert main(["nuevo", "pagina", "Perfil", "--protegido"]) == 1
    assert "nuevo login" in capsys.readouterr().err
    assert not (web / "app/perfil").exists()


def test_login_obligatorio_y_sin_registro(web, variante):
    ext, extx = EXT[variante]
    assert main(["nuevo", "login", "--obligatorio", "--sin-registro"]) == 0
    layout = leer(web / f"components/Layout/Layout.{extx}")
    assert layout.startswith("'use client';\n")
    assert "import { useLoginObligatorio } from '@/sesion';" in layout
    assert layout.index("useLoginObligatorio();") < layout.index("<Navbar />")
    assert not (web / "app/registro").exists()
    assert "Registrate" not in leer(web / f"app/ingresar/FormularioIngreso.{extx}")
    assert "next/link" not in leer(web / f"app/ingresar/FormularioIngreso.{extx}")
    assert "/registro" not in leer(web / f"sesion/MenuSesion.{extx}")


def test_login_obligatorio_en_un_proyecto_sin_layout(web, capsys):
    (web / "components/Layout/Layout.tsx").unlink(missing_ok=True)
    (web / "components/Layout/Layout.jsx").unlink(missing_ok=True)
    assert main(["nuevo", "login", "--obligatorio"]) == 1
    assert "--protegido" in capsys.readouterr().err


# El services/http de los proyectos creados antes del puente: le pide directo a la API y
# guarda el token en localStorage.
HTTP_ANTERIOR = """export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api');
export function leerToken() { return localStorage.getItem('token'); }
export const http = { get: (ruta) => fetch(API_URL + ruta).then((r) => r.json()) };
"""


def test_login_con_un_http_anterior(web, variante, capsys):
    """Un proyecto creado antes: el login con cookie no puede usar su http (localStorage)."""
    ext, _ = EXT[variante]
    (web / f"services/http.{ext}").write_text(HTTP_ANTERIOR, encoding="utf-8")
    capsys.readouterr()
    assert main(["nuevo", "login"]) == 1
    error = capsys.readouterr().err
    assert "localStorage" in error and "Borralo y generá el login de nuevo" in error
    assert not (web / "sesion").exists()


def test_crud_en_un_proyecto_con_un_http_anterior(web, variante):
    """Su http no pasa por /api/: el crud lo sigue usando y no agrega el puente."""
    ext, _ = EXT[variante]
    (web / f"services/http.{ext}").write_text(HTTP_ANTERIOR, encoding="utf-8")
    assert main(["nuevo", "crud", "producto", *CAMPOS]) == 0
    assert leer(web / f"services/http.{ext}") == HTTP_ANTERIOR
    assert not (web / "app/api").exists() and not (web / "lib").exists()


# --- Login de next-fullstack (la API propia, la cookie httpOnly y proxy.ts) -------------


def test_login_fullstack(app, variante):
    ext, extx = EXT[variante]
    assert main(["nuevo", "login"]) == 0
    for archivo in (
        *(f"app/api/{r}/route.{ext}" for r in ("token", "token/refresh", "registro", "yo", "salir")),
        *(f"lib/{n}.{ext}" for n in ("tokens", "sesion", "usuarios", "paginasProtegidas")),
        f"tests/login.test.{ext}",
        "http/login.http",
        # Lo mismo que en next (las plantillas de next, combinadas)...
        f"sesion/RutaProtegida.{extx}",
        f"app/ingresar/FormularioIngreso.{extx}",
        # ...con la sesión en la cookie, como en next.
        f"services/authService.{ext}",
        f"sesion/sesion.{ext}",
    ):
        assert (app / archivo).is_file(), archivo
    # La API es la de este proyecto: sin el puente a otra API.
    assert not (app / f"app/api/[...ruta]/route.{ext}").exists() and not (app / f"lib/apiExterna.{ext}").exists()
    assert "import { prisma }" in leer(app / f"app/api/token/route.{ext}")  # la de full stack, no la del puente
    assert "guardarToken" not in leer(app / f"services/authService.{ext}")
    assert "'/salir/'" in leer(app / f"services/authService.{ext}")
    assert "leerToken" not in leer(app / f"sesion/sesion.{ext}")
    assert "HttpOnly" in leer(app / f"lib/tokens.{ext}")
    assert "model Usuario {" in leer(app / "prisma/schema.prisma")
    assert "SECRET_KEY=" in leer(app / ".env")
    proxy = leer(app / f"proxy.{ext}")
    assert "import { pedirIngreso } from '@/lib/paginasProtegidas';" in proxy
    assert proxy.index("return cors(request);") < proxy.index("await pedirIngreso(request)")
    assert "const TODAS = false;" in leer(app / f"lib/paginasProtegidas.{ext}")
    assert '"jose"' in leer(app / "package.json")


def test_fullstack_protegido(app, variante):
    ext, extx = EXT[variante]
    assert main(["nuevo", "login", "--obligatorio"]) == 0
    assert "const TODAS = true;" in leer(app / f"lib/paginasProtegidas.{ext}")
    assert main(["nuevo", "pagina", "Perfil", "--protegido"]) == 0
    assert main(["nuevo", "recurso", "pedido", "cliente:str", "--protegido"]) == 0
    assert main(["nuevo", "crud", "pedido", "cliente:str", "--protegido"]) == 0
    protegidas = leer(app / f"lib/paginasProtegidas.{ext}")
    assert "'/perfil',\n  '/pedidos/nuevo',\n  '/pedidos/[id]/editar',\n" in protegidas
    assert (app / f"app/perfil/layout.{extx}").is_file()
    lista, detalle = leer(app / f"app/api/pedidos/route.{ext}"), leer(app / f"app/api/pedidos/[id]/route.{ext}")
    assert "import { pedirSesion } from '@/lib/sesion';" in lista
    assert lista.count("await pedirSesion(request)") == 1  # crear; listar es libre
    assert detalle.count("await pedirSesion(request)") == 3  # reemplazar, modificar y eliminar
    pruebas = leer(app / f"tests/pedidos.test.{ext}")
    assert "usarToken(token);" in pruebas and "test('sin login no se puede crear'" in pruebas


def test_fullstack_recurso_protegido_sin_login(app, capsys):
    assert main(["nuevo", "recurso", "pedido", "cliente:str", "--protegido"]) == 1
    assert "nuevo login" in capsys.readouterr().err


def test_fullstack_login_con_un_proxy_anterior(app, variante, capsys):
    ext, _ = EXT[variante]
    (app / f"proxy.{ext}").write_text("export function proxy() {}\nexport const config = { matcher: '/api/:path*' };\n", encoding="utf-8")
    capsys.readouterr()
    assert main(["nuevo", "login"]) == 0
    salida = capsys.readouterr().out
    assert "await pedirIngreso(request)" in salida  # qué pegar
    assert "matcher" in salida
