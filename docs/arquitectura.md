# Arquitectura de andamio

andamio no es un servicio: es un paquete de Python (solo biblioteca estándar, Python 3.10 o más nuevo) que corre
en la PC del alumno. No tiene servidor, base de datos ni tareas programadas propias. La estructura interna del
paquete y cómo agregar piezas o stacks están en [docente.md](docente.md); acá va cómo se conectan las partes y cómo
se distribuye.

## Componentes y cómo se conectan

```mermaid
flowchart LR
  alumno["Alumno o docente (terminal)"]
  subgraph paquete["Paquete andamio (PC del alumno)"]
    cli["cli.py (argparse en español)"]
    menu["menu.py (menú interactivo)"]
    acciones["acciones.py (crear, nuevo, info)"]
    otros["inspeccion.py, base_datos.py, exportar.py, configurar.py, comandos.py"]
    nucleo["nucleo/ (generador, plan, motor, detección)"]
    stacks["stacks/ (12 tipos de proyecto)"]
    plantillas[("plantillas/ incorporadas")]
  end
  proyecto[("Proyecto del alumno (archivos)")]
  herramientas["manage.py, npx prisma, reflex (subprocesos de --migrar)"]
  registro["Registro de Windows (PATH)"]
  alumno --> cli
  cli --> menu
  cli --> acciones
  cli --> otros
  menu --> acciones
  acciones --> nucleo
  otros --> nucleo
  nucleo --> stacks
  nucleo --> plantillas
  nucleo --> proyecto
  stacks --> herramientas
  otros --> registro
```

```mermaid
flowchart LR
  repo["Repo GitHub (main)"]
  ci["Actions: Tests (ci.yml)"]
  release["Actions: Release (release.yml)"]
  sitio["Actions: Sitio (sitio.yml)"]
  releases[("GitHub Releases: .whl, andamio.pyz, .zip")]
  pages["GitHub Pages: rodal95.github.io/andamio"]
  pc["PC del alumno (pip, pipx o andamio.pyz)"]
  repo --> ci
  repo -->|"tag v*"| release
  repo -->|"push a main con cambios en sitio/ o andamio/"| sitio
  release --> releases
  sitio --> pages
  releases --> pc
```

## Dónde corre cada parte

| Parte | Dónde corre | Cómo |
|---|---|---|
| CLI `andamio` | PC del alumno (Windows, Linux, Mac) | `python -m andamio`, `andamio` (con pipx o tras `configurar`) o `python andamio.pyz` |
| Tests | GitHub Actions: Ubuntu y Windows, Python 3.10 y 3.13, más un job `--lento` que crea, instala y compila proyectos reales | `.github/workflows/ci.yml` |
| Release | GitHub Actions (Ubuntu, Python 3.13) | `.github/workflows/release.yml` |
| Sitio | GitHub Pages; `sitio/datos.js` se genera ejecutando andamio en el workflow | `.github/workflows/sitio.yml` y `scripts/sitio.py` |

## Datos y almacenamiento

No hay base de datos. Lo que andamio lee y escribe son archivos:

- **Dentro del paquete**: `andamio/plantillas/<stack>/[<variante>/]{_proyecto,<pieza>}/` y `andamio/estilos/`
  (solo lectura).
- **En el proyecto del alumno**: los archivos generados; `andamio.json` (configuración opcional);
  `.andamio/historial.jsonl` (lo generado); `.andamio/plantillas/` (plantillas exportadas); `andamio-guia.html`
  (en `.gitignore`); `.env`, `.env.example`, `requirements.txt`, `docker-compose.yml` y archivos de Prisma cuando
  se usa `andamio base`.

## Tareas programadas

Ninguna en la herramienta. Los procesos automáticos son los workflows de GitHub Actions:

| Workflow | Cuándo |
|---|---|
| Tests (`ci.yml`) | push a `main`, cada PR, a mano y **todos los lunes 06:23 UTC** (cron: los proyectos generados dependen de paquetes de npm y PyPI que cambian solos) |
| Release (`release.yml`) | tag `v*`, Release publicada desde la web o a mano sobre `main` |
| Sitio (`sitio.yml`) | push a `main` que toque `sitio/`, `andamio/`, `scripts/sitio.py` o el workflow, o a mano |

## Variables de entorno

andamio no necesita variables propias. Las que lee o escribe:

| Variable | Dónde | Uso |
|---|---|---|
| `NO_COLOR`, `TERM` | entorno del alumno (lectura) | sin colores si `NO_COLOR` existe o `TERM=dumb` (`nucleo/consola.py:_detectar_color`) |
| `VIRTUAL_ENV` | entorno del alumno (lectura) | encontrar el Python del proyecto para `--migrar` |
| `PATH` | entorno / registro de Windows | `configurar` |
| `DATABASE_URL`, `REFLEX_DB_URL`, `TEST_DATABASE_URL` | `.env` del proyecto generado (escritura) | `andamio base` |
| `DB_NOMBRE`, `DB_USUARIO`, `DB_CLAVE`, `DB_CLAVE_ROOT`, `DB_PUERTO` | `.env` del proyecto generado (escritura) | base en Docker (`andamio base --docker`) |
| `SECRET_KEY` y las de cada plantilla | `.env` / `.env.example` del proyecto generado | las define cada plantilla de `_proyecto/` |
| `GH_TOKEN` (`github.token`) | GitHub Actions | crear la Release |

## Cómo se publica

1. Subir la versión en `andamio/__init__.py` y pasar «Sin publicar» del CHANGELOG a la versión nueva.
2. Subir el tag `vX.Y.Z` (o publicar la Release desde la web, o correr el workflow a mano sobre `main`).
3. `release.yml` verifica que el tag coincida con `__version__`, corre los tests, arma el `.whl`
   (`python -m build`), `andamio.pyz` y el `.zip` (`scripts/empaquetar.py`), prueba lo empaquetado creando
   proyectos y crea la Release con las notas del CHANGELOG.
4. El alumno instala con `python -m pip install <url del .whl>` (en Linux, `pipx install`) o descarga
   `andamio.pyz`.

El sitio se publica solo con cada push a `main` que toque `sitio/`, `andamio/` o `scripts/sitio.py`. Las capturas
(`scripts/capturas_sitio.py`) y las imágenes para compartir (`scripts/compartir_sitio.py`) se generan a mano.
