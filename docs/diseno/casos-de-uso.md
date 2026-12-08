# Casos de uso

andamio no tiene pantallas web: la «pantalla» es la terminal (comando o menú interactivo) y en vez de endpoints hay
comandos. La columna Endpoint indica la función que lo implementa.

## Alumno

```mermaid
flowchart LR
  alumno["Alumno"]
  cu1(["Crear un proyecto"])
  cu2(["Generar una pieza"])
  cu3(["Usar el menú interactivo"])
  cu4(["Ver qué se puede generar"])
  cu5(["Ver el mapa de piezas"])
  cu6(["Listar dónde falta lógica"])
  cu7(["Preparar un proyecto existente"])
  cu8(["Conectar la base de datos"])
  cu9(["Ver el árbol de comandos"])
  cu10(["Configurar el comando andamio"])
  cu11(["Simular sin tocar nada"])
  alumno --- cu1
  alumno --- cu2
  alumno --- cu3
  alumno --- cu4
  alumno --- cu5
  alumno --- cu6
  alumno --- cu7
  alumno --- cu8
  alumno --- cu9
  alumno --- cu10
  cu1 -.->|"extiende"| cu11
  cu2 -.->|"extiende"| cu11
  cu8 -.->|"extiende"| cu11
  cu3 -.->|"incluye"| cu1
  cu3 -.->|"incluye"| cu2
```

## Docente

```mermaid
flowchart LR
  docente["Docente"]
  cu12(["Exportar y modificar plantillas"])
  cu13(["Agregar una pieza o un stack"])
  cu14(["Publicar una versión"])
  cu15(["Publicar el sitio"])
  docente --- cu12
  docente --- cu13
  docente --- cu14
  docente --- cu15
```

## Tabla de casos

| Caso | Actor | Qué hace | Pantalla | Endpoint |
|---|---|---|---|---|
| Crear un proyecto | Alumno | Crea el proyecto base de un stack en una carpeta nueva o en la actual (`.`), con su guía HTML | `andamio crear <tipo> <nombre> [--js] [--sin-guia]` | `acciones.crear_proyecto` |
| Generar una pieza | Alumno | Agrega una pieza con sus archivos, conexiones e historial; con `--migrar` corre la migración | `andamio nuevo <pieza> <nombre> <campo:tipo>... [opciones]` | `acciones.nuevo` → `acciones.generar_pieza` |
| Usar el menú interactivo | Alumno | Sin argumentos: si no hay proyecto, ofrece crear uno; si hay, ofrece sus piezas y pide confirmación | `andamio` | `menu.ejecutar` |
| Ver qué se puede generar | Alumno | Muestra el tipo detectado, la configuración, las piezas y los tipos de campo | `andamio info` | `acciones.info` |
| Ver el mapa de piezas | Alumno | Lista lo generado según el historial y controla archivos, conexiones y campos distintos | `andamio mapa` | `inspeccion.mapa` |
| Listar dónde falta lógica | Alumno | Busca las marcas `TODO(logica)` en el proyecto | `andamio pendientes` | `inspeccion.pendientes` |
| Preparar un proyecto existente | Alumno | Detecta el tipo, revisa los puntos de conexión y crea `andamio.json` | `andamio init [tipo]` | `inspeccion.init` |
| Conectar la base de datos | Alumno | Configura PostgreSQL, MySQL o SQLite en la API; con `--docker` crea el compose | `andamio base [motor] [--url] [--docker]` | `base_datos.base` |
| Ver el árbol de comandos | Alumno | Muestra todos los comandos, opciones y piezas por stack | `andamio comandos` | `comandos.arbol` |
| Configurar el comando andamio | Alumno | Agrega la carpeta de andamio al PATH (Windows) o explica cómo (Linux/Mac) | `andamio configurar` | `configurar.configurar` |
| Simular sin tocar nada | Alumno | Muestra qué crearía o modificaría | `--simular` (`--dry-run`) | `acciones._cerrar` |
| Exportar y modificar plantillas | Docente | Copia las plantillas a `.andamio/plantillas/` con un LEEME de marcadores | `andamio plantillas exportar [pieza]` | `exportar.exportar` |
| Agregar una pieza o un stack | Docente | Crea la carpeta de plantillas y declara `Pieza(...)` o `Stack(...)` | código (`docs/docente.md`) | `andamio/stacks/*.py` |
| Publicar una versión | Docente | Tag `v*`: tests, empaquetado y Release | GitHub (tag o Actions) | `.github/workflows/release.yml` |
| Publicar el sitio | Docente | Push a `main`: genera las demostraciones y publica en Pages | GitHub | `.github/workflows/sitio.yml` |
