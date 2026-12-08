# Diccionario de datos

andamio no tiene base de datos. Este diccionario describe sus estructuras de datos principales (dataclasses de
Python) y los archivos que persisten en el proyecto del alumno, escrito a mano desde el código. Cuando cambien esas
estructuras, actualizalo junto con [der.md](der.md) y [clases.md](clases.md).

## Almacenes de datos

| Almacén | Dónde | Estructuras | Qué guarda |
|---|---|---|---|
| **Catálogo de stacks y piezas** | código: `andamio/stacks/*.py` (`REGISTRO`, `ORDEN_MENU`) | Stack, Pieza, Insercion | Los 12 tipos de proyecto, sus piezas, tipos de campo y puntos de conexión |
| **Plantillas incorporadas** | paquete: `andamio/plantillas/<stack>/[<variante>/]{_proyecto,<pieza>}/`, `andamio/estilos/` | ArchivoPlantilla | Los archivos con marcadores `@@...@@` que se copian al proyecto |
| **Plantillas propias** | proyecto: `.andamio/plantillas/<stack>/<pieza>/` (o la carpeta de `andamio.json`) | ArchivoPlantilla | Copias exportadas y modificadas por el docente o el alumno |
| **Configuración del proyecto** | proyecto: `andamio.json` | Ajustes | Stack, variante, guía, carpeta de plantillas y conexiones |
| **Historial** | proyecto: `.andamio/historial.jsonl` (una línea JSON por pieza) | Entrada | Lo generado, para `mapa` y para las relaciones `:fk` |
| **Código del proyecto** | proyecto: archivos generados y modificados | Plan (en memoria) | Lo que andamio escribe; marcadores `andamio:<clave>` y marcas `TODO(logica)` |
| **Guía del proyecto** | proyecto: `andamio-guia.html` (en `.gitignore`) | — | Página HTML que se regenera después de cada `nuevo` |
| **Conexión a la base** | proyecto: `.env`, `.env.example`, `requirements.txt`, `docker-compose.yml`, archivos de Prisma | Conexion, Backend, Motor | Datos de conexión (la contraseña solo en `.env`) |

## Campos con valores fijos (estados y tipos)

| Estructura | Campo | Valores posibles | Por defecto |
|---|---|---|---|
| Stack | `clave` | `python`, `django`, `fastapi`, `express`, `web`, `react`, `vue`, `react-native`, `next`, `next-fullstack`, `django-web`, `reflex` | |
| Stack | `variantes` | `ts`, `js` (solo `express`, `react`, `react-native`, `next`, `next-fullstack`) | `ts` (la primera) |
| Pieza | `clave` | `entidad`, `menu`, `busqueda`, `recurso`, `accion`, `login`, `crud`, `crud-api`, `pagina`, `pantalla`, `componente`, `hook`, `composable`, `servicio`, `estado`, `tema`, `ui`, `estilo` (cada stack tiene un subconjunto) | |
| Pieza | `opciones` | `migrar`, `protegido`, `carpeta`, `modo`, `datos`, `uno`, `form`, `sin_menu`, `solo_lectura`, `solo`, `sin_registro`, `obligatorio` | vacío |
| Campo | `tipo` | `str`, `text`, `int`, `decimal`, `float`, `bool`, `date`, `datetime`, `email`, `fk` (Python + SQLite: `str`, `int`, `float`, `fk`; `fk` solo en Python, Django, React y React Native) | `str` |
| Insercion | `comentario` | `#`, `//`, `{/*` (JSX), `{#` (plantilla de Django), `<!--` (HTML), `/*` (CSS) | `#` |
| Ajustes | `variante` | `ts`, `js` | null |
| Ajustes | `version` | `1` | `1` |
| Motor | `clave` | `postgres`, `mysql`, `sqlite` (alias: `postgresql`, `pg`, `mariadb`) | |
| Backend | `variable` | `DATABASE_URL`, `REFLEX_DB_URL` | |
| Backend | `prisma` | `""`, `express`, `next-fullstack` | `""` |
| PuntoDeConexion | `estado` | `ok`, `falta el marcador`, `falta el archivo` | `""` |
| Pieza `tema` (`--modo`) | `modo` | `auto`, `claro`, `oscuro` (también en inglés) | `auto` (`andamio/estilos/__init__.py`) |

