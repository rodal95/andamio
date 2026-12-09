"""Límites por IP (throttles) para la API: la base para cualquier límite que cuente por IP.

Para sumar otro límite, heredá de LimitePorIP y poné su scope y su valor por defecto:

    class ContactoPorIP(LimitePorIP):
        scope = "contacto"
        POR_DEFECTO = "5/hour"

Los pedidos se cuentan en la caché de Django (CACHES; por defecto, en la memoria del
proceso). Con varias réplicas o varios procesos (gunicorn --workers 3), cada uno cuenta
por su lado: para un límite común, usá una caché compartida (Redis o la base de datos).
"""

import hashlib
import ipaddress

from rest_framework.settings import api_settings
from rest_framework.throttling import SimpleRateThrottle


def ip_real(request) -> str | None:
    """La IP de quien pide, una que no se pueda inventar.

    - Sin proxies delante (NUM_PROXIES=0, en tu PC): la de la conexión (REMOTE_ADDR). Los
      encabezados X-Real-IP y X-Forwarded-For no se miran: los puede mandar cualquiera.
    - Con un proxy delante (NUM_PROXIES=1, en Railway): X-Real-IP, que el proxy de Railway pisa
      con la IP real. Si falta o no es una IP, la de la conexión.
    - X-Forwarded-For nunca: Railway lo reenvía tal como lo manda quien pide, así que
      cualquier valor (también el último) se puede inventar.
    """
    if api_settings.NUM_PROXIES:
        cabecera = request.META.get("HTTP_X_REAL_IP", "").strip()
        try:
            return str(ipaddress.ip_address(cabecera))
        except ValueError:
            pass
    return request.META.get("REMOTE_ADDR")


class LimitePorIP(SimpleRateThrottle):
    """Cuenta los pedidos por IP real (ip_real). El límite se cambia en config/settings.py:
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {"<scope>": "20/hour"}"""

    POR_DEFECTO = "10/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.POR_DEFECTO

    def get_ident(self, request):
        return ip_real(request)

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class LimiteDeFallos(LimitePorIP):
    """Como LimitePorIP, pero cuenta solo los intentos que fallan (registrar_fallo).

    Así, muchas personas que entran bien desde la misma red (un aula, una oficina: todas
    con la misma IP pública) no se bloquean entre sí; quien prueba contraseñas, sí.
    """

    def throttle_success(self):
        return True  # dejar pasar sin anotar: se anota después, solo si falla

    def registrar_fallo(self, request, view):
        clave = self.get_cache_key(request, view)
        if clave is None:
            return
        ahora = self.timer()
        historial = [momento for momento in self.cache.get(clave, []) if momento > ahora - self.duration]
        historial.insert(0, ahora)
        self.cache.set(clave, historial, self.duration)


class LoginPorIP(LimiteDeFallos):
    """Intentos de ingreso fallidos desde una misma IP: 5 por minuto."""

    scope = "login"
    POR_DEFECTO = "5/min"


class LoginPorCuenta(LimiteDeFallos):
    """Intentos de ingreso fallidos a una misma cuenta, desde cualquier IP: 20 por hora.

    Frena a quien prueba contraseñas de una cuenta cambiando de IP. Mientras dura, tampoco
    puede entrar el dueño de la cuenta: por eso el límite es más alto que el de la IP.
    """

    scope = "login_cuenta"
    POR_DEFECTO = "20/hour"

    def get_cache_key(self, request, view):
        usuario = request.data.get("username") if hasattr(request.data, "get") else None
        if not isinstance(usuario, str) or not usuario.strip():
            return None  # sin usuario, el login responde 400: no hay cuenta que cuidar
        # El nombre va con hash: la clave de la caché no guarda nombres de usuario.
        ident = hashlib.sha256(usuario.strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}
