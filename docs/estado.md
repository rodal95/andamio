# Estado de andamio

Última actualización: 2026-12-08.

## Versión

- Publicada: **v1.6.0** (2026-11-22), con su `.whl` y `andamio.pyz` en Releases.
- En `main`, sin publicar: lo que figura en «Sin publicar» del [CHANGELOG](../CHANGELOG.md) (PR #8, #9, #10 y #12).

## Hecho por módulo

| Módulo | Estado |
|---|---|
| Núcleo (`andamio/nucleo/`): plan todo o nada, motor de plantillas, nombres, campos, relaciones, detección | Hecho |
| CLI y menú (`cli.py`, `menu.py`, `acciones.py`), comandos en inglés, `comandos`, `configurar` | Hecho |
| Revisión del proyecto (`info`, `mapa`, `pendientes`, `init`) y guía `andamio-guia.html` | Hecho |
| `andamio base` (PostgreSQL, MySQL, SQLite, Docker, Prisma) | Hecho, sin publicar |
| 12 stacks y 74 piezas, con login en todos los backends y frontends | Hecho |
| Plantillas alineadas con las reglas (PR #9): decimales como texto, login por defecto y listas por páginas en Django, límite de registros por IP real (`X-Real-IP`), BFF con cookie httpOnly en Next.js, búsqueda y paginación en el `crud` de Next.js | Hecho, sin publicar |
| Distribución (`release.yml`) y sitio (`sitio.yml`, GitHub Pages) | Hecho |
| CI con ahorro de minutos (PR #12, D6) | Hecho |
| Documentación: negocio, arquitectura, diseño (`docs/diseno/`), requerimientos y estudio de Ingeniería de Software (`docs/ingenieria/`), decisiones D1 a D12 | Hecho en la rama `docs/ficha` (PR #11) |

## A medias

- Nada en código. La rama `docs/ficha` (PR #11) espera revisión y merge.

## Hecho (2026-12-08, rama fix/proxy-railway)

- `NUM_PROXIES` por defecto: 1 en Railway (por `RAILWAY_ENVIRONMENT_NAME`) y 0 en otro lado; si está definida, manda
  ella (D14). Ya no hace falta cargarla en Railway: publicar sin ella dejaba el límite de intentos compartido por
  toda la app. Tests en las plantillas (FastAPI, Express, Next.js full stack) y en `tests/integracion/test_django.py`.

## Hecho (2026-12-08, rama fix/plantillas-seguridad)

- Login con límite de intentos fallidos (5/min por IP y 20/h por cuenta) en Django, FastAPI, Express y Next.js full stack.
- Registro con límite por IP (10/h) también en FastAPI, Express y Next.js full stack.
- IP real: `X-Real-IP` validada con `NUM_PROXIES=1`; si falta, la de la conexión. Django ya no cae en `X-Forwarded-For`.
- Django (API y con plantillas) con `DEBUG=False`: https, HSTS y cookies `Secure`; `check --deploy` sin W004/W008/W012/W016.
- Tests: `tests/integracion/test_seguridad_generada.py` (contra el servidor en marcha; Express con `--lento`).

## Pruebas

- `pytest` (rápidas, 2026-12-08): **946 pasan, 177 salteadas** (las que necesitan Node, otro sistema operativo o
  `--lento`), 0 fallan, en 42,7 s.
- `pytest --lento` (crea proyectos reales, instala y compila): en verde en el CI de `main` del 2026-12-08 (no se corrió
  localmente: tarda ~48 min).
- CI (`.github/workflows/ci.yml`): en un PR, Ubuntu con Python 3.13; en `main`, los lunes y a mano, Ubuntu y Windows
  con 3.10 y 3.13 más el job lento.
- `uvx pip-audit` sobre las dependencias de las plantillas Django, FastAPI y Reflex: 0 vulnerabilidades conocidas.

## Pendientes

Ninguno tiene issue en GitHub todavía. Las brechas de seguridad (B3, B4, B8) no se publican como issue en el repo
público sin consultar. Detalle de las brechas en [ingenieria/requerimientos.md](ingenieria/requerimientos.md#brechas).

| Qué | Quién (vos/yo) | Issue |
|---|---|---|
| Probar en Railway que el límite de registros toma la IP real cuando el Next.js con login le pide a la API por la dirección pública (hoy se recomienda la red privada) | yo (IA), con un proyecto generado desplegado | — |
| Publicar la próxima versión (v1.7.0) con lo de «Sin publicar» | vos (decidís cuándo) | — |
| Límite de intentos en el login de `django-web` (usa el `LoginView` de Django, sin límite) | yo (IA) | — |
| Probar en Railway con una API generada: 429 al sexto intento fallido con `X-Forwarded-For` falsos, y que la redirección a https no rompe el health check ni el puente de Next.js | yo (IA) | — |
| Publicar la próxima versión (v1.7.0) con lo de «Sin publicar» | vos | — |
| Decidir si los proyectos generados llevan borrado lógico, auditoría e ids públicos (B5, B6, B7) | vos | — |
| Botón Claro / Oscuro / Sistema en el sitio (B1) | yo (IA) | — |
| Auditar las plantillas de JavaScript con `npm audit` (B9) | yo (IA) | — |
| Responder las preguntas **A confirmar** de `docs/ingenieria/` y `docs/decisiones.md` (D7 a D12) | vos | — |

## URLs de producción

- Sitio: https://rodal95.github.io/andamio/
- Releases: https://github.com/rodal95/andamio/releases

## Variables por servicio

andamio no tiene servicios desplegados. Variables que lee o escribe (solo nombres; detalle en
[arquitectura.md](arquitectura.md#variables-de-entorno)):

| Dónde | Variables |
|---|---|
| Entorno del alumno (lectura) | `NO_COLOR`, `TERM`, `VIRTUAL_ENV`, `PATH` |
| `.env` de los proyectos generados (escritura) | `SECRET_KEY`, `DEBUG`, `DATABASE_URL`, `REFLEX_DB_URL`, `TEST_DATABASE_URL`, `DB_NOMBRE`, `DB_USUARIO`, `DB_CLAVE`, `DB_CLAVE_ROOT`, `DB_PUERTO` y las propias de cada plantilla |
| GitHub Actions | `GH_TOKEN` (`github.token`) |

## Errores abiertos conocidos

- Ninguno reportado (el repo no tiene issues y el CI de `main` está en verde).
- El CHANGELOG muestra la versión 1.1.0, que no tiene tag ni Release (el commit dice «v1.0.1»), y los enlaces de
  comparación del final solo llegan a v1.1.0.