## Stack (`andamio/stacks/base.py:Stack`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `clave` | str | no | | sí | | Identificador del tipo de proyecto, el que se escribe en `crear` |
| `titulo` | str | no | | | | Nombre que se muestra («Django REST») |
| `senal` | str | no | | | | Qué archivos lo identifican, para explicar la detección |
| `detectar` | Callable[[Path], bool] | no | | | | Si una carpeta es un proyecto de este tipo |
| `tipos` | dict[str, str] | no | | | | Tipo de campo → descripción |
| `piezas` | dict[str, Pieza] | no | | | 1 a N Pieza | Piezas que se pueden generar |
| `ejemplo_proyecto` | str | no | `mi-proyecto` | | | Ejemplo de nombre en el menú |
| `siguiente_paso_proyecto` | list[str] | no | `[]` | | | Comandos que se muestran después de crear |
| `contexto_proyecto` | Callable | sí | None | | | Marcadores extra del proyecto |
| `contexto_env` | Callable | sí | None | | | Si está, el `.env` se arma desde `.env.example` con estos valores |
| `validar_nombre` | Callable | sí | None | | | Validación extra del nombre según el proyecto |
| `variantes` | dict[str, str] | no | `{}` | | | `{"ts": "TypeScript", "js": "JavaScript"}`; la primera es la por defecto |
| `detectar_variante` | Callable | sí | None | | | Variante de un proyecto existente (por ejemplo, `tsconfig.json`) |
| `marcadores_variante` | dict | no | `{}` | | | Marcadores propios de cada variante (`ext`, `extx`) |
| `extiende` | str | no | `""` | | 0..1 Stack | Stack cuyas plantillas se reutilizan (`next-fullstack` → `next`) |
| `plantillas` | Traversable | sí | None | | | Solo tests: carpeta de plantillas alternativa |

## Pieza (`andamio/stacks/base.py:Pieza`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `clave` | str | no | | sí, dentro del stack | | Nombre de la pieza (`recurso`, `crud`…) |
| `titulo` | str | no | | | | Título en el menú |
| `descripcion` | str | no | | | | Qué genera |
| `ejemplo` | str | no | | | | Ejemplo de uso (`producto nombre:str`) |
| `preparar` | tuple[str, ...] | no | `()` | | | Lo que el ejemplo necesita que exista antes (tests y sitio) |
| `nombre_defecto` | str | no | `""` | | | Nombre si no se escribe ninguno (`login`, `tema`) |
| `pregunta_nombre` | str | no | `""` | | | Pregunta del menú cuando conviene elegir el nombre |
| `formas` | tuple[str, ...] | no | `("snake",)` | | | Formas del nombre que se muestran en «Se usará» |
| `usa_campos` | bool | no | False | | | Si lleva campos `nombre:tipo` |
| `define_campos` | bool | no | True | | | False si los campos eligen de otra pieza (`busqueda`) |
| `usa_existente` | bool | no | False | | | Agrega a una pieza que ya existe (`accion`, `menu`) |
| `usa_plural` | bool | no | False | | | Si usa el plural (`--plural`) |
| `opciones` | frozenset[str] | no | vacío | | | Opciones extra que acepta |
| `ajustar_palabras` | Callable | sí | None | | | Ajusta las palabras del nombre |
| `campos_reservados` | Callable | sí | None | | | Nombres de campo prohibidos para esta pieza |
| `validar_nombre` | Callable | sí | None | | | Validación extra del nombre |
| `normalizar_opcion` | dict[str, Callable] | no | `{}` | | | Normaliza opciones de texto (`--carpeta`) |
| `contexto` | Callable | sí | None | | | Marcadores propios (por ejemplo, las líneas del modelo) |
| `marcadores` | dict[str, str] | no | `{}` | | | Descripción de los marcadores propios (para el LEEME) |
| `existe_si` | tuple[str, ...] | no | `()` | | | Rutas que indican que la pieza ya se generó |
| `si_no_existe` | frozenset[str] | no | vacío | | | Archivos que se crean solo si faltan |
| `omitir` | Callable | sí | None | | | Archivos que no se crean en esta solicitud |
| `transformar` | Callable | sí | None | | | Último retoque al texto renderizado |
| `inserciones` | tuple[Insercion, ...] | no | `()` | | 1 a N Insercion | Líneas que se agregan a archivos existentes |
| `lectura` | tuple[tuple[str, str], ...] | no | `()` | | | Mapa de lectura: archivo y qué hace |
| `siguiente_paso` | list[str] o Callable | no | `[]` | | | Pasos que se muestran al terminar |
| `despues` | Callable | sí | None | | | Acción después de escribir (`--migrar`) |
| `confirmaciones` | dict[str, str] | no | `{}` | | | Preguntas de sí/no del menú después de escribir |

