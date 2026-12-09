"""Stacks de Next.js (App Router), en TypeScript o JavaScript.

- `next`: frontend que usa una API hecha con andamio (Django, FastAPI o Express).
- `next-fullstack`: la misma aplicación, con su propia API (Route Handlers en app/api/)
  y base de datos (Prisma + SQLite). La API cumple el mismo contrato que las otras,
  así que también la pueden usar React o React Native.

`next-fullstack` extiende `next`: su proyecto suma archivos al de `next`, y las piezas de
interfaz (componente, página, hook, servicio y CRUD) usan las mismas plantillas.
"""

from __future__ import annotations

import dataclasses
import secrets
from pathlib import Path

from andamio.estilos import piezas_de_estilos
from andamio.nucleo import consola
from andamio.nucleo.errores import AndamioError
from andamio.nucleo.nombres import Nombre, pluralizar
from andamio.stacks import _js, express
from andamio.stacks.base import Insercion, Pieza, Solicitud, Stack

_MARCADORES = {**_js.MARCADORES_EXTENSION, "api_por_defecto": "dirección de la API si no hay API_URL en el .env (lib/apiExterna)"}

# El puente con la API (BFF): las páginas piden a /api/ de esta app y app/api/[...ruta] lo
# reenvía a la API (Django, FastAPI o Express) con el token de la cookie httpOnly del login.
# Lo traen servicio, crud y login junto con services/http (si todavía no está).
_PUENTE = frozenset(f"{ruta}.{ext}" for ruta in ("app/api/[...ruta]/route", "lib/apiExterna") for ext in ("ts", "js"))
_HTTP = frozenset({"services/http.ts", "services/http.js"})
# Una página de una lista con búsqueda (buscar() de los servicios): la traen servicio y crud.
_PAGINAS = frozenset({"services/paginas.ts", "services/paginas.js"})


def _http_anterior(raiz: Path) -> bool:
    """Si el proyecto tiene un services/http de antes del puente: le pide directo a la API y
    guarda el token en localStorage."""
    for ext in ("ts", "js"):
        try:
            texto = (raiz / "services" / f"http.{ext}").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        return "localStorage" in texto or "NEXT_PUBLIC_API_URL" in texto
    return False


def _puente_a_omitir(sol: Solicitud) -> frozenset[str]:
    """Pieza.omitir: con un services/http anterior (que no pasa por /api/), el puente no sirve."""
    return _PUENTE if _http_anterior(sol.raiz) else frozenset()

# Carpetas de app/ que no pueden ser una página: api es la de la API (Route Handlers).
_RUTAS_RESERVADAS = {"api": "app/api es la carpeta de la API (Route Handlers)"}


def _validar_ruta(carpeta: str) -> None:
    if carpeta in _RUTAS_RESERVADAS:
        raise AndamioError(f"No se puede crear la página /{carpeta}: {_RUTAS_RESERVADAS[carpeta]}.", "Elegí otro nombre.")


def _validar_pagina(raiz: Path, nombre: Nombre) -> None:
    _js.validar_componente(raiz, nombre)
    _validar_ruta(nombre.kebab)


def _validar_crud(raiz: Path, nombre: Nombre) -> None:
    _js.validar_componente(raiz, nombre)
    _validar_ruta("-".join(nombre.plural_palabras))


def _enlace(texto: str, condicion=None) -> Insercion:
    """El enlace en el menú (components/Navbar). En los proyectos anteriores, sin Navbar, el
    menú está en app/layout."""
    return Insercion(
        "components/Navbar/Navbar.@@extx@@",
        texto,
        marcador="enlaces",
        descripcion="enlace en el menú",
        ubicacion="dentro de <nav>",
        comentario="{/*",
        condicion=condicion,
        alternativa=Insercion(
            "app/layout.@@extx@@", texto, marcador="enlaces", descripcion="enlace en el menú", ubicacion="dentro de <nav>", comentario="{/*"
        ),
    )


# --- --protegido (pagina y crud): un layout de la carpeta con RutaProtegida, del login ------


def _protegido(sol: Solicitud) -> bool:
    return bool(sol.opciones.get("protegido"))


def _publico(sol: Solicitud) -> bool:
    return not _protegido(sol)


def _validar_protegido(sol: Solicitud) -> None:
    if _protegido(sol) and not any((sol.raiz / "sesion" / f"RutaProtegida.{ext}").is_file() for ext in ("tsx", "jsx")):
        raise AndamioError(
            "--protegido usa RutaProtegida (sesion/), que genera el login, y todavía no está.",
            f"Generá primero el login: {consola.programa()} nuevo login",
        )


def _lectura_protegido(sol: Solicitud, carpeta: str) -> str:
    """Para el orden de lectura: el layout de --protegido (vacío si no se pidió)."""
    return f"{carpeta}/layout.{_js.MARCADORES_VARIANTE[sol.variante or 'ts']['extx']}" if _protegido(sol) else ""


def _contexto_pagina(sol: Solicitud) -> dict[str, str]:
    _validar_protegido(sol)
    return {"lectura_protegido": _lectura_protegido(sol, f"app/{sol.nombre.kebab}")}


