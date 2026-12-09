from rest_framework import generics, permissions
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework_simplejwt.views import TokenObtainPairView

from .limites import LimitePorIP, LoginPorCuenta, LoginPorIP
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


class LoginView(TokenObtainPairView):
    """POST /api/token/ con {"username", "password"} devuelve {"access", "refresh"}.

    Con límites a los intentos fallidos (para que no se puedan probar contraseñas de a miles):
    5 por minuto desde una IP y 20 por hora a una misma cuenta. Pasado el límite, 429 hasta
    que se libere (también con la contraseña correcta). Para cambiarlos, en config/settings.py:
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {"login": "10/min", "login_cuenta": "30/hour"}
    """

    throttle_classes = [LoginPorIP, LoginPorCuenta]

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except AuthenticationFailed:
            # Usuario o contraseña incorrectos: cuenta para los dos límites.
            for limite in self.get_throttles():
                limite.registrar_fallo(request, self)
            raise

    def throttled(self, request, wait):
        raise Throttled(wait, detail="Demasiados intentos de ingreso. Esperá unos minutos y probá de nuevo.")


class YoView(generics.RetrieveAPIView):
    """GET /api/yo/ devuelve el usuario dueño del token (sin token: 401)."""

    serializer_class = UsuarioSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
