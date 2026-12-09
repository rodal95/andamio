# Lógica de negocio de andamio

## Qué es y para quién

andamio es una herramienta de línea de comandos en Python (solo biblioteca estándar) que genera el código
repetitivo de proyectos de alumnos: crea el proyecto base y le agrega piezas (recursos de API, CRUD, páginas,
componentes, login, estilos) en 12 tipos de proyecto (Python + SQLite, Django REST, Django con plantillas,
FastAPI, Express, HTML + JS, React, Vue, React Native, Next.js, Next.js full stack y Reflex). Está pensada para
alumnos de la tecnicatura y para el docente que mantiene y adapta las plantillas.

No es una app web ni tiene base de datos propia: todo lo que guarda son archivos dentro del proyecto del alumno
(`andamio.json`, `.andamio/historial.jsonl`, `.andamio/plantillas/`, `andamio-guia.html`).

## Actores y roles

| Actor | Qué hace |
|---|---|
| **Alumno** | Crea proyectos (`crear`), genera piezas (`nuevo`), consulta (`info`, `mapa`, `pendientes`, `comandos`), conecta la base (`base`), prepara un proyecto existente (`init`) y configura el PATH (`configurar`). Usa la CLI o el menú interactivo. |
| **Docente** | Además de lo anterior, exporta y modifica plantillas (`plantillas exportar`), agrega piezas o stacks al paquete (ver `docs/docente.md`) y publica versiones. |
| **GitHub Actions** | Corre los tests (CI), arma y publica la Release (`.whl`, `andamio.pyz`, `.zip`) y publica el sitio en GitHub Pages. |

No hay usuarios, login ni permisos dentro de andamio: el «rol» lo da lo que cada persona hace con la herramienta.

## Entidades principales

- **Tipo de proyecto (stack)**: una tecnología que andamio sabe crear y reconocer (Django, React…), con sus
  archivos señal, sus tipos de campo y sus piezas. Algunos tienen variantes (TypeScript / JavaScript) y uno puede
  extender a otro (Next.js full stack extiende Next.js).
- **Pieza**: algo que se agrega a un proyecto que ya existe (recurso, crud, página, login, tema…), con sus
  plantillas, sus opciones y los puntos de conexión donde se engancha.
- **Plantilla**: archivos con marcadores `@@nombre@@` que se copian al proyecto. Hay incorporadas (en el
  paquete) y propias del proyecto (exportadas a `.andamio/plantillas/`).
- **Nombre y campos**: el nombre de la pieza (siempre en singular, con todas sus formas: `LineaVenta`,
  `linea_venta`, plural…) y sus campos `nombre:tipo`, incluidas relaciones `categoria:fk`.
- **Punto de conexión (marcador)**: una línea `andamio:<clave>` en un archivo del proyecto (rutas, imports,
  menú) donde andamio agrega líneas.
- **Plan de cambios**: la lista de archivos a crear y modificar, que se valida completa antes de escribir.
- **Configuración del proyecto** (`andamio.json`): stack, variante, guía, carpeta de plantillas y conexiones.
- **Historial** (`.andamio/historial.jsonl`): una línea por pieza generada; lo usa `mapa`.
- **Marca de lógica** (`TODO(logica)`): dónde el alumno tiene que escribir su propia lógica.
- **Conexión a base de datos**: motor (PostgreSQL, MySQL, SQLite), datos de conexión y si se crea en Docker.

## Reglas de negocio

1. **N1.** andamio nunca sobrescribe un archivo: si alguno de los que va a crear ya existe, no escribe nada —
   `andamio/nucleo/plan.py:Plan.validar` (y `Plan.crear`, que anota el conflicto).
2. **N2.** Los cambios son todo o nada: si una escritura falla a mitad de camino (archivo bloqueado, disco lleno,
   Ctrl+C), se deshace todo lo hecho — `andamio/nucleo/plan.py:Plan.aplicar` / `Plan._deshacer`.