def _validar_servicio_con_buscar(sol: Solicitud) -> None:
    """La lista del crud usa buscar() (búsqueda y páginas): un servicio generado antes no lo tiene."""
    ext = _js.MARCADORES_VARIANTE[sol.variante or "ts"]["ext"]
    archivo = sol.raiz / "services" / f"{sol.nombre.camel}Service.{ext}"
    try:
        texto = archivo.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return  # no existe: el crud lo crea con buscar()
    if "  buscar: " not in texto:
        raise AndamioError(
            f"Tu services/{archivo.name} es de una versión anterior: no tiene buscar(), que usa la lista del crud "
            "(búsqueda y páginas).",
            f"Agregale esta línea en {sol.nombre.camel}Service (y el import de pedirPagina, de services/paginas): "
            f"buscar: (busqueda = '', pagina = 1) => pedirPagina(RUTA, busqueda, pagina), "
            "o borralo y generá el crud de nuevo.",
        )


def _contexto_crud(sol: Solicitud) -> dict[str, str]:
    _validar_protegido(sol)
    _validar_servicio_con_buscar(sol)
    # contexto_crud es el de React (con <RutaProtegida> en las rutas de App): acá se protege
    # con un layout, así que se calcula sin --protegido.
    contexto = _js.contexto_crud(dataclasses.replace(sol, opciones={**sol.opciones, "protegido": False}))
    contexto["lectura_protegido"] = _lectura_protegido(sol, f"app/{'-'.join(sol.nombre.plural_palabras)}/nuevo")
    return contexto


_MARCADOR_LECTURA = {"lectura_protegido": "con --protegido: el layout que pide ingresar, para el orden de lectura (vacío si no)"}


def _layouts_a_omitir(*rutas: str, otros=None):
    """Pieza.omitir: los layout.* de --protegido, si no se pidió (y los de `otros`, si hay)."""

    def omitir(sol: Solicitud) -> frozenset[str]:
        extra = otros(sol) if otros else frozenset()
        return extra if _protegido(sol) else extra | frozenset(f"{r}/layout.{x}" for r in rutas for x in ("tsx", "jsx"))

    return omitir


def _enlace_con_sesion(texto: str) -> Insercion:
    """El enlace de una página --protegido: en el menú de la sesión (solo se ve si alguien
    ingresó). Si MenuSesion no tiene el marcador, en el menú."""
    return Insercion(
        "sesion/MenuSesion.@@extx@@",
        texto,
        marcador="enlaces_sesion",
        descripcion="enlace en el menú, solo con sesión",
        ubicacion="dentro de MenuSesion, antes del nombre del usuario",
        comentario="{/*",
        condicion=_protegido,
        alternativa=_enlace(texto),
    )


def _export(componente: str) -> Insercion:
    return Insercion(
        "components/index.@@ext@@",
        f"export {{ {componente} }} from './{componente}';",
        descripcion=f"export de {componente}",
        comentario="//",
        crear_si_falta=True,
    )


COMPONENTE = Pieza(
    clave="componente",
    titulo="Componente",
    descripcion="componente con sus estilos (.module.css)",
    ejemplo="Tarjeta",
    formas=("pascal",),
    validar_nombre=_js.validar_componente,
    marcadores=_MARCADORES,
    existe_si=("components/@@Nombre@@",),
    inserciones=(_export("@@Nombre@@"),),
    siguiente_paso=["# Usalo en una página:", "import { @@Nombre@@ } from '@/components';"],
)

HOOK = Pieza(
    clave="hook",
    titulo="Hook",
    descripcion="función use... para reutilizar estado y lógica",
    ejemplo="contador",
    formas=("use@@Nombre@@",),
    ajustar_palabras=_js.sin_prefijo_use,
    validar_nombre=_js.validar_hook,
    marcadores=_MARCADORES,
    existe_si=("hooks/use@@Nombre@@.@@ext@@",),
    siguiente_paso=[
        "# Usalo en un componente que empiece con 'use client':",
        "import { use@@Nombre@@ } from '@/hooks/use@@Nombre@@';",
    ],
)

PAGINA = Pieza(
    clave="pagina",
    lectura=(
        ('app/@@nombreKebab@@/page.@@extx@@', 'la página (/@@nombreKebab@@)'),
        ('@@lectura_protegido@@', 'con --protegido: la envuelve con RutaProtegida (pide ingresar)'),
        ('components/Navbar/Navbar.@@extx@@', 'el enlace en el menú'),
    ),
    titulo="Página",
    descripcion="página con su ruta y su enlace en el menú",
    ejemplo="Contacto",
    formas=("@@Nombre@@Page", "ruta /@@nombreKebab@@"),
    ajustar_palabras=_js.sin_sufijo("page", "pagina"),
    validar_nombre=_validar_pagina,
    opciones=frozenset({"protegido"}),
    contexto=_contexto_pagina,
    marcadores={**_MARCADORES, **_MARCADOR_LECTURA},
    existe_si=("app/@@nombreKebab@@",),
    omitir=_layouts_a_omitir("app/@@nombreKebab@@"),
    inserciones=(
        _enlace('<Link href="/@@nombreKebab@@">@@nombreTitulo@@</Link>', _publico),
        _enlace_con_sesion('<Link href="/@@nombreKebab@@">@@nombreTitulo@@</Link>'),
    ),
    siguiente_paso=["npm run dev", "http://localhost:3000/@@nombreKebab@@"],
)

