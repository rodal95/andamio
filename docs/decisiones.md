# Decisiones

La más nueva arriba. Cada una: qué se decidió, por qué y qué se descartó.

<a id="d14"></a>

## D14 — `NUM_PROXIES` vale 1 por defecto en Railway (2026-12-08)

Con 0 por defecto (D4), publicar en Railway sin cargar `NUM_PROXIES=1` hacía que todos los pedidos tuvieran la IP del
proxy: el límite de 5 intentos fallidos por minuto pasaba a ser uno solo para toda la app (cinco errores ajenos dejaban
afuera a todos). Ahora, si `NUM_PROXIES` no está definida, vale 1 cuando existe `RAILWAY_ENVIRONMENT_NAME` (Railway la
pone en todos los servicios) y 0 en cualquier otro lado; si está definida, manda ella (por ejemplo `NUM_PROXIES=0` para
un servicio sin el proxy de Railway delante). El `.env.example` la deja comentada para que un `.env` copiado no pise la
detección. **Descartado:** 1 siempre por defecto, porque en la PC cualquiera podría inventarse la IP con `X-Real-IP`;
y detectar por `RAILWAY_PUBLIC_DOMAIN`, que no existe en los servicios sin dominio público.

<a id="d13"></a>

## D13 — Límites de intentos en memoria, contando solo los fallidos; Django publicado va por https (2026-12-08)

El login de las APIs generadas (Django, FastAPI, Express y Next.js full stack) cuenta los intentos **fallidos**: 5 por
minuto por IP y 20 por hora por cuenta; el registro, 10 por hora por IP (todos los pedidos). Contar solo los fallidos evita
que un aula entera detrás de la misma IP pública se bloquee al entrar. Los contadores viven en la memoria del proceso (en
Django, en su caché): alcanzan para una réplica; con varias, hace falta un almacén compartido y se documenta así. La IP sigue
D4; sin `X-Real-IP` válida, la de la conexión (Next.js no la expone: sin proxy, todos los pedidos cuentan juntos).
Django con `DEBUG=False` activa `SECURE_PROXY_SSL_HEADER`, la redirección a https, HSTS sin subdominios y cookies `Secure`;
el Next.js que reenvía a la API le pasa `X-Forwarded-Proto: https` para que la red privada de Railway no caiga en la
redirección. **Descartado:** slowapi y express-rate-limit (una dependencia más para lo que resuelven 60 líneas sin
dependencias, y no distinguen intentos fallidos sin configuración extra); el fallback de DRF a `X-Forwarded-For`.

<a id="d6"></a>

## D6 — CI con matriz reducida en los PR y el job lento fuera de los PR (2026-12-08, PR #12)

**Decisión:** en un PR los tests corren solo en Ubuntu con Python 3.13; la matriz completa (Ubuntu y Windows, 3.10 y
3.13) y el job `--lento` (~48 min) corren en `main`, los lunes y a mano. Un PR que solo cambia documentación no
corre CI. **Contexto:** ahorrar minutos de GitHub Actions (Windows cobra el doble). **Descartado:** la matriz
completa en cada PR, por costo. **Consecuencias:** un problema propio de Windows o del job lento puede aparecer
recién en `main` o el lunes; se prueba antes con *Run workflow* sobre la rama.

<a id="d5"></a>

## D5 — Los tests ignoran solo el aviso de opentelemetry, sin fijar versiones (2026-12-07)

FastAPI 0.16x importa `opentelemetry._logs`, que opentelemetry 1.46 marcó como deprecado. Nuestro test corre los tests
generados con `-W error`, así que fallaba. Se ignora ese aviso por su texto exacto; cualquier otro sigue siendo error.
**Descartado:** fijar fastapi u opentelemetry en la plantilla, porque dejaría a los proyectos de los alumnos atados a
versiones viejas por un aviso que no es de su código.

<a id="d4"></a>

## D4 — La IP real detrás de Railway sale de `X-Real-IP` (2026-12-07)

