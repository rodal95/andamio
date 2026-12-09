"""Configuración de Django para @@proyectoTitulo@@.

Los valores que cambian entre tu PC y un servidor (clave secreta, DEBUG, base de
datos, orígenes permitidos) se leen del archivo .env, que NO se sube a git.
Si no tenés el .env, copiá .env.example con el nombre .env.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def leer_lista(nombre, defecto=""):
    """Lee una variable del .env con valores separados por coma: a,b,c -> ["a", "b", "c"]."""
    return [valor.strip() for valor in os.getenv(nombre, defecto).split(",") if valor.strip()]


def num_proxies(entorno=os.environ):
    """Cuántos proxies hay delante de la API, para saber la IP real de quien pide (los límites).

    Si NUM_PROXIES está en el .env o en las variables del servicio, manda ese valor. Si no, 1 en
    Railway (que inyecta RAILWAY_ENVIRONMENT_NAME en todos los servicios: su proxy pisa X-Real-IP
    con la IP real) y 0 en cualquier otro lado (la IP de la conexión).
    """
    valor = (entorno.get("NUM_PROXIES") or "").strip()
    if valor:
        return int(valor)
    return 1 if entorno.get("RAILWAY_ENVIRONMENT_NAME") else 0


SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("Falta SECRET_KEY. Copiá el archivo .env.example con el nombre .env")

DEBUG = os.getenv("DEBUG", "False").lower() in ("1", "true", "si", "sí")

# 10.0.2.2 es tu PC vista desde el emulador de Android (para la app de React Native).
ALLOWED_HOSTS = leer_lista("ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2")


# --- Aplicaciones -------------------------------------------------------------

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "drf_spectacular_sidecar",
]

# Tus apps. andamio agrega acá cada recurso que generes.
LOCAL_APPS = [
    # --- andamio:apps (no borrar esta línea) ---
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # tiene que ir antes de CommonMiddleware
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Base de datos ------------------------------------------------------------
# Por defecto usa SQLite (el archivo db.sqlite3). Para usar otra base, definí
# DATABASE_URL en el .env, por ejemplo: postgres://usuario:clave@localhost:5432/mi_base

DATABASES = {
    "default": dj_database_url.config(
        default="sqlite:///" + (BASE_DIR / "db.sqlite3").as_posix(),
        conn_max_age=600,
    )
}


# --- Contraseñas, idioma y zona horaria ---------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-ar"
TIME_ZONE = "America/Argentina/Salta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- API REST (Django REST Framework) ------------------------------------------

REST_FRAMEWORK = {
    # Toda la API pide login por defecto. Lo que es público lo dice en su vista:
    # permission_classes = [AllowAny] (los recursos generados sin --protegido, el registro
    # y el token). Así, si te olvidás de algo, queda cerrado y no abierto.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    # Filtros (?campo=valor), búsqueda (?search=texto) y orden (?ordering=campo).
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    # Las listas vienen por páginas: {"count": 57, "next": "...", "previous": null, "results": [...]}.
    # De a 20 (?page=2 para la siguiente); con ?page_size=50 se piden más, hasta 100.
    "DEFAULT_PAGINATION_CLASS": "config.paginacion.Paginacion",
    # Los decimales (precios, montos) viajan como texto ("10.50"), que es lo que hace DRF:
    # así no se pierden centavos (un número como 10.5 se puede redondear mal en JavaScript).
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Cuántos proxies hay delante de la API (Railway, nginx, o el Next.js con login, que
    # reenvía los pedidos): sirve para saber la IP real de quien pide (límite del registro).
    # 0 = la API recibe los pedidos directo. Sin NUM_PROXIES en el .env: 1 en Railway y 0 en tu PC
    # (num_proxies, arriba). No lo subas si no hay proxy: se podría falsear la IP.
    "NUM_PROXIES": num_proxies(),
}

# Documentación interactiva de la API: http://127.0.0.1:8000/api/docs/
SPECTACULAR_SETTINGS = {
    "TITLE": "API de @@proyectoTitulo@@",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
}


# --- Seguridad en el servidor (con DEBUG=False) ------------------------------------
# En tu PC (DEBUG=True) no cambia nada. Publicado (DEBUG=False), todo va por https:
# python manage.py check --deploy no avisa por HSTS, redirección ni cookies.

if not DEBUG:
    # Railway (y casi todo proxy) recibe el https y le pasa el pedido a Django por http,
    # avisando en X-Forwarded-Proto. Sin esto, Django creería que todo llega por http.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Lo que llegue por http se redirige a https. Para probar con DEBUG=False en tu PC
    # (sin https), poné SECURE_SSL_REDIRECT=False en el .env.
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() in ("1", "true", "si", "sí")
    # Rutas que responden también por http (sin redirigir), como un health check que el
    # proxy pide por dentro: SECURE_REDIRECT_EXEMPT = [r"^salud/$"]
    SECURE_REDIRECT_EXEMPT = []
    # HSTS: el navegador recuerda que este sitio va siempre por https (un año). Sin
    # subdominios: no obliga a https a otros sitios del mismo dominio.
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    # Las cookies de sesión y de CSRF viajan solo por https.
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# --- CORS: qué páginas web pueden usar la API ------------------------------------
# 5173 es el puerto de Vite (React), 3000 el de Next.js y 8081 el de Expo en el navegador.
# Las apps de celular no usan CORS, así que no hace falta agregarlas.

CORS_ALLOWED_ORIGINS = leer_lista(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:8081",
)