SERVICIO = Pieza(
    clave="servicio",
    lectura=(
        ('services/@@nombreCamel@@Service.@@ext@@', 'las funciones para usar /api/@@plural@@/'),
        ('services/http.@@ext@@', 'lo común a todas las llamadas: van a /api/ de esta app, y los errores'),
        ('app/api/[...ruta]/route.@@ext@@', 'el puente: reenvía cada pedido a la API (API_URL en el .env)'),
    ),
    titulo="Servicio",
    descripcion="funciones para usar un recurso de la API (Django, FastAPI o Express)",
    ejemplo="producto nombre:str precio:decimal stock:int",
    formas=("@@Nombre@@", "@@nombreCamel@@Service"),
    usa_campos=True,
    usa_plural=True,
    contexto=_js.contexto_servicio,
    marcadores={**_js.MARCADORES_SERVICIO, **_MARCADORES},
    existe_si=("services/@@nombreCamel@@Service.@@ext@@",),
    si_no_existe=_HTTP | _PUENTE | _PAGINAS,
    omitir=_puente_a_omitir,
    **_js.OPCION_SOLO,
    siguiente_paso=[
        "# Usalo en un componente que empiece con 'use client':",
        "import { @@nombreCamel@@Service } from '@/services/@@nombreCamel@@Service';",
        "# Necesita la API andando (Django, FastAPI o Express) con el recurso /api/@@plural@@/",
    ],
)

CRUD = Pieza(
    clave="crud",
    lectura=(
        ('services/@@nombreCamel@@Service.@@ext@@', 'cómo se habla con la API (/api/@@plural@@/)'),
        ('app/@@pluralKebab@@/page.@@extx@@', 'la lista (/@@pluralKebab@@): búsqueda y páginas en la dirección (?search=, ?page=)'),
        ('services/paginas.@@ext@@', 'buscar() pide una página de la lista (de a 20), con Django o con las otras APIs'),
        ('components/@@Nombre@@Detalle/@@Nombre@@Detalle.@@extx@@', 'muestra uno y avisa con onEditar / onEliminar'),
        ('app/@@pluralKebab@@/[id]/page.@@extx@@', 'la página del detalle (con eliminar)'),
        ('app/@@pluralKebab@@/@@Nombre@@Formulario.@@extx@@', 'el formulario, que usan nuevo y editar'),
        ('@@lectura_protegido@@', 'con --protegido: agregar y editar piden ingresar (RutaProtegida)'),
    ),
    titulo="CRUD completo",
    descripcion="lista, detalle y formulario conectados a la API, con sus rutas",
    ejemplo="producto nombre:str precio:decimal stock:int",
    formas=("@@Nombre@@", "ruta /@@pluralKebab@@"),
    usa_campos=True,
    usa_plural=True,
    opciones=frozenset({"protegido"}),
    contexto=_contexto_crud,
    validar_nombre=_validar_crud,
    marcadores={**_js.MARCADORES_CRUD, **_MARCADORES, **_MARCADOR_LECTURA},
    existe_si=("app/@@pluralKebab@@", "components/@@Nombre@@Detalle"),
    omitir=_layouts_a_omitir("app/@@pluralKebab@@/nuevo", "app/@@pluralKebab@@/[id]/editar", otros=_puente_a_omitir),
    si_no_existe=_PUENTE
    | frozenset(
        {
            "services/http.ts",
            "services/http.js",
            "services/@@nombreCamel@@Service.ts",
            "services/@@nombreCamel@@Service.js",
            "hooks/useConsulta.ts",
            "hooks/useConsulta.js",
        }
    )
    | _PAGINAS,
    inserciones=(_enlace('<Link href="/@@pluralKebab@@">@@titulo@@</Link>'), _export("@@Nombre@@Detalle")),
    siguiente_paso=[
        "npm run dev",
        "http://localhost:3000/@@pluralKebab@@",
        "# Necesita la API andando (Django, FastAPI o Express), con el recurso /api/@@plural@@/ generado con los mismos campos.",
    ],
)


# --- Login (nuevo login): contra la API de Django, FastAPI o Express ----------------------


def _con_registro(sol: Solicitud) -> bool:
    return not sol.opciones.get("sin_registro")


def _obligatorio(sol: Solicitud) -> bool:
    return bool(sol.opciones.get("obligatorio"))


def _http_del_proyecto(sol: Solicitud) -> str:
    """El services/http del proyecto ("" si no se puede leer; si no existe, el que se crea)."""
    ext = _js.MARCADORES_VARIANTE[sol.variante or "ts"]["ext"]
    try:
        return (sol.raiz / "services" / f"http.{ext}").read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return "alVencerLaSesion"
    except (OSError, UnicodeDecodeError):
        return ""


def _validar_obligatorio(sol: Solicitud) -> None:
    """--obligatorio pide ingresar en el Layout: hace falta el de los proyectos nuevos."""
    ext = _js.MARCADORES_VARIANTE[sol.variante or "ts"]["extx"]
    try:
        texto = (sol.raiz / "components" / "Layout" / f"Layout.{ext}").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        texto = ""
    if "andamio:layout" not in texto or "andamio:directivas" not in texto:
        raise AndamioError(
            f"--obligatorio pide ingresar en el Layout (components/Layout/Layout.{ext}), y este proyecto no lo tiene.",
            "Los proyectos de Next.js creados con andamio 1.7 o más nuevo lo traen (Navbar, Footer y Layout). "
            f"En este, protegé las páginas de a una: {consola.programa()} nuevo pagina Perfil --protegido",
        )


