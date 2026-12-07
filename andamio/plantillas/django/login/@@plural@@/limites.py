"""Límites por IP (throttles) para la API: la base para cualquier límite que cuente por IP.

Para sumar otro límite, heredá de LimitePorIP y poné su scope y su valor por defecto:

    class ContactoPorIP(LimitePorIP):
        scope = "contacto"
        POR_DEFECTO = "5/hour"
"""

import ipaddress

from rest_framework.settings import api_settings
from rest_framework.throttling import BaseThrottle, SimpleRateThrottle


def ip_real(request) -> str | None:
    """La IP de quien pide, una que no se pueda inventar.

    - Sin proxies delante (NUM_PROXIES=0, en tu PC): la de la conexión (REMOTE_ADDR). Los
      encabezados X-Real-IP y X-Forwarded-For no se miran: los puede mandar cualquiera.
    - Con un proxy delante (NUM_PROXIES=1, en Railway): X-Real-IP, que el proxy de Railway pisa
      con la IP real. X-Forwarded-For no sirve: Railway lo reenvía tal como lo manda quien pide,
      así que cualquier valor se puede inventar. Si X-Real-IP falta o no es una IP, se usa la
      forma de Django REST framework (X-Forwarded-For según NUM_PROXIES, o REMOTE_ADDR).
    """
    if not api_settings.NUM_PROXIES:
        return request.META.get("REMOTE_ADDR")
    cabecera = request.META.get("HTTP_X_REAL_IP", "").strip()
    try:
        return str(ipaddress.ip_address(cabecera))
    except ValueError:
        return BaseThrottle().get_ident(request)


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