3. **N3.** Si un archivo a modificar cambió mientras andamio trabajaba, se cancela y se deshace —
   `andamio/nucleo/plan.py:Plan.aplicar`.
4. **N4.** Si falta el marcador de un punto de conexión, la pieza se genera igual y se le dice al alumno qué
   líneas pegar y dónde — `andamio/nucleo/plan.py:Plan.insertar` / `Plan.mostrar_manuales`.
5. **N5.** Una línea que ya está en el archivo no se vuelve a insertar (no se duplican imports ni rutas) —
   `andamio/nucleo/insercion.py:ya_presente`.
6. **N6.** El tipo de proyecto se detecta subiendo por las carpetas como git: en cada carpeta manda primero
   `andamio.json` (si dice `"stack"`) y después los stacks en el orden de `REGISTRO`; gana la carpeta más
   cercana — `andamio/nucleo/deteccion.py:buscar_proyecto`, orden en `andamio/stacks/__init__.py:REGISTRO`.
7. **N7.** Los nombres van en singular: si parece plural (más de 3 letras y termina en «s») se rechaza, salvo que
   se indique `--plural` — `andamio/acciones.py:nuevo` con `andamio/nucleo/nombres.py:parece_plural`.
8. **N8.** El plural automático sigue reglas básicas del castellano sobre la primera palabra (vocal + s,
   z → ces, consonante + es) — `andamio/nucleo/nombres.py:pluralizar_palabra` / `pluralizar`.
9. **N9.** No se aceptan nombres que sean palabras reservadas de Python o JavaScript ni nombres prohibidos por
   Windows (con, aux, nul, com1…) — `andamio/nucleo/nombres.py:validar_nombre`, `validar_nombre_carpeta`.
10. **N10.** Los campos `id`, `pk`, `creado` y `actualizado` están reservados (andamio los agrega solo) y un
    campo no se puede repetir — `andamio/nucleo/nombres.py:CAMPOS_RESERVADOS`, `andamio/nucleo/campos.py:validar_campos`.
11. **N11.** Un campo sin tipo es `str`, y el tipo tiene que ser uno de los del stack —
    `andamio/nucleo/campos.py:parsear_campo` / `validar_tipo`.
12. **N12.** Las piezas que usan campos exigen al menos uno, y las que no, no aceptan campos; cada pieza solo
    acepta sus propias opciones — `andamio/acciones.py:preparar_campos`, `validar_opciones`.
13. **N13.** Un nombre que choca con un identificador que el código generado ya declara (por ejemplo un recurso
    `sesion` en FastAPI o una página `app` en Reflex) se rechaza antes de escribir —
    `andamio/nucleo/generador.py:planificar_pieza` con `andamio/nucleo/identificadores.py:conflicto`.
14. **N14.** Un marcador `@@...@@` desconocido en una plantilla es un error (casi siempre un error de tipeo en
    una plantilla editada) — `andamio/nucleo/motor.py:renderizar`.
15. **N15.** Las plantillas propias del proyecto (`.andamio/plantillas/<stack>/<pieza>/`) tienen prioridad sobre
    las incorporadas — `andamio/nucleo/generador.py:ubicar_plantilla`.
16. **N16.** Exportar plantillas no pisa una pieza ya exportada (aunque le falten archivos borrados a propósito) —
    `andamio/exportar.py:exportar`.
17. **N17.** Un stack que extiende a otro usa las plantillas del base y las reemplaza archivo por archivo con las
    propias — `andamio/nucleo/generador.py:carpeta_pieza`, `archivos_proyecto`, `andamio/nucleo/plantillas.py:CarpetaCombinada`.
18. **N18.** Lo pedido al ejecutar (`--sin-guia`) tiene prioridad sobre `andamio.json`, y sin nada se genera con
    los comentarios de guía — `andamio/nucleo/ajustes.py:guia`. Un proyecto creado `--sin-guia` lo deja anotado en
    `andamio.json` — `andamio/acciones.py:crear_proyecto`.