def _contexto_login(sol: Solicitud, fullstack: bool = False) -> dict[str, str]:
    if _obligatorio(sol):
        _validar_obligatorio(sol)
    http = _http_del_proyecto(sol)
    ext = _js.MARCADORES_VARIANTE[sol.variante or "ts"]["ext"]
    # El login deja el token en una cookie httpOnly: las páginas tienen que pedir a /api/ de
    # esta app (el puente), no directo a la API. En full stack la API ya es /api/.
    if not fullstack and _http_anterior(sol.raiz):
        raise AndamioError(
            f"Tu services/http.{ext} es de una versión anterior: le pide directo a la API y guarda el token en localStorage, "
            "donde cualquier script de la página lo puede leer.",
            f"Borralo y generá el login de nuevo: andamio crea el nuevo, que pasa por /api/ de esta app (app/api/[...ruta]) "
            f"y deja el token en una cookie httpOnly. Tus servicios lo siguen usando igual (http.get, http.post...). "
            f"Después, en el .env: API_URL=<la dirección de la API>. Para ver cómo queda: {consola.programa()} crear next prueba",
        )
    avisa = "alVencerLaSesion" in http
    registro = _con_registro(sol)
    explicacion = (
        ["// Si la API responde 401 a un pedido con el token (venció), se cierra la sesión: las", "// páginas protegidas llevan a /ingresar."]
        if sol.guia
        else []
    )
    return {
        "importar_http": "import { alVencerLaSesion } from '@/services/http';" if avisa else "",
        "al_vencer": "\n".join([*explicacion, "alVencerLaSesion(() => cambiar({ usuario: null, cargando: false }));", ""]) if avisa else "",
        "importar_link": "import Link from 'next/link';" if registro else "",
        "pie_ingresar": "\n".join(
            ["<p>", "  ¿No tenés cuenta? <Link href={{ pathname: '/registro', query: { desde: destino } }}>Registrate</Link>", "</p>"]
        )
        if registro
        else "",
        "enlace_registro": '<Link href="/registro">Registrarse</Link>' if registro else "",
        "y_registrarse": " y Registrarse" if registro else "",
        "lectura_layout": f"components/Layout/Layout.{_js.MARCADORES_VARIANTE[sol.variante or 'ts']['extx']}" if _obligatorio(sol) else "",
        "guardia_layout": "\n".join(
            (["// Toda la app pide ingresar (nuevo login --obligatorio): sin sesión, solo se ven /ingresar", "// y /registro, sin el menú ni el pie."] if sol.guia else [])
            + [
                "const { esDelLogin, pedirIngreso } = useLoginObligatorio();",
                "if (esDelLogin) {",
                "  return <main className={styles.contenido}>{children}</main>;",
                "}",
                "if (pedirIngreso) {",
                "  return pedirIngreso;",
                "}",
                "",
            ]
        ),
    }


def _validar_login(raiz: Path, nombre: Nombre) -> None:
    if nombre.snake != "sesion":
        raise AndamioError(
            "En Next.js el login no lleva nombre: genera sesion/ y las páginas /ingresar y /registro.",
            f"Ejemplo: {consola.programa()} nuevo login",
        )
    for carpeta in ("ingresar", "registro"):
        if (raiz / "app" / carpeta).exists():
            raise AndamioError(f"Ya hay una página en app/{carpeta}: el login usa esa ruta.", "Cambiale el nombre a la tuya y generá el login de nuevo.")


def _registro_a_omitir(sol: Solicitud) -> frozenset[str]:
    if _con_registro(sol):
        return frozenset()
    return frozenset(f"app/registro/{a}" for a in ("page.tsx", "page.jsx", "FormularioRegistro.tsx", "FormularioRegistro.jsx", "registro.module.css"))


def _pasos_login(sol: Solicitud) -> list[str]:
    pasos = [
        "# La API con el login (Django, FastAPI o Express, en su carpeta): python -m andamio nuevo login",
        "# Su dirección va en el .env de esta app: API_URL=http://localhost:8000/api",
        "# En Railway: API_URL por la red privada (http://<api>.railway.internal:<puerto>/api; NUM_PROXIES ya vale 1 en la API),",
        "# así el límite de registros cuenta la IP de cada persona (X-Real-IP) y no la del servidor.",
        "npm run dev",
        "http://localhost:3000/ingresar",
        "# Para que una página pida ingresar:",
        f"{consola.programa()} nuevo pagina Perfil --protegido",
    ]
    if "alVencerLaSesion" not in _http_del_proyecto(sol):
        pasos += [
            "# Tu services/http es de una versión anterior: cuando el token vence (60 minutos), las",
            "# páginas muestran el error 401 en lugar de volver a pedir el ingreso. Para eso, agregale",
            "# alVencerLaSesion y el control del 401, como en un proyecto nuevo.",
        ]
    return pasos


