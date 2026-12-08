# Estudio de Ingeniería de Software: andamio

Escrito el 2026-12-08 desde el código, el historial y los docs del repo. Lo que no se pudo confirmar dice
**A confirmar**. Requerimientos en [requerimientos.md](requerimientos.md).

## Problema

En la tecnicatura, los alumnos pierden buena parte del tiempo de un trabajo práctico armando lo repetitivo
(carpetas, configuración, modelos, rutas, servicios, formularios, login) y lo arman distinto en cada stack, con
errores de conexión entre capas. Eso deja menos tiempo para la lógica, que es lo que se evalúa.

## Objetivos

1. Crear en un comando un proyecto base que funcione, en 12 tipos de proyecto (Python + SQLite, Django REST,
   Django con plantillas, FastAPI, Express, HTML + JS, React, Vue, React Native, Next.js, Next.js full stack, Reflex).
2. Agregar piezas (recurso, crud, página, login, estilos…) ya conectadas, sin romper lo que el alumno escribió.
3. Que el código generado enseñe: comentarios `guía:` y marcas `TODO(logica)` donde va lo propio.
4. Que funcione en las PCs del laboratorio: sin permisos de administrador, sin internet, en Windows.
5. Que lo generado siga buenas prácticas de seguridad (login por defecto, secretos en `.env`, cookie httpOnly).

## Alcance

