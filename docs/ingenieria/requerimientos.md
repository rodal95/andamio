# Requerimientos de andamio

Relevados desde el código, los tests, el historial (`git log`, PR #1 a #12) y los docs del repo, al 2026-12-08.
Lo que no se pudo confirmar dice **A confirmar**. La prioridad es una propuesta (Alta = sin eso la herramienta no
sirve; Media = la hace cómoda o segura; Baja = complemento): **A confirmar** con el dueño.

## Alcance

andamio es una CLI de Python (solo biblioteca estándar, Python 3.10+) que crea proyectos base en 12 tipos de
proyecto y les agrega piezas (74 piezas en total) para que el alumno se concentre en la lógica. Corre en la PC del
alumno; no tiene servidor, base de datos, usuarios ni login propios (ver [negocio](../negocio.md) y
[arquitectura](../arquitectura.md)).

**Dentro del alcance:** crear proyectos, generar piezas, revisar el proyecto (`info`, `mapa`, `pendientes`, `init`,
`comandos`), conectar la base (`base`), configurar el PATH, exportar plantillas, distribuir (Releases) y el sitio de
guías (GitHub Pages).

**Fuera del alcance:** ejecutar ni desplegar los proyectos generados, levantar Docker, la lógica propia del alumno
(`TODO(logica)`), acceso a red en tiempo de ejecución.

## Actores

| Actor | Descripción |
|---|---|
| Alumno | Usa la CLI o el menú para crear proyectos y piezas y revisarlos. |
| Docente | Además, exporta y edita plantillas, agrega piezas o stacks y publica versiones. |
| GitHub Actions | Corre los tests, arma la Release y publica el sitio. |

## Requerimientos funcionales

| RF | Requerimiento | Actor | Prioridad | Criterio de aceptación | Dónde se cumple |
|---|---|---|---|---|---|
| RF01 | Crear un proyecto base de cualquiera de los 12 tipos en una carpeta nueva | Alumno | Alta | `crear <tipo> <nombre>` deja el proyecto con sus archivos y los pasos siguientes; un tipo desconocido da error en español | `andamio/acciones.py:crear_proyecto`, `andamio/nucleo/generador.py:planificar_proyecto` |
| RF02 | Crear el proyecto en la carpeta actual (`crear <tipo> .`) | Alumno | Media | Solo si está vacía (tolera `.git`, `LICENSE`…); el nombre sale de la carpeta | `andamio/nucleo/generador.py:validar_carpeta_actual` |
| RF03 | Elegir TypeScript o JavaScript y detectar la variante de un proyecto existente | Alumno | Media | `--js` genera `.jsx`/`.js`; con `tsconfig.json` se genera `.tsx` | `andamio/stacks/_js.py`, `andamio/acciones.py:crear_proyecto` |
| RF04 | Generar una pieza en un proyecto existente, desde cualquier subcarpeta | Alumno | Alta | `nuevo <pieza> <nombre> <campos>` crea los archivos, los conecta y muestra los pasos siguientes | `andamio/acciones.py:nuevo`, `generar_pieza`, `andamio/nucleo/generador.py:planificar_pieza` |
| RF05 | Validar nombres: singular, plural en castellano, sin palabras reservadas ni nombres prohibidos por Windows | Alumno | Alta | Un plural o un nombre reservado se rechaza con sugerencia (`--plural`) | `andamio/nucleo/nombres.py:validar_nombre`, `parece_plural`, `pluralizar` |
| RF06 | Validar los campos `nombre:tipo` según el stack | Alumno | Alta | Tipo desconocido, campo repetido o reservado (`id`, `pk`, `creado`, `actualizado`) se rechaza | `andamio/nucleo/campos.py:parsear_campo`, `validar_campos` |
| RF07 | Relacionar piezas con campos `:fk` | Alumno | Media | El campo apunta a una pieza ya generada y toma su plural y campos del historial | `andamio/nucleo/relaciones.py:de_campos` |
| RF08 | Conectar la pieza en los puntos `andamio:<clave>` sin duplicar líneas; si falta el marcador, decir qué pegar | Alumno | Alta | La pieza se genera igual y se muestran las líneas a pegar | `andamio/nucleo/plan.py:Plan.insertar`, `mostrar_manuales`, `andamio/nucleo/insercion.py:ya_presente` |
| RF09 | Escribir todo o nada y nunca sobrescribir | Alumno | Alta | Si un archivo existe no se escribe nada; si falla una escritura o se interrumpe, se deshace todo | `andamio/nucleo/plan.py:Plan.validar`, `Plan.aplicar`, `Plan._deshacer` |
| RF10 | Simular sin tocar nada (`--simular`) | Alumno | Media | Muestra los archivos a crear y modificar y no escribe | `andamio/acciones.py:_cerrar` |
| RF11 | Menú interactivo (`andamio` sin argumentos) | Alumno | Alta | Pregunta cada dato, lo valida, confirma antes de escribir; cancelar no escribe | `andamio/menu.py:ejecutar` |
| RF12 | Mostrar qué se puede generar (`info`) | Alumno | Media | Tipo detectado, configuración, piezas y tipos de campo | `andamio/acciones.py:info` |
| RF13 | Mapa de lo generado (`mapa`) | Alumno | Media | Lista las piezas del historial y avisa si faltan archivos, conexiones o los campos no coinciden entre API e interfaz | `andamio/inspeccion.py:mapa`, `revisar_entrada` |
| RF14 | Listar dónde falta lógica (`pendientes`) | Alumno | Media | Lista cada `TODO(logica)` con archivo y línea | `andamio/inspeccion.py:pendientes`, `buscar_pendientes` |
| RF15 | Preparar un proyecto existente (`init`) | Alumno | Media | Detecta el tipo, muestra los puntos de conexión presentes y faltantes, crea `andamio.json` sin tocar el código | `andamio/inspeccion.py:init`, `puntos_de_conexion` |
| RF16 | Conectar la API a PostgreSQL, MySQL o SQLite (`base`), con Docker opcional | Alumno | Media | Escribe `.env`, `.env.example` sin datos reales, driver o Prisma y `docker-compose.yml`; rechaza frontends | `andamio/base_datos.py:base`, `planificar`, `andamio/base_prisma.py` |
| RF17 | Correr la migración al generar (`--migrar`) | Alumno | Media | Si las dependencias no se importan o la migración falla, los archivos quedan y se explica qué correr | `andamio/stacks/django.py:migrador`; `_migrar` en `express.py` y `reflex.py` |
| RF18 | Mostrar el árbol de comandos, opciones y piezas (`comandos`) | Alumno | Baja | Lista todo, con la forma general de cada pieza | `andamio/comandos.py:arbol`, `forma_general` |
| RF19 | Agregar andamio al PATH (`configurar`) | Alumno | Baja | En Windows lo agrega al PATH del usuario sin admin y sin duplicar; desde un venv no toca nada; en Linux/Mac explica | `andamio/configurar.py:configurar` |
| RF20 | Exportar plantillas al proyecto y usarlas antes que las incorporadas | Docente | Media | `plantillas exportar [pieza]` copia con `LEEME.md` sin pisar lo exportado; `nuevo` usa las exportadas | `andamio/exportar.py:exportar`, `andamio/nucleo/generador.py:ubicar_plantilla` |
| RF21 | Guía HTML del proyecto (`andamio-guia.html`) | Alumno | Media | Se crea con el proyecto, se actualiza después de cada `nuevo` y va al `.gitignore` | `andamio/guia_html.py:escribir`, `actualizar` |
| RF22 | Código comentado para aprender (`guía:`) y marcas `TODO(logica)`; `--sin-guia` las quita | Alumno | Media | Sin guía no quedan comentarios `guía:` pero sí las marcas; queda anotado en `andamio.json` | `andamio/nucleo/ajustes.py:guia`, `andamio/nucleo/motor.py:renderizar` |
| RF23 | Comandos, piezas y opciones también en inglés | Alumno | Baja | `create`, `new resource`, `--dry-run`… hacen lo mismo | `andamio/cli.py:ALIAS_COMANDOS`, `ALIAS_ACCIONES`, `andamio/acciones.py:ALIAS_PIEZAS` |
| RF24 | Login en los proyectos generados (`nuevo login`, `--protegido`, `--obligatorio`, `--sin-registro`) con el mismo contrato en las APIs | Alumno | Alta | Las rutas `/api/registro/`, `/api/token/`, `/api/token/refresh/`, `/api/yo/` responden igual en Django, FastAPI, Express y Next.js full stack | `andamio/plantillas/*/login/`, `andamio/stacks/*.py` |
| RF25 | Estilos: `tema` (colores y modo oscuro), `ui <parte>` y `estilo <nombre>` sin reescribir CSS propio | Alumno | Baja | El CSS queda conectado al proyecto y usa las variables del tema | `andamio/estilos/`, `andamio/stacks/*.py` |
| RF26 | Errores esperables en español con sugerencia; inesperados con pedido de captura | Alumno | Alta | Código de salida 1, mensaje + sugerencia; Ctrl+C sale con 130 sin traceback | `andamio/cli.py:main`, `andamio/nucleo/errores.py:AndamioError` |
| RF27 | Publicar una versión con `.whl`, `andamio.pyz` y `.zip` | Docente | Alta | Tag `v*` igual a `__version__`; tests, empaquetado probado y Release con notas del CHANGELOG | `.github/workflows/release.yml`, `scripts/empaquetar.py` |
| RF28 | Publicar el sitio de guías con demostraciones ejecutadas de verdad | Docente | Media | Push a `main` que toque `sitio/` o `andamio/` regenera `sitio/datos.js` y publica en Pages | `.github/workflows/sitio.yml`, `scripts/sitio.py` |

## Requerimientos no funcionales

| RNF | Categoría | Requerimiento | Métrica o criterio | Cómo se verifica |
|---|---|---|---|---|
| RNF01 | Portabilidad | Corre en Windows, Linux y Mac con Python 3.10 o más nuevo | Matriz Ubuntu/Windows × 3.10/3.13 en verde | CI `ci.yml` (job `tests`) |
| RNF02 | Mantenibilidad / instalación | Sin dependencias externas | `dependencies = []` en `pyproject.toml` | Revisión de `pyproject.toml`; `test_empaquetado.py` |
| RNF03 | Disponibilidad / usabilidad | Se usa sin permisos de administrador ni internet | `python andamio.pyz` funciona desde cualquier carpeta | `tests/integracion/test_empaquetado.py::test_pyz_funciona_desde_cualquier_carpeta` |
| RNF04 | Integridad | Nunca sobrescribe y deshace ante cualquier falla | 0 archivos escritos si hay conflicto; vuelta atrás completa | `tests/unit/test_plan.py` (`test_nunca_sobrescribe_y_no_escribe_nada`, `test_deshace_todo_si_falla_una_escritura`, `test_deshace_si_se_interrumpe`) |
| RNF05 | Compatibilidad | Escribe UTF-8 con LF y respeta BOM y CRLF de archivos existentes | Archivos modificados conservan su fin de línea | `tests/unit/test_plan.py::test_preserva_bom_y_crlf`, `test_escribe_utf8_y_saltos_lf` |
| RNF06 | Usabilidad | Mensajes, ayuda y menú en español rioplatense, con sugerencia de qué hacer | Ningún error esperable muestra traceback | `tests/unit/test_cli.py` (`test_nuevo_errores_esperables`, `test_ayuda_en_espanol`) |
| RNF07 | Accesibilidad | Sin colores si `NO_COLOR` existe o `TERM=dumb` | Salida sin códigos ANSI | `andamio/nucleo/consola.py:_detectar_color`; test **A confirmar** (no se encontró uno específico) |
| RNF08 | Seguridad | `andamio.json` solo acepta claves conocidas y rutas relativas dentro del proyecto | Rutas absolutas o con `..` se rechazan | `tests/integracion/test_ajustes.py::test_errores_claros_en_andamio_json` |
| RNF09 | Seguridad (proyectos generados) | Secretos solo en `.env`; `.env.example` sin datos reales; `SECRET_KEY` al azar; contraseña de la base nunca en pantalla | `Conexion.oculta`; `.env` en `.gitignore` | `tests/integracion/test_base_datos.py`, `andamio/stacks/django.py` (`contexto_env`) |
| RNF10 | Seguridad (proyectos generados) | La API de Django pide login por defecto, limita registros por IP real (`X-Real-IP`) y el token de Next.js vive en cookie httpOnly | Decisiones D2 a D4 | Tests generados (`django/login/@@plural@@/tests.py::test_registro_tiene_un_limite_por_ip`), `tests/integracion/test_login_navegador.py` (`--lento`) |
| RNF11 | Seguridad (cadena de suministro) | Las dependencias de las plantillas no tienen vulnerabilidades conocidas | 0 hallazgos | `uvx pip-audit -r andamio/plantillas/{django,fastapi,reflex}/_proyecto/requirements.txt` (2026-12-08: 0); `npm audit` de las plantillas JS **A confirmar** (no tienen lockfile) |
| RNF12 | Calidad de lo generado | Los proyectos generados instalan, compilan y pasan sus tests | Job `lento` en verde; corre en `main`, los lunes y a pedido | CI `ci.yml` (job `lento`, ~38–48 min) |
| RNF13 | Rendimiento | La suite rápida corre en menos de un minuto | 42,7 s medidos el 2026-12-08 | `python -m pytest` |
| RNF14 | Rendimiento | Generar una pieza es inmediato | **A confirmar** (no hay medición) | — |
| RNF15 | Privacidad | Sin acceso a red en tiempo de ejecución (solo prueba de puerto local en `base`) | Ningún módulo usa HTTP | `grep` de `urllib.request`/`http.client` en `andamio/` (solo `urllib.parse`); `andamio/base_datos.py:puerto_en_uso` |
| RNF16 | Mantenibilidad | Agregar una pieza o un stack sin tocar el núcleo | Plantillas + `Pieza(...)`/`Stack(...)` | `docs/docente.md`; `tests/unit/test_plantillas.py`, `tests/integracion/test_coherencia.py` |
| RNF17 | Usabilidad (sitio) | Sitio responsive y en modo oscuro según el sistema | 25 reglas `@media`, `prefers-color-scheme: dark` en `sitio/estilos.css` | `tests/integracion/test_sitio.py`; revisión visual **A confirmar** |

## Trazabilidad

Casos de uso de [docs/diseno/casos-de-uso.md](../diseno/casos-de-uso.md); entidades de
[docs/diseno/der.md](../diseno/der.md). La «pantalla» es la terminal (comando) salvo que se indique.

| RF | Caso de uso | Entidades | Pantalla | Test |
|---|---|---|---|---|
| RF01 | Crear un proyecto | Stack, Plan, Ajustes | `andamio crear` | `tests/unit/test_cli.py::test_crear_proyecto`, `test_crear_tipo_desconocido` |
| RF02 | Crear un proyecto | Plan | `andamio crear <tipo> .` | `tests/integracion/test_crear_aqui.py::test_la_carpeta_tiene_que_estar_vacia` |
| RF03 | Crear un proyecto | Stack (variante) | `andamio crear --js` | `tests/integracion/test_variantes_js.py` |
| RF04 | Generar una pieza | Solicitud, Pieza, Plan, Historial | `andamio nuevo` | `tests/unit/test_cli.py::test_nuevo_genera_inserta_y_muestra_siguiente_paso`, `test_nuevo_desde_subcarpeta` |
| RF05 | Generar una pieza | Nombre | `andamio nuevo` | `tests/unit/test_nombres.py`, `tests/integracion/test_nombres_riesgosos.py`, `tests/unit/test_cli.py::test_plural_explicito` |
| RF06 | Generar una pieza | Campo | `andamio nuevo` | `tests/unit/test_campos.py` |
| RF07 | Generar una pieza | Relacion, Historial | `andamio nuevo ... categoria:fk` | `tests/integracion/test_django.py`, `test_react.py`, `test_python.py` |
| RF08 | Generar una pieza | Insercion, Plan | `andamio nuevo` | `tests/unit/test_plan.py::test_insercion_sin_marcador_genera_igual_e_indica_que_pegar`, `test_insercion_no_duplica`; `tests/unit/test_cli.py::test_nuevo_con_marcador_borrado` |
| RF09 | Generar una pieza | Plan | `andamio nuevo` | `tests/unit/test_plan.py::test_deshace_todo_si_falla_una_escritura`; `tests/unit/test_cli.py::test_nuevo_dos_veces_cancela_sin_escribir` |
| RF10 | Simular sin tocar nada | Plan | `--simular` | `tests/unit/test_cli.py::test_crear_simulado_no_escribe`, `test_nuevo_simulado` |
| RF11 | Usar el menú interactivo | Solicitud | `andamio` | `tests/unit/test_menu.py` |
| RF12 | Ver qué se puede generar | Stack, Ajustes | `andamio info` | `tests/unit/test_cli.py::test_info` |
| RF13 | Ver el mapa de piezas | Historial, EstadoPieza | `andamio mapa` | `tests/integracion/test_mapa.py` |
| RF14 | Listar dónde falta lógica | Pendiente | `andamio pendientes` | `tests/integracion/test_guia.py::test_pendientes` |
| RF15 | Preparar un proyecto existente | Ajustes, PuntoDeConexion | `andamio init` | `tests/integracion/test_ajustes.py::test_init_en_un_proyecto_que_no_hizo_andamio` |
| RF16 | Conectar la base de datos | Conexion, Motor | `andamio base` | `tests/integracion/test_base_datos.py` |
| RF17 | Generar una pieza | Solicitud | `andamio nuevo ... --migrar` | `tests/integracion/test_django.py`, `test_express.py`, `test_reflex.py` |
| RF18 | Ver el árbol de comandos | Stack, Pieza | `andamio comandos` | `tests/integracion/test_ingles.py::test_comandos_muestra_todo` |
| RF19 | Configurar el comando andamio | — | `andamio configurar` | `tests/unit/test_configurar.py` |
| RF20 | Exportar y modificar plantillas | ArchivoPlantilla | `andamio plantillas exportar` | `tests/integracion/test_exportar.py`; `tests/unit/test_cli.py::test_plantillas_personalizadas` |
| RF21 | Crear un proyecto / Generar una pieza | Historial | `andamio-guia.html` (navegador) | `tests/integracion/test_guia_html.py` |
| RF22 | Crear un proyecto / Generar una pieza | Ajustes | `--sin-guia` | `tests/integracion/test_guia.py` |
| RF23 | Todos | — | comandos en inglés | `tests/integracion/test_ingles.py` |
| RF24 | Generar una pieza | Pieza `login` | `andamio nuevo login` | `tests/integracion/test_login_react.py`, `test_fastapi.py`, `test_express.py`; navegador: `test_login_navegador.py` (`--lento`) |
| RF25 | Generar una pieza | Pieza `tema`/`ui`/`estilo` | `andamio nuevo tema` | `tests/integracion/test_estilos.py` |
| RF26 | Todos | AndamioError | terminal | `tests/unit/test_cli.py::test_nuevo_errores_esperables`, `test_error_inesperado_no_oculta_el_detalle` |
| RF27 | Publicar una versión | — | GitHub Actions | `tests/integracion/test_empaquetado.py` |
| RF28 | Publicar el sitio | — | `https://rodal95.github.io/andamio/` | `tests/integracion/test_sitio.py` |

## Reglas base: qué aplica

andamio es una CLI sin servidor, base ni usuarios: varias reglas base no aplican a la herramienta, pero sí a los
proyectos que genera. Se evaluó cada regla en las dos.

| Regla base | andamio (CLI) | Proyectos generados |
|---|---|---|
| CRUD con borrado lógico y papelera (R64, R79) | No aplica (no administra datos) | No cumplido (B5) |
| Auditoría con antes/después (R82) | No aplica | No cumplido (B6) |
| Ids públicos (uuid/slug) en URLs (R83) | No aplica | No cumplido (B7) |
| Manejo de errores único con id (R77) | Parcial: manejador único en `cli.py:main`, sin id ni registro (B2) | **A confirmar** (no se revisó por stack) |
| Modo oscuro y responsive (R91, R92) | Sitio: responsive y oscuro según el sistema, sin botón (B1) | Pieza `tema --modo auto` (opcional) |
| Límite de intentos en login (R34) | No aplica | No cumplido (B3, B4) |
| IP de `X-Real-IP` detrás de Railway (R62) | No aplica | Cumplido en Django (D4); en los demás no hay límite por IP (B4) |
| `check --deploy` (R29) | No aplica (no es Django) | Django: `DEBUG=False` por defecto, 4 avisos de HTTPS (B8) |
| `pip-audit` / `npm audit` (R35) | Sin dependencias | Python: 0 hallazgos; JS sin lockfile, no auditado (B9) |
| CI (R86) | Cumplido (`ci.yml`, `release.yml`, `sitio.yml`) | Las plantillas traen tests; sin workflow de CI propio (**A confirmar** si corresponde) |
| Límite de uso de IA | No aplica (no usa IA) | No aplica |

## Brechas

Nada de esto tiene issue en GitHub todavía (el repo no tiene issues). Las de seguridad no se publican como issue
sin consultar (R56).

| # | Brecha | Requerimiento | Issue |
|---|---|---|---|
| B1 | El sitio sigue el modo oscuro del sistema pero no tiene botón Claro / Oscuro / Sistema | R92, RNF17 | — |
| B2 | Un error inesperado de la CLI no tiene id ni queda registrado; solo pide mandar la captura al docente | R77, RF26 | — |
| B3 | `/api/token/` (login) no tiene límite de intentos en ninguna API generada (Django, FastAPI, Express, Next.js full stack) | R34, RF24 | **Resuelto el 08/12** (PR #13; queda el login de `django-web`) |
| B4 | El registro solo tiene límite por IP en Django; en FastAPI, Express y Next.js full stack no hay límite | R34, R62, RF24 | **Resuelto el 08/12** (PR #13) |
| B5 | El `crud` generado borra físicamente: sin borrado lógico, papelera ni restaurar. **A confirmar** si se quiere en proyectos de alumnos | R64, R79 | — |
| B6 | Los proyectos generados no auditan las operaciones | R82 | — |
| B7 | Las rutas del `crud` usan el id numérico (`/productos/3`, `/api/productos/3/`) | R83 | — |
| B8 | Django generado: `check --deploy` con `DEBUG=False` da 4 avisos (W004 HSTS, W008 SSL redirect, W012 cookie de sesión segura, W016 cookie CSRF segura). `django-web` no se probó | R29 | **Resuelto el 08/12** (PR #13) |
| B9 | Las plantillas de JavaScript no se auditan (`npm audit`): no traen lockfile | R35, RNF11 | — |
| B10 | No hay test que controle `NO_COLOR` / `TERM=dumb` | RNF07 | — |