19. **N19.** `andamio.json` solo acepta claves conocidas y rutas relativas dentro del proyecto (sin `..`, sin
    rutas absolutas) — `andamio/nucleo/ajustes.py:desde_texto` / `_ruta_relativa`.
20. **N20.** Crear un proyecto en la carpeta actual (`crear <tipo> .`) exige que esté vacía (se toleran `.git`,
    `.vscode`, `LICENSE` y similares); en una carpeta nueva, que no exista o esté vacía —
    `andamio/nucleo/generador.py:validar_carpeta_actual`, `planificar_proyecto`.
21. **N21.** Cada pieza generada se anota en `.andamio/historial.jsonl` dentro del mismo plan (si algo falla, se
    deshace junto con lo demás) — `andamio/nucleo/generador.py:planificar_pieza`, `andamio/nucleo/historial.py:linea`.
22. **N22.** `mapa` avisa si una misma entidad tiene campos distintos en la API y en la interfaz (regla 3 de las
    guías) — `andamio/inspeccion.py:_campos_distintos`.
23. **N23.** Un campo `:fk` apunta a una pieza que ya existe con ese nombre; de ella se toman el plural y los
    campos desde el historial — `andamio/nucleo/relaciones.py:de_campos`.
24. **N24.** `--migrar` solo corre si las dependencias del proyecto se pueden importar; si la migración falla, los
    archivos quedan generados y se explica qué ejecutar — `andamio/stacks/django.py:migrador` (y `_migrar` en
    `express.py` y `reflex.py`).
25. **N25.** `base` solo se usa en un backend (Django, Django con plantillas, FastAPI, Express, Next.js full stack,
    Reflex); en los frontends y en Python + SQLite se rechaza con una explicación — `andamio/base_datos.py:_backend`.
26. **N26.** Las contraseñas de la base van solo al `.env`; `.env.example` lleva un ejemplo sin datos reales y en
    pantalla la URL se muestra sin contraseña — `andamio/base_datos.py:planificar`, `Conexion.oculta`.
27. **N27.** Con `--docker` la contraseña se genera al azar si no se indica, el usuario no puede ser `root` en
    MySQL, no se combina con `--url` y no se sobrescribe un Docker Compose existente —
    `andamio/base_datos.py:_desde_opciones`, `base`.
28. **N28.** `base` exige un `.env` si el proyecto tiene `.env.example` —
    `andamio/base_datos.py:planificar`.
29. **N29.** `configurar` no cambia el PATH desde un entorno virtual, y en Linux/Mac solo explica qué línea
    agregar (no toca archivos de la terminal) — `andamio/configurar.py:configurar`.
30. **N30.** Un error esperable se muestra en español con una sugerencia y sin traceback; uno inesperado pide
    mandar la captura al docente — `andamio/cli.py:main`, `andamio/nucleo/errores.py:AndamioError`.
31. **N31.** La guía `andamio-guia.html` se crea con el proyecto, se actualiza después de cada `nuevo` y va al
    `.gitignore` — `andamio/guia_html.py:escribir` / `actualizar`, `andamio/nucleo/generador.py:planificar_proyecto`.
32. **N32.** Al crear un proyecto Django o Django con plantillas, el `.env` se arma desde `.env.example` con una
    `SECRET_KEY` nueva al azar — `andamio/stacks/django.py` (`contexto_env`), `andamio/nucleo/generador.py:planificar_proyecto`.

## Flujos principales

### Crear un proyecto (`andamio crear <tipo> <nombre>`)

1. Se busca el stack por clave y se resuelve la variante (la pedida o la primera del stack).
2. Se valida el nombre de la carpeta (N9, N20) y se arma el plan con los archivos de `_proyecto/` (y del stack
   base si extiende a otro, N17). Si el stack lo define, el `.env` se genera desde `.env.example`.
3. Si se pidió `--sin-guia`, se agrega `andamio.json` con `guia: false`.
4. Se valida (N1); con `--simular` solo se muestra; si no, se escribe (N2) y se crea `andamio-guia.html` (N31).
5. Se muestran los pasos siguientes (`cd`, instalar, correr).