def _insercion_layout(texto: str, marcador: str, descripcion: str, ubicacion: str) -> Insercion:
    return Insercion(
        "components/Layout/Layout.@@extx@@", texto, marcador=marcador, descripcion=descripcion, ubicacion=ubicacion, comentario="//", condicion=_obligatorio
    )


LOGIN = Pieza(
    clave="login",
    lectura=(
        ("services/authService.@@ext@@", "pide el token a la API, crea usuarios y pregunta quién ingresó (/api/yo/)"),
        ("sesion/sesion.@@ext@@", "la sesión: useSesion() (quién ingresó), ingresar, registrarse y salir"),
        ("sesion/RutaProtegida.@@extx@@", "si nadie ingresó, lleva a /ingresar (y después vuelve)"),
        ("@@lectura_layout@@", "con --obligatorio: pide ingresar antes de mostrar el menú, el pie y la página"),
        ("app/ingresar/page.@@extx@@", "la página /ingresar (del servidor: lee ?desde=)"),
        ("app/ingresar/FormularioIngreso.@@extx@@", "el formulario para ingresar (del navegador)"),
        ("app/registro/FormularioRegistro.@@extx@@", "el formulario para crear una cuenta"),
        ("sesion/MenuSesion.@@extx@@", "Ingresar, o quién ingresó y Salir, en el menú"),
        ("app/api/token/route.@@ext@@", "ingresar: pide el token a la API y lo deja en una cookie httpOnly"),
        ("lib/apiExterna.@@ext@@", "el puente: reenvía cada pedido a la API con el token de la cookie"),
        ("services/http.@@ext@@", "pide a /api/ de esta app (la cookie viaja sola); un 401 cierra la sesión"),
    ),
    titulo="Login",
    descripcion="ingresar y crear una cuenta con la API (token JWT en una cookie httpOnly), y páginas que piden ingresar (--protegido)",
    ejemplo="",
    nombre_defecto="sesion",
    formas=("@@nombre@@/ (rutas /ingresar y /registro)",),
    opciones=frozenset({"sin_registro", "obligatorio"}),
    validar_nombre=_validar_login,
    contexto=_contexto_login,
    marcadores={
        **_MARCADORES,
        "importar_http": "lo que la sesión toma de services/http (alVencerLaSesion, si el http lo tiene)",
        "al_vencer": "cerrar la sesión cuando la API responde 401 (vacío con un http anterior)",
        "importar_link": "el import de Link en el formulario de ingreso (vacío con --sin-registro)",
        "pie_ingresar": "el enlace a /registro debajo del formulario (vacío con --sin-registro)",
        "enlace_registro": "Registrarse en el menú (vacío con --sin-registro)",
        "y_registrarse": "' y Registrarse', para el comentario del menú (vacío con --sin-registro)",
        "lectura_layout": "con --obligatorio: el Layout, para el orden de lectura (vacío si no)",
        "guardia_layout": "con --obligatorio: el Layout muestra /ingresar si nadie ingresó (useLoginObligatorio)",
    },
    existe_si=("sesion",),
    si_no_existe=_HTTP | _PUENTE,
    omitir=_registro_a_omitir,
    inserciones=(
        Insercion(
            "components/Navbar/Navbar.@@extx@@",
            "import { MenuSesion } from '@/sesion';",
            marcador="imports_navbar",
            descripcion="import de MenuSesion",
            ubicacion="arriba, junto a los otros import",
            comentario="//",
            alternativa=Insercion(
                "app/layout.@@extx@@", "import { MenuSesion } from '@/sesion';", marcador="estilos", descripcion="import de MenuSesion", ubicacion="arriba, junto a los otros import", comentario="//"
            ),
        ),
        dataclasses.replace(_enlace("<MenuSesion />"), descripcion="la sesión en el menú"),
        # Con --obligatorio, el Layout pasa a ser del navegador ('use client') y pide ingresar.
        _insercion_layout("'use client';", "directivas", "el Layout es del navegador ('use client')", "en la primera línea del archivo"),
        _insercion_layout("import { useLoginObligatorio } from '@/sesion';", "imports_layout", "import de useLoginObligatorio", "arriba, junto a los otros import"),
        _insercion_layout("@@guardia_layout@@", "layout", "toda la app pide ingresar", "al principio de la función Layout, antes del return"),
    ),
    siguiente_paso=_pasos_login,
)


def _marcadores_variante(api: str) -> dict[str, dict[str, str]]:
    return {v: {**marcadores, "api_por_defecto": api} for v, marcadores in _js.MARCADORES_VARIANTE.items()}


ESTILOS = piezas_de_estilos(
    "app",
    lambda ruta: Insercion(
        "app/layout.@@extx@@",
        f"import './{ruta}';",
        marcador="estilos",
        descripcion="import del CSS",
        ubicacion="junto a import './globals.css'",
        comentario="//",
    ),
    'En JSX: className="...".',
    _js.MARCADORES_EXTENSION,
)

STACK = Stack(
    clave="next",
    titulo="Next.js (frontend)",
    senal="package.json con next",
    detectar=_js.detectar_dependencias("next"),
    tipos=_js.TIPOS,
    piezas={"componente": COMPONENTE, "pagina": PAGINA, "hook": HOOK, "servicio": SERVICIO, "crud": CRUD, "login": LOGIN, **ESTILOS},
    ejemplo_proyecto="mi-web",
    siguiente_paso_proyecto=["cd @@carpeta@@", "npm install", "npm run dev", "http://localhost:3000"],
    contexto_env=lambda: {},
    variantes=_js.VARIANTES,
    detectar_variante=_js.detectar_variante,
    marcadores_variante=_marcadores_variante("http://localhost:8000/api"),
)


