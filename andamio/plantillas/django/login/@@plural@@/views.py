from rest_framework import generics, permissions
from rest_framework.exceptions import Throttled

from .limites import LimitePorIP
from .serializers import RegistroSerializer, UsuarioSerializer


class RegistroPorIP(LimitePorIP):
    """Cuántas cuentas se pueden crear desde una misma IP: 10 por hora.

    Frena a un programa que crea cuentas de a miles. Para cambiar el límite, en
    config/settings.py: REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {"registro": "20/hour"}
    """

    scope = "registro"
    POR_DEFECTO = "10/hour"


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