### Generar una pieza (`andamio nuevo <pieza> <nombre> <campos>`)

1. Se detecta el proyecto y su raíz (N6) y se busca la pieza (acepta nombres en inglés).
2. Se validan opciones (N12), nombre (N7–N9) y campos (N10–N12).
3. Se arma el plan: plantillas (propias o incorporadas, N15) renderizadas con los marcadores, inserciones en los
   puntos de conexión (N4, N5) y la línea del historial (N21). Se controlan los choques de identificadores (N13).
4. Se muestra y se aplica; con el menú se pide confirmación antes.
5. Acción posterior de la pieza (por ejemplo `--migrar`, N24), se actualiza la guía HTML y se muestra el mapa de
   lectura, las marcas `TODO(logica)` y los pasos siguientes.

### Conectar la base (`andamio base`)

1. Se detecta el proyecto y su backend (N25). Sin motor ni URL, pregunta los datos; si no, los toma de las opciones.
2. Se arma el plan: variable de conexión en `.env`, ejemplo en `.env.example` (N26), driver en
   `requirements.txt` o cambios de Prisma, y `docker-compose.yml` si se pidió (N27).
3. Se aplica y se prueba si responde algo en el host y el puerto; se muestran los pasos (instalar, levantar Docker,
   migrar).

### Revisar el proyecto (`mapa`, `pendientes`, `init`)

- `mapa`: lee el historial, vuelve a calcular cada pieza sin escribir y controla que sus archivos y conexiones
  sigan ahí (N22).
- `pendientes`: recorre el código del proyecto buscando `TODO(logica)`.
- `init`: detecta el tipo (o lo recibe), muestra qué puntos de conexión están y cuáles faltan, y crea
  `andamio.json` si no existe (no toca el código).

### Publicar una versión (docente)

1. Se sube la versión en `andamio/__init__.py` y el CHANGELOG.
2. Un tag `v*` (o la Release desde la web, o el workflow a mano) dispara `release.yml`: tests, `.whl`,
   `andamio.pyz` y `.zip`, prueba de lo empaquetado y Release con las notas del CHANGELOG.

## Integraciones

| Integración | Para qué | Si falla |
|---|---|---|
| Python, `manage.py`, `npx prisma`, `reflex` del proyecto (subprocesos) | `--migrar` | Los archivos quedan generados; se explica qué instalar o qué comando correr (N24). |
| Docker Compose (no lo ejecuta andamio: genera el archivo) | Base local con `--docker` | andamio avisa si el puerto ya está ocupado; levantarla es un paso del alumno. |
| Servidor de base de datos (solo prueba de puerto TCP) | Avisar si la base responde | Solo un aviso: la configuración queda guardada igual. |
| Registro de Windows (PATH del usuario) | `configurar` | Mensaje: seguir usando `python -m andamio`. |
| GitHub Releases y GitHub Pages | Distribución y sitio | Fuera de la herramienta; se ve en Actions. |

andamio no usa red en tiempo de ejecución (la guía HTML solo enlaza al sitio).

## Glosario

- **Stack / tipo de proyecto**: la tecnología del proyecto (`django`, `react`…).
- **Pieza**: lo que genera `nuevo` (recurso, crud, página…).
- **Variante**: `ts` o `js` en los stacks de JavaScript.
- **Marcador de plantilla**: `@@Nombre@@`, `@@plural@@`… que se reemplaza al generar.
- **Punto de conexión**: línea `andamio:<clave>` (no borrar) donde andamio inserta líneas.
- **Guía**: comentarios `guía:` que explican el código; se quitan con `--sin-guia`.
- **`TODO(logica)`**: marca de dónde va la lógica propia del alumno.
- **Plan**: el conjunto de cambios que se valida antes de escribir.
- **Historial**: `.andamio/historial.jsonl`, lo generado, para `mapa`.
- **Centinela**: nombre ficticio (`zqz_centinela`) con el que se renderiza una plantilla para detectar choques
  de identificadores.
