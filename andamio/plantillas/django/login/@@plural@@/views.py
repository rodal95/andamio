from rest_framework import generics, permissions
from rest_framework.exceptions import Throttled
from rest_framework.settings import api_settings
from rest_framework.throttling import SimpleRateThrottle

from .serializers import RegistroSerializer, UsuarioSerializer


class RegistroPorIP(SimpleRateThrottle):
    """Cuántas cuentas se pueden crear desde una misma IP: 10 por hora.

    Frena a un programa que crea cuentas de a miles. Para cambiar el límite, en
    config/settings.py: REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {"registro": "20/hour"}
    """

    scope = "registro"
    POR_DEFECTO = "10/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.POR_DEFECTO

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}

    def get_ident(self, request):
        # La IP real: la de quien se conecta (REMOTE_ADDR). Solo se cree en X-Forwarded-For si
        # config/settings.py dice cuántos proxies hay delante (NUM_PROXIES); si no, cualquiera
        # mandaría una IP inventada en cada pedido y el límite no serviría.
        if not api_settings.NUM_PROXIES:
            return request.META.get("REMOTE_ADDR")
        return super().get_ident(request)


class RegistroView(generics.CreateAPIView):
    """POST /api/registro/ crea un usuario: {"username", "email", "password"}."""

    serializer_class = RegistroSerializer
    # Público: para crear la cuenta todavía no hay login.
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegistroPorIP]

    def throttled(self, request, wait):
        # 429 con un mensaje en español (y en "Retry-After", cuántos segundos esperar).
        raise Throttled(wait, detail="Se crearon demasiadas cuentas desde tu conexión. Probá de nuevo más tarde.")


class YoView(generics.RetrieveAPIView):
    """GET /api/yo/ devuelve el usuario dueño del token (sin token: 401)."""

    serializer_class = UsuarioSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