# --- Full stack: la API y la base de datos en el mismo proyecto ---------------------------


def _pasos_crud_fullstack(sol: Solicitud) -> list[str]:
    pasos = ["npm run dev", "http://localhost:3000/@@pluralKebab@@"]
    if not (sol.raiz / "app" / "api" / sol.nombre.plural).is_dir():
        campos = " ".join(f"{c.nombre}:{c.tipo}" for c in sol.campos)
        # Si el plural no es el automático, el recurso tiene que usar el mismo (si no, la API
        # queda en otra ruta y las páginas reciben 404).
        plural = f" --plural {sol.nombre.plural}" if sol.nombre.plural_palabras != tuple(pluralizar(sol.nombre.palabras)) else ""
        pasos = [
            "# Las páginas usan la API de este proyecto. Si todavía no generaste el recurso:",
            f"python -m andamio nuevo recurso {sol.nombre.snake} {campos}{plural} --migrar",
            *pasos,
        ]
    return pasos


def _login_fullstack_generado(raiz: Path) -> bool:
    return any((raiz / "lib" / f"sesion.{ext}").is_file() for ext in ("ts", "js"))


_CLAVES_PROTEGIDO = ("import_login", "pedir_sesion", "importar_before", "importar_usar_token", "importar_crear_token", "tests_login")


def _contexto_recurso_protegido(sol: Solicitud) -> dict[str, str]:
    """--protegido: crear, reemplazar, modificar y eliminar piden login (ver es libre, como en Django)."""
    if not _protegido(sol):
        return dict.fromkeys(_CLAVES_PROTEGIDO, "")
    if not _login_fullstack_generado(sol.raiz):
        raise AndamioError(
            "--protegido pide el login, y este proyecto todavía no lo tiene.",
            f"Generá primero el login: {consola.programa()} nuevo login --migrar",
        )
    ext = _js.MARCADORES_VARIANTE[sol.variante or "ts"]["ext"]
    try:
        ayuda = (sol.raiz / "tests" / f"api.{ext}").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        ayuda = ""
    if "usarToken" not in ayuda:
        raise AndamioError(
            f"Tu tests/api.{ext} es de una versión anterior: los tests del recurso no podrían mandar el token.",
            f"Agregale usarToken como en un proyecto nuevo ({consola.programa()} crear next-fullstack prueba) y generá el recurso de nuevo.",
        )
    usuario = f"prueba-{sol.nombre.kebab}"
    explicacion = ["// Pide login (--protegido): sin sesión, responde 401."] if sol.guia else []
    tests = [
        "// --- Login (--protegido) ---------------------------------------------------------",
        *(["// Crear, modificar y eliminar piden login: los tests entran con un usuario."] if sol.guia else []),
        "let token = '';",
        "",
        "before(async () => {",
        "  const usuario = await prisma.usuario.upsert({",
        f"    where: {{ username: '{usuario}' }},",
        "    update: {},",
        f"    create: {{ username: '{usuario}', passwordHash: '-' }}, // no ingresa con contraseña: el token se arma acá",
        "  });",
        "  token = await crearToken(usuario.id, 'access');",
        "  usarToken(token);",
        "});",
        "",
        "test('sin login no se puede crear', async () => {",
        "  usarToken(null);",
        "  try {",
        "    assert.equal((await api.post(URL, DATOS)).status, 401);",
        "    assert.equal((await api.get(URL)).status, 200); // ver es libre",
        "  } finally {",
        "    usarToken(token);",
        "  }",
        "});",
        "",
    ]
    return {
        "import_login": "import { pedirSesion } from '@/lib/sesion';",
        "pedir_sesion": "\n".join([*explicacion, "const usuario = await pedirSesion(request);", "if (usuario instanceof Response) return usuario;"]),
        "importar_before": "before, ",
        "importar_usar_token": ", usarToken",
        "importar_crear_token": f"import {{ crearToken }} from '../lib/tokens{'.js' if ext == 'js' else ''}';",
        "tests_login": "\n".join(tests),
    }


def _contexto_recurso_fullstack(sol: Solicitud) -> dict[str, str]:
    return {**express.contexto_recurso_api("http://localhost:3000/api")(sol), **_contexto_recurso_protegido(sol)}