## Insercion (`andamio/stacks/base.py:Insercion`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `archivo` | str | no | | | | Ruta relativa (puede tener marcadores) |
| `texto` | str | no | | | | Líneas a agregar (puede tener marcadores) |
| `marcador` | str | sí | None | | | Clave `andamio:<clave>`; None = al final del archivo |
| `descripcion` | str | no | `""` | | | Se muestra en el resumen («registro en LOCAL_APPS») |
| `ubicacion` | str | no | `""` | | | Dónde pegarlo si falta el marcador |
| `comentario` | str | no | `#` | | | Cómo empieza un comentario en ese archivo |
| `crear_si_falta` | bool | no | False | | | Crea el archivo si no existe |
| `condicion` | Callable | sí | None | | | Si se agrega según la solicitud |
| `alternativa` | Insercion | sí | None | | 0..1 Insercion | Dónde va en proyectos sin este punto de conexión |

## Solicitud (`andamio/stacks/base.py:Solicitud`)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `stack` | Stack | no | | | N a 1 Stack | Tipo de proyecto |
| `pieza` | Pieza | no | | | N a 1 Pieza | Qué se genera |
| `raiz` | Path | no | | | | Raíz del proyecto |
| `nombre` | Nombre | no | | | 1 a 1 Nombre | Nombre normalizado |
| `campos` | list[Campo] | no | `[]` | | 1 a N Campo | Campos pedidos |
| `opciones` | dict[str, Any] | no | `{}` | | | Opciones válidas para la pieza |
| `contexto` | dict[str, str] | no | `{}` | | | Marcadores calculados para renderizar |
| `variante` | str | no | `""` | | | `ts`, `js` o vacío |
| `guia` | bool | no | True | | | Con comentarios de guía |

## Nombre (`andamio/nucleo/nombres.py:Nombre`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `palabras` | tuple[str, ...] | no | | | | Palabras normalizadas, sin tildes, en minúscula |
| `plural_palabras` | tuple[str, ...] | no | plural automático | | | Plural (automático o `--plural`) |

Propiedades derivadas: `snake`, `pascal`, `camel`, `kebab`, `plural`; `marcadores()` da `@@Nombre@@`, `@@nombre@@`,
`@@nombreCamel@@`, `@@nombreKebab@@`, `@@nombreTitulo@@`, `@@Plural@@`, `@@plural@@`, `@@pluralCamel@@`,
`@@pluralKebab@@`, `@@titulo@@`.

## Campo (`andamio/nucleo/campos.py:Campo`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `nombre` | str | no | | sí, dentro de la pieza | | snake_case; no puede ser `id`, `pk`, `creado`, `actualizado` ni una palabra reservada |
| `tipo` | str | no | `str` | | | Uno de los `tipos` del stack |

## Relacion (`andamio/nucleo/relaciones.py:Relacion`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `campo` | Campo | no | | | 1 a 1 Campo | El campo `:fk` |
| `destino` | Nombre | no | | | N a 1 Nombre | La pieza a la que apunta, con su plural |
| `campos` | list[Campo] | no | `[]` | | | Campos del destino, sacados del historial |

## Plan y sus cambios (`andamio/nucleo/plan.py`)

| Estructura | Campo | Tipo | Nulo | Descripción |
|---|---|---|---|---|
| Plan | `raiz` | Path | no | Carpeta base de las rutas relativas |
| Plan | `nuevos` | dict[Path, _Nuevo] | no | Archivos a crear |
| Plan | `modificados` | dict[Path, _Modificado] | no | Archivos existentes a modificar |
| Plan | `carpetas` | list[Path] | no | Carpetas vacías a crear |
| Plan | `manuales` | list[Manual] | no | Lo que el alumno tiene que pegar a mano |
| Plan | `mantenidos` | list[Path] | no | Archivos «solo si faltan» que ya existían |
| Plan | `conflictos` | list[str] | no | Archivos que ya existen (bloquean todo el plan) |
| _Nuevo | `ruta`, `contenido` | Path, bytes | no | Archivo nuevo y su contenido |
| _Modificado | `ruta`, `original`, `texto`, `bom`, `descripciones` | Path, bytes, str, bool, list[str] | no | Contenido original (para deshacer y detectar cambios), texto nuevo, si tenía BOM y qué se agregó |
| Manual | `ruta`, `texto`, `motivo`, `donde` | Path, str, str, str | no | Archivo, líneas, por qué no se pudo y dónde pegarlas |

## Ajustes: `andamio.json` (`andamio/nucleo/ajustes.py:Ajustes`, inmutable)