El proxy de Railway pisa `X-Real-IP` con la IP real y reenvía `X-Forwarded-For` tal como lo manda el cliente, así que
este último se puede falsificar entero. Con `NUM_PROXIES=1` el límite de registros usa `X-Real-IP`; con 0 (en la PC),
la IP de la conexión. **Descartado:** el último valor de `X-Forwarded-For`, que en Railway también lo pone el cliente.
El valor por defecto de `NUM_PROXIES` se ajustó en [D14](#d14).

<a id="d3"></a>

## D3 — El login de Next.js es un BFF con cookie httpOnly (2026-12-07)

El token JWT queda en una cookie httpOnly que el navegador no puede leer, y Next.js le habla a la API. **Descartado:**
guardar el token en `localStorage`, que cualquier script de la página puede leer.

<a id="d2"></a>

## D2 — La API de Django pide login por defecto y las listas vienen por páginas (2026-12-07)

Lo seguro y lo que escala es lo que viene hecho; abrir un recurso es una decisión explícita. Los clientes generados
(React, React Native, Next.js) aceptan la lista por páginas (`{results}`) y la lista entera.

<a id="d1"></a>

## D1 — Los decimales viajan como texto (2026-12-07)

Django REST Framework serializa `DecimalField` como texto (`"10.50"`) para no perder precisión. Los tipos de los
clientes son `number | string` y se convierten con `Number(...)` para mostrar.

## Decisiones de la primera etapa (registradas el 2026-12-08)

Se tomaron al armar las primeras versiones y se anotaron después, desde el código, el CHANGELOG y el historial. Los
números siguen el orden en que se registraron, no la fecha. Las alternativas que no quedaron escritas dicen
**A confirmar**.

<a id="d12"></a>

## D12 — Las APIs generadas cumplen el mismo contrato (2026-11-19, v1.1.0; login el 2026-11-22, PR #8)

**Decisión:** Django, FastAPI, Express y Next.js full stack exponen las mismas rutas (`/api/<plural>/`, y con
`nuevo login` `/api/registro/`, `/api/token/`, `/api/token/refresh/`, `/api/yo/`) y los mismos errores 400 por
campo en español. **Contexto:** que cualquier frontend generado (React, Vue, Next.js, HTML + JS, React Native,
Reflex `crud-api`) sirva con cualquier backend. **Descartado:** **A confirmar**. **Consecuencias:** un cambio en el
contrato toca todos los backends y clientes (ver D1 y D2, que cambiaron la forma de la lista y de los decimales).

<a id="d11"></a>

## D11 — Distribución por GitHub Releases: `.whl`, `andamio.pyz` y `.zip` (2026-11-19, v1.0.0)

**Decisión:** cada Release publica el `.whl` (se instala con `python -m pip install <url>` o `pipx` en Linux),
`andamio.pyz` (un solo archivo que corre sin instalar) y un `.zip`. **Contexto:** PCs de laboratorio sin permisos
de administrador ni internet (README, preguntas frecuentes). **Descartado:** publicar en PyPI: **A confirmar** (no
figura el motivo). **Consecuencias:** la URL de instalación cambia con cada versión y hay que actualizarla en el
README; `release.yml` prueba lo empaquetado antes de publicar.

<a id="d10"></a>

## D10 — Los comandos se muestran con `python -m andamio` (2026-11-19, v1.1.0)

**Decisión:** mensajes, ayuda, README y proyectos generados muestran `python -m andamio ...` (o
`python andamio.pyz ...`); el comando corto `andamio` es opcional con `andamio configurar`. **Contexto:** `python -m andamio`
funciona en cualquier PC, aunque la carpeta de andamio no esté en el PATH (README, preguntas frecuentes). La
instalación se documenta con `python -m pip` porque el Python de la Microsoft Store no trae `py`.
**Descartado:** depender de `andamio` en el PATH. **Consecuencias:** comandos más largos; `configurar` agrega la
carpeta al PATH del usuario sin admin.

<a id="d9"></a>

## D9 — Las piezas se enganchan en líneas marcador `andamio:<clave>` (2026-11-19, v1.0.0)

**Decisión:** el código generado trae líneas marcador (rutas, imports, menú, estilos) donde andamio inserta las
líneas de cada pieza nueva; una línea ya presente no se repite. Si falta el marcador, la pieza se genera igual y se
dice qué pegar y dónde. **Contexto:** conectar piezas en archivos que el alumno edita sin analizar su código.
**Descartado:** **A confirmar**. **Consecuencias:** un proyecto no creado con andamio necesita `init` para ver qué
marcadores faltan; los proyectos viejos reciben instrucciones manuales cuando aparece un marcador nuevo.

<a id="d8"></a>

## D8 — Escritura todo o nada que nunca sobrescribe (2026-11-19, v1.0.0)

**Decisión:** cada comando arma un plan completo, lo valida (ningún archivo a crear existe, ningún marcador de
plantilla desconocido) y recién ahí escribe; si una escritura falla o se interrumpe, o un archivo cambió mientras
tanto, se deshace todo (`andamio/nucleo/plan.py`). **Contexto:** el alumno no puede perder código propio por usar
la herramienta. **Descartado:** **A confirmar**. **Consecuencias:** generar dos veces la misma pieza se rechaza en
vez de actualizarla; `--simular` sale gratis del mismo plan.

<a id="d7"></a>

## D7 — Solo biblioteca estándar de Python, 3.10 o más nuevo (2026-11-19, v1.0.0)

**Decisión:** el paquete no tiene dependencias (`dependencies = []` en `pyproject.toml`); el motor de plantillas
`@@marcador@@`, la CLI (argparse) y el menú son propios. **Contexto:** poder distribuir `andamio.pyz` como un solo
archivo que corre sin instalar nada (D11). **Descartado:** motores o frameworks de CLI de terceros: **A confirmar**
(no figura cuáles se evaluaron). **Consecuencias:** se mantiene código propio para plantillas y consola; las
dependencias de cada stack viven solo en las plantillas de los proyectos generados.