Ver [requerimientos.md › Alcance](requerimientos.md#alcance). En resumen: CLI y menú, revisión del proyecto,
conexión a la base, distribución por GitHub Releases y sitio de guías en GitHub Pages. No ejecuta ni despliega los
proyectos generados.

## Interesados

| Interesado | Interés |
|---|---|
| Alumnos | Arrancar rápido y entender el código generado. |
| Docente (dueño del repo) | Que todos los alumnos partan de una base correcta y pareja; mantener y extender las plantillas. |
| Institución (autor en `pyproject.toml`: ISDeM, Tecnicatura Superior en Análisis de Sistemas) | Herramienta de cátedra. Uso institucional formal **A confirmar**. |

## Factibilidad

**Técnica.** Factible y demostrada: 12 stacks y 74 piezas funcionando, 946 tests rápidos en verde y el job
`--lento` que instala y compila los proyectos reales en verde en `main` (último run 2026-12-08, 38 min 40 s). El
riesgo técnico principal es externo: las plantillas dependen de versiones de npm y PyPI que cambian solas (por eso el
CI corre todos los lunes, ver D6 y D5).

**Operativa.** Se usa desde la terminal con `python -m andamio` (funciona en cualquier PC, D10) o con
`andamio.pyz` sin instalar (D11). Mensajes en español y menú interactivo para quien no recuerda los comandos. La
guía `andamio-guia.html` explica cada proyecto. Requiere Python 3.10+; Reflex, 3.11+.

**Económica.** Sin infraestructura paga: GitHub Actions, Releases y Pages del repo público. El costo es el de los
minutos de Actions (ajustados en PR #12: Windows y el job lento solo en `main`, los lunes y a pedido; PR de solo
documentación no corren CI). andamio no usa IA en tiempo de ejecución: no figura en el gasto de IA de barandal
(`consultar_gastos`, 2026-12). El costo del desarrollo asistido por IA no está separado por proyecto: **A confirmar**.
El repo es público (`gh repo view`). El plan de minutos de GitHub que se consume: **A confirmar**.

## Modelo de proceso

Incremental e iterativo, con entregas cortas: 7 versiones publicadas entre el 2026-11-19 y el 2026-11-22
(v1.0.0 a v1.6.0) y una en preparación («Sin publicar»). Cada incremento entra por rama y PR (12 PR, 11 mergeados),
con CHANGELOG (Keep a Changelog, versionado semántico) y tests. Las decisiones quedan en
[decisiones.md](../decisiones.md) y el estado en [estado.md](../estado.md).

## Arquitectura y por qué

Paquete de Python que corre en la PC del alumno, sin servidor ni base (ver [arquitectura.md](../arquitectura.md)):

- **Solo biblioteca estándar** para poder distribuir un único `andamio.pyz` que corre sin instalar ([D7](../decisiones.md#d7)).
- **Plan de cambios todo o nada** que nunca sobrescribe ([D8](../decisiones.md#d8)).
- **Puntos de conexión `andamio:<clave>`** en el código generado para enganchar piezas nuevas, con instrucciones si
  faltan ([D9](../decisiones.md#d9)).
- **Núcleo independiente de los stacks**: cada stack es plantillas + un `Stack(...)` con sus `Pieza(...)`; agregar
  uno no toca el núcleo (`docs/docente.md`).
- **Mismo contrato de API** en Django, FastAPI, Express y Next.js full stack para que cualquier frontend sirva con
  cualquier backend ([D12](../decisiones.md#d12)).
- **Plantillas seguras por defecto**: login por defecto, BFF con cookie httpOnly, IP real de `X-Real-IP`
  ([D2](../decisiones.md#d2), [D3](../decisiones.md#d3), [D4](../decisiones.md#d4)).
- **Distribución** por GitHub Releases (`.whl`, `.pyz`, `.zip`) y comandos con `python -m andamio`
  ([D10](../decisiones.md#d10), [D11](../decisiones.md#d11)).

## Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Una dependencia de npm/PyPI de las plantillas cambia y los proyectos generados dejan de compilar | Alta | Alto | CI semanal (lunes) con el job `--lento`; versiones con `~=` en las plantillas; D5 |
| Un alumno pierde código propio por una generación | Baja | Alto | Plan todo o nada, nunca sobrescribe, vuelta atrás (N1–N3, D8) |
| El alumno borra un marcador `andamio:` y la pieza queda sin conectar | Media | Medio | Se genera igual y se dice qué pegar (N4); `mapa` e `init` lo detectan |
| Plantillas con prácticas inseguras copiadas a proyectos reales | Media | Alto | D2–D4; brechas B3, B4, B8 pendientes en [requerimientos](requerimientos.md#brechas) |
| Diferencias de Windows (CRLF, nombres prohibidos, PATH, Python de la Store) | Media | Medio | CI en Windows; N9; preserva CRLF; `configurar`; instalación con `python -m pip` |
| Sin internet o sin permisos en el laboratorio | Media | Medio | `andamio.pyz` sin instalación (D7) |
| Consumo de minutos de GitHub Actions | Media | Bajo | Matriz reducida en PR y job lento fuera de PR (D6) |
| Una sola persona mantiene el proyecto | Alta | Medio | Docs para docentes (`docs/docente.md`), decisiones y estado escritos |

## Plan de pruebas

| Nivel | Qué | Dónde | Cuándo |
|---|---|---|---|
| Unitarias | Núcleo: nombres, campos, motor, plan, inserción, detección, CLI, menú, configurar | `tests/unit/` (14 archivos) | Cada PR (Ubuntu, 3.13); `main` en la matriz completa |
| Integración | Cada stack: crear, generar piezas y controlar lo generado; Django y FastAPI corren sus tests generados | `tests/integracion/` | Igual que las unitarias |
| Sistema (`--lento`) | Instala dependencias, compila (npm build, tsc), corre los tests de Express/Next/Reflex y prueba CRUD y login en el navegador con Playwright | `pytest --lento` | `main`, lunes 06:23 UTC y a pedido (~38–48 min) |
| Empaquetado | `.whl`, `andamio.pyz` y `.zip` funcionan desde cualquier carpeta | `tests/integracion/test_empaquetado.py`, `release.yml` | Cada Release |
| Sitio | Las demostraciones del sitio salen de ejecutar andamio | `tests/integracion/test_sitio.py`, `sitio.yml` | Push a `main` |
| Aceptación | Uso real con alumnos | **A confirmar** (no hay registro) | — |

## Métricas (medidas el 2026-12-08)

| Métrica | Valor | Comando |
|---|---|---|
| Tipos de proyecto (stacks) | 12 | `python -c "from andamio.stacks import REGISTRO; print(len(REGISTRO))"` |
| Piezas | 74 | suma de `len(stack.piezas)` sobre `REGISTRO` |
| Comandos de la CLI | 10 (`crear`, `nuevo`, `info`, `mapa`, `pendientes`, `init`, `base`, `comandos`, `configurar`, `plantillas exportar`) | `python -m andamio comandos` |
| Modelos / endpoints / pantallas propias | 0 / 0 / 0 (CLI; la «pantalla» es la terminal y la guía HTML) | — |
| Archivos de plantilla | 638 | `find andamio/plantillas -type f \| wc -l` |
| Líneas de Python del paquete (sin plantillas) | 12.317 | `find andamio -name '*.py' -not -path '*/plantillas/*' \| xargs cat \| wc -l` |
| Líneas de plantillas y estilos | 22.486 | `find andamio/plantillas andamio/estilos -type f \| xargs cat \| wc -l` |
| Líneas de tests | 8.477 (48 archivos, 509 funciones `test_`) | `find tests -name '*.py' \| xargs wc -l` |
| Tests rápidos | 946 pasan, 177 salteados (Node, otro sistema operativo o `--lento`), 0 fallan, 42,7 s | `python -m pytest` |
| CI en `main` | verde (Tests y Sitio, 2026-12-08) | `gh run list --branch main` |
| Commits | 96 | `git rev-list --count HEAD` |
| PR | 12 (11 mergeados, 1 abierto: #11, esta ficha) | `gh pr list --state all` |
| Issues | 0 | `gh issue list --state all` |
| Versiones publicadas | 7 (v1.0.0 a v1.6.0; v1.1.0 figura en el CHANGELOG pero no tiene tag ni Release) | `gh release list` |
| Vulnerabilidades en dependencias Python de las plantillas | 0 (Django, FastAPI, Reflex) | `uvx pip-audit -r andamio/plantillas/<stack>/_proyecto/requirements.txt` |