| Campo | Tipo | Nulo | Por defecto | Único | Relación | Descripción |
|---|---|---|---|---|---|---|
| `version` | int | no | 1 | | | Versión del formato (solo en el archivo) |
| `stack` | str | sí | None | | N a 1 Stack | Si está, esa carpeta es la raíz del proyecto |
| `variante` | str | sí | None | | | `ts` o `js` |
| `guia` | bool | sí | None (= sí) | | | `false` = como `--sin-guia` |
| `plantillas` | str | no | `.andamio/plantillas` | | | Carpeta de plantillas propias (relativa, sin `..`) |
| `conexiones` | dict[str, str] | no | `{}` | | | Archivo de cada punto de conexión (`{"rutas": "src/router.tsx"}`) |

## Entrada de historial: `.andamio/historial.jsonl` (`andamio/nucleo/historial.py`)

| Campo (JSON) | Tipo | Nulo | Por defecto | Descripción |
|---|---|---|---|---|
| `fecha` | str (ISO, segundos) | no | ahora | Cuándo se generó |
| `andamio` | str | no | `__version__` | Versión de andamio que lo generó |
| `pieza` | str | no | | Clave de la pieza |
| `nombre` | str | no | | Nombre en snake_case |
| `plural` | str | no | | Plural en snake_case |
| `campos` | list[{nombre, tipo}] | no | `[]` | Campos |
| `opciones` | dict | no | `{}` | Opciones de texto, booleanas o enteras activas |
| `variante` | str | sí | ausente | `ts` o `js` |

## ArchivoPlantilla (`andamio/nucleo/plantillas.py`, inmutable)

| Campo | Tipo | Nulo | Descripción |
|---|---|---|---|
| `partes` | tuple[str, ...] | no | Ruta relativa dentro de la carpeta de la plantilla (`gitignore` se renombra a `.gitignore`) |
| `contenido` | bytes | no | Contenido; `texto` es None si es binario (imágenes, fuentes) |

## Conexión a base de datos (`andamio/base_datos.py`, `andamio/base_prisma.py`)

| Estructura | Campo | Tipo | Nulo | Por defecto | Descripción |
|---|---|---|---|---|---|
| Motor | `clave`, `titulo`, `puerto`, `usuario`, `imagen` | str, str, int, str, str | no | | `postgres` (5432, `postgres:17`), `mysql` (3306, `mysql:8.4`), `sqlite` |
| Backend | `variable` | str | no | | Variable del `.env` |
| Backend | `esquemas` | dict[str, str] | no | | Motor → cómo empieza la URL (`postgresql+psycopg`…) |
| Backend | `drivers` | dict[str, tuple] | no | | Motor → línea de `requirements.txt` |
| Backend | `pasos` | tuple[str, ...] | no | | Pasos después de configurar |
| Backend | `defecto` | str | no | | Qué se usa sin la variable |
| Backend | `prisma` | str | no | `""` | `express` o `next-fullstack`: se configura Prisma |
| Conexion | `motor` | Motor | no | | Motor elegido |
| Conexion | `host` | str | no | `localhost` | Servidor |
| Conexion | `puerto` | int | no | 0 (el del motor) | Puerto |
| Conexion | `nombre` | str | no | nombre de la carpeta | Nombre de la base |
| Conexion | `usuario` | str | no | el del motor (`app` en Docker) | Usuario |
| Conexion | `clave` | str | no | `""` (al azar en Docker) | Contraseña: solo se escribe en `.env` |
| Conexion | `opciones` | str | no | `""` | Lo que va después de `?` en la URL |
| Adaptador | `paquete`, `clase`, `provider` | str | no | | Adaptador de Prisma por motor |
| Proyecto (Prisma) | `db`, `url`, `url_sqlite`, `tests` | tuple, str, str, tuple | no | | Dónde está la conexión y los tests en Express y Next.js full stack |

## Revisión del proyecto (`andamio/inspeccion.py`, `andamio/nucleo/lectura.py`)

| Estructura | Campo | Tipo | Descripción |
|---|---|---|---|
| Pendiente | `archivo`, `linea`, `texto` | str, int, str | Una marca `TODO(logica)` |
| PuntoDeConexion | `archivo`, `marcador`, `linea`, `ubicacion`, `piezas`, `estado` | str, str, str, str, list[str], str | Un marcador `andamio:<clave>` y si está |
| EstadoPieza | `entrada`, `archivos`, `conexiones`, `error` | Entrada, list, list, str | Resultado de `mapa` para una pieza; `completa` si no falta nada |