RECURSO = dataclasses.replace(
    express.RECURSO,
    descripcion="API en app/api/ (Route Handlers), modelo de Prisma, validación y tests",
    existe_si=("app/api/@@plural@@",),
    opciones=frozenset({"migrar", "protegido"}),
    contexto=_contexto_recurso_fullstack,
    marcadores={
        **{k: v for k, v in express.RECURSO.marcadores.items() if k != "pide_login"},
        "import_login": "con --protegido: el import de pedirSesion (lib/sesion, del login)",
        "pedir_sesion": "con --protegido: al principio de crear, reemplazar, modificar y eliminar (sin sesión, 401)",
        "importar_crear_token": "con --protegido: el import de crearToken, para el usuario de los tests",
    },
    lectura=(
        ("prisma/schema.prisma", "el modelo @@Nombre@@ (la tabla), al final del archivo"),
        ("app/api/@@plural@@/esquema.@@ext@@", "qué datos acepta la API (validación con Zod)"),
        ("app/api/@@plural@@/route.@@ext@@", "listar y crear (/api/@@plural@@/)"),
        ("app/api/@@plural@@/[id]/route.@@ext@@", "ver, modificar y eliminar uno (/api/@@plural@@/3/)"),
        ("tests/@@plural@@.test.@@ext@@", "los tests: lo que la API tiene que cumplir"),
        ("http/@@plural@@.http", "peticiones para probar la API a mano"),
    ),
    validar_nombre=express.validar_nombre_recurso("app/api"),
    inserciones=(express.INSERCION_MODELO,),
    siguiente_paso=express.pasos_recurso(["npm run dev", "http://localhost:3000/api/@@plural@@/"]),
)

# --- Login propio (next-fullstack): la API con la cookie httpOnly y proxy.ts -------------


def _pagina_protegida(texto: str) -> Insercion:
    """La ruta de una página --protegido en lib/paginasProtegidas (la revisa proxy.ts)."""
    return Insercion(
        "lib/paginasProtegidas.@@ext@@",
        texto,
        marcador="paginas_protegidas",
        descripcion="la página pide ingresar (proxy.ts)",
        ubicacion="dentro de la lista PAGINAS",
        comentario="//",
        condicion=_protegido,
    )


def _validar_login_fullstack(raiz: Path, nombre: Nombre) -> None:
    _validar_login(raiz, nombre)
    if (raiz / "app" / "api" / "token").exists():
        raise AndamioError("Ya hay una API en app/api/token: el login usa esa ruta.", "Cambiale el nombre a la tuya y generá el login de nuevo.")


def _contexto_login_fullstack(sol: Solicitud) -> dict[str, str]:
    return {
        **_contexto_login(sol, fullstack=True),
        "todas": "true" if _obligatorio(sol) else "false",
        "secret_key": secrets.token_urlsafe(48),
        "modelo_usuario": express.MODELO_USUARIO,
    }


def _pasos_login_fullstack(sol: Solicitud) -> list[str]:
    pasos: list[str] = []
    try:
        paquete = (sol.raiz / "package.json").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        paquete = '"jose"'
    if '"jose"' not in paquete:
        # Los proyectos creados antes no traen jose (la librería de los tokens).
        pasos.append("npm install jose@6.2.15")
    if not sol.opciones.get("migrado"):
        pasos.append("npx prisma migrate dev --name usuarios")
    try:
        proxy = next(t for t in ((sol.raiz / f"proxy.{e}").read_text(encoding="utf-8-sig") for e in ("ts", "js") if (sol.raiz / f"proxy.{e}").is_file()))
    except StopIteration:
        proxy = "andamio:paginas"
    if "andamio:paginas" not in proxy:
        pasos += [
            "# Tu proxy es de una versión anterior: solo atiende la API. Para que revise las páginas,",
            "# pegá lo que se indica arriba y cambiá el matcher: ['/((?!_next/static|_next/image|favicon.ico).*)']",
        ]
    return [
        *pasos,
        "npm run dev",
        "http://localhost:3000/ingresar",
        "# Los tests del login se ejecutan con: npm test",
        "# Límites de intentos (registro y login): en Railway la IP real sale de X-Real-IP sola (NUM_PROXIES vale 1 ahí)",
        "# Para que una página pida ingresar:",
        f"{consola.programa()} nuevo pagina Perfil --protegido",
        "# Para que un recurso pida login al crear, modificar y eliminar: nuevo recurso ... --protegido",
    ]


_ENV_PROXIES_FULLSTACK = """
# Cuántos proxies hay delante, para saber la IP real de quien pide (los límites del registro y
# del login, lib/limites): 0 en tu PC (Next.js no da la IP de la conexión: todos los pedidos
# cuentan juntos); 1 en Railway (la de X-Real-IP, que el proxy pisa con la real). Con 1 sin un
# proxy delante, cualquiera podría inventarse la IP.
# Si no la ponés, vale 1 en Railway (lo detecta por RAILWAY_ENVIRONMENT_NAME, que Railway pone
# en todos los servicios) y 0 en cualquier otro lado: en Railway no hace falta cargarla.
# NUM_PROXIES=0"""

