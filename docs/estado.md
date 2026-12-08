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
| Revisar y mergear el PR #11 (ficha del sistema) | vos | — |
| Límite de intentos en `/api/token/` de todas las APIs generadas (B3) y de registro en FastAPI, Express y Next.js full stack (B4) | yo (IA), si lo aprobás | — |
| Ajustes HTTPS de producción en la plantilla Django (`check --deploy`: HSTS, SSL redirect, cookies seguras) (B8) | yo (IA), si lo aprobás | — |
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