LOGIN_FULLSTACK = dataclasses.replace(
    LOGIN,
    descripcion="registro, ingreso y salida con la API de este proyecto (cookie httpOnly), y páginas que piden ingresar",
    lectura=(
        ("prisma/schema.prisma", "el modelo Usuario (la tabla), al final del archivo"),
        ("lib/sesion.@@ext@@", "cómo se guardan las contraseñas (hash) y quién hace cada pedido (pedirSesion)"),
        ("lib/tokens.@@ext@@", "cómo se arman y se leen los tokens, y la cookie httpOnly de la sesión"),
        ("app/api/token/route.@@ext@@", "ingresar: devuelve los tokens y deja la cookie"),
        ("app/api/registro/route.@@ext@@", "crear una cuenta (con las reglas de la contraseña)"),
        ("lib/limites.@@ext@@", "límites de intentos: 10 registros por hora por IP y 5 ingresos fallidos por minuto (20 por hora a una cuenta)"),
        ("lib/paginasProtegidas.@@ext@@", "qué páginas piden ingresar: proxy.ts lo revisa en el servidor"),
        ("sesion/sesion.@@ext@@", "la sesión en las páginas: useSesion() (quién ingresó), ingresar y salir"),
        ("app/ingresar/FormularioIngreso.@@extx@@", "el formulario para ingresar"),
        ("tests/login.test.@@ext@@", "los tests del login"),
        ("http/login.http", "peticiones para registrarse, pedir el token y usarlo"),
    ),
    opciones=frozenset({"sin_registro", "obligatorio", "migrar"}),
    # La API es la de este proyecto: no hace falta el puente a otra API.
    omitir=lambda sol: _registro_a_omitir(sol) | _PUENTE,
    validar_nombre=_validar_login_fullstack,
    contexto=_contexto_login_fullstack,
    marcadores={
        **LOGIN.marcadores,
        "importar_http": "el import de alVencerLaSesion (vacío con un services/http anterior)",
        "todas": "true con --obligatorio: todas las páginas piden ingresar",
        "secret_key": "una clave al azar para firmar los tokens (va al .env)",
        "modelo_usuario": "el model Usuario para prisma/schema.prisma",
    },
    existe_si=("sesion", "app/api/token"),
    inserciones=(
        *LOGIN.inserciones,
        Insercion(
            "prisma/schema.prisma", "@@modelo_usuario@@", marcador="modelos", descripcion="modelo Usuario (tabla usuarios)", ubicacion="al final del archivo", comentario="//"
        ),
        Insercion(
            "proxy.@@ext@@",
            "import { pedirIngreso } from '@/lib/paginasProtegidas';",
            marcador="imports_proxy",
            descripcion="import de pedirIngreso",
            ubicacion="arriba, junto a los otros import",
            comentario="//",
        ),
        Insercion(
            "proxy.@@ext@@",
            "\n".join(
                [
                    "// Las páginas que piden ingresar (lib/paginasProtegidas): sin sesión, a /ingresar.",
                    "const aIngresar = await pedirIngreso(request);",
                    "if (aIngresar) {",
                    "  return aIngresar;",
                    "}",
                ]
            ),
            marcador="paginas",
            descripcion="las páginas que piden ingresar",
            ubicacion="en la función proxy, después de lo de la API",
            comentario="//",
        ),
        Insercion(".env", "\n# Firma de los tokens del login (nuevo login). Es secreta: no la compartas.\nSECRET_KEY=@@secret_key@@", descripcion="SECRET_KEY", crear_si_falta=True),
        Insercion(".env.example", "\n# Firma de los tokens del login: en el .env, una clave larga y al azar.\nSECRET_KEY=cambiar-por-una-clave-larga-y-secreta", descripcion="SECRET_KEY de ejemplo", crear_si_falta=True),
        Insercion(".env.example", _ENV_PROXIES_FULLSTACK, descripcion="NUM_PROXIES (la IP real, para los límites)", crear_si_falta=True),
    ),
    siguiente_paso=_pasos_login_fullstack,
    despues=lambda sol: express._migrar(sol, "usuarios"),
    confirmaciones={"migrar": "¿Crear ahora la migración de la base de datos (npx prisma migrate dev)?"},
)

PAGINA_FULLSTACK = dataclasses.replace(PAGINA, inserciones=(*PAGINA.inserciones, _pagina_protegida("'/@@nombreKebab@@',")))

CRUD_FULLSTACK = dataclasses.replace(
    CRUD,
    omitir=_layouts_a_omitir("app/@@pluralKebab@@/nuevo", "app/@@pluralKebab@@/[id]/editar", otros=lambda sol: _PUENTE),
    siguiente_paso=_pasos_crud_fullstack,
    inserciones=(*CRUD.inserciones, _pagina_protegida("'/@@pluralKebab@@/nuevo',\n'/@@pluralKebab@@/[id]/editar',")),
)

STACK_FULLSTACK = Stack(
    clave="next-fullstack",
    titulo="Next.js full stack",
    senal="package.json con next y @prisma/client",
    detectar=_js.detectar_dependencias("next", "@prisma/client"),
    tipos=_js.TIPOS,
    piezas={
        "recurso": RECURSO,
        "crud": CRUD_FULLSTACK,
        "pagina": PAGINA_FULLSTACK,
        "componente": COMPONENTE,
        "hook": HOOK,
        "servicio": dataclasses.replace(
            SERVICIO,
            descripcion="funciones para usar un recurso de la API de este proyecto",
            omitir=lambda sol: _PUENTE,
            lectura=SERVICIO.lectura[:2],
            siguiente_paso=SERVICIO.siguiente_paso[:2],
        ),
        "login": LOGIN_FULLSTACK,
        **ESTILOS,
    },
    ejemplo_proyecto="mi-app",
    siguiente_paso_proyecto=["cd @@carpeta@@", "npm install", "npm run dev", "http://localhost:3000"],
    contexto_env=lambda: {},
    variantes=_js.VARIANTES,
    detectar_variante=_js.detectar_variante,
    marcadores_variante=_marcadores_variante("/api"),
    extiende="next",
)
