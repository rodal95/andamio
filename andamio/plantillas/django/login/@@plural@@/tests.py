"""Tests del login con JWT. Ejecutalos con: python manage.py test @@plural@@"""

from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APIRequestFactory, APITestCase

from .limites import ip_real

USUARIO = {"username": "ana", "email": "ana@ejemplo.com", "password": "una-clave-larga-123"}


class LoginTest(APITestCase):
    def setUp(self):
        # El límite de registros se cuenta en la caché: cada test empieza de cero.
        cache.clear()
        # Sin proxy delante, aunque los tests se corran en Railway (ahí NUM_PROXIES vale 1).
        sin_proxy = self.settings(REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 0})
        sin_proxy.enable()
        self.addCleanup(sin_proxy.disable)

    def test_registro(self):
        respuesta = self.client.post("/api/registro/", USUARIO, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED, respuesta.json())
        self.assertNotIn("password", respuesta.json())
        # La contraseña se guarda encriptada, no como texto.
        self.assertTrue(get_user_model().objects.get(username="ana").check_password(USUARIO["password"]))

    def test_registro_rechaza_una_clave_debil(self):
        respuesta = self.client.post("/api/registro/", {**USUARIO, "password": "123"}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", respuesta.json())

    def test_login_devuelve_los_tokens(self):
        get_user_model().objects.create_user(**USUARIO)
        respuesta = self.client.post("/api/token/", {"username": "ana", "password": USUARIO["password"]}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn("access", respuesta.json())
        self.assertIn("refresh", respuesta.json())

    def test_login_con_clave_incorrecta(self):
        get_user_model().objects.create_user(**USUARIO)
        respuesta = self.client.post("/api/token/", {"username": "ana", "password": "otra"}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_yo_con_y_sin_token(self):
        get_user_model().objects.create_user(**USUARIO)
        self.assertEqual(self.client.get("/api/yo/").status_code, status.HTTP_401_UNAUTHORIZED)
        tokens = self.client.post("/api/token/", {"username": "ana", "password": USUARIO["password"]}, format="json").json()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        respuesta = self.client.get("/api/yo/")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.json()["username"], "ana")

    def test_refresh_da_un_token_nuevo(self):
        get_user_model().objects.create_user(**USUARIO)
        tokens = self.client.post("/api/token/", {"username": "ana", "password": USUARIO["password"]}, format="json").json()
        respuesta = self.client.post("/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn("access", respuesta.json())

    def test_registro_tiene_un_limite_por_ip(self):
        for numero in range(10):
            datos = {**USUARIO, "username": f"ana{numero}"}
            self.assertEqual(self.client.post("/api/registro/", datos, format="json").status_code, status.HTTP_201_CREATED)
        respuesta = self.client.post("/api/registro/", {**USUARIO, "username": "otra"}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("demasiadas cuentas", respuesta.json()["detail"])
        # Otra IP (REMOTE_ADDR) sí puede; inventar X-Forwarded-For no sirve para saltear el límite.
        otra_ip = self.client.post("/api/registro/", {**USUARIO, "username": "beto"}, format="json", REMOTE_ADDR="10.0.0.9")
        self.assertEqual(otra_ip.status_code, status.HTTP_201_CREATED)
        falsa = self.client.post("/api/registro/", {**USUARIO, "username": "caro"}, format="json", HTTP_X_FORWARDED_FOR="1.2.3.4")
        self.assertEqual(falsa.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        # Sin proxies delante (NUM_PROXIES=0), X-Real-IP tampoco cuenta: la puede mandar cualquiera.
        falsa = self.client.post("/api/registro/", {**USUARIO, "username": "dani"}, format="json", HTTP_X_REAL_IP="1.2.3.4")
        self.assertEqual(falsa.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def _con_proxy(self):
        # Como en Railway: un proxy delante (NUM_PROXIES=1).
        return self.settings(REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 1})

    def test_registro_detras_de_railway_cuenta_por_x_real_ip(self):
        # El proxy de Railway reenvía X-Forwarded-For tal como lo manda quien pide (se puede
        # inventar uno distinto en cada pedido) y pisa X-Real-IP con la IP real.
        with self._con_proxy():
            for numero in range(10):
                respuesta = self.client.post(
                    "/api/registro/", {**USUARIO, "username": f"ana{numero}"}, format="json",
                    HTTP_X_FORWARDED_FOR=f"5.5.5.{numero}", HTTP_X_REAL_IP="200.1.1.1",
                )
                self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
            falsa = self.client.post(
                "/api/registro/", {**USUARIO, "username": "otra"}, format="json",
                HTTP_X_FORWARDED_FOR="5.5.5.99", HTTP_X_REAL_IP="200.1.1.1",
            )
            self.assertEqual(falsa.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            # Otra IP real sí puede.
            otra = self.client.post("/api/registro/", {**USUARIO, "username": "beto"}, format="json", HTTP_X_REAL_IP="200.1.1.2")
            self.assertEqual(otra.status_code, status.HTTP_201_CREATED)

    def test_ip_real_con_x_real_ip_invalida_usa_la_de_la_conexion(self):
        pedido = APIRequestFactory().get("/", HTTP_X_REAL_IP="no-es-una-ip", HTTP_X_FORWARDED_FOR="7.7.7.7", REMOTE_ADDR="10.0.0.1")
        with self._con_proxy():
            # X-Forwarded-For nunca: se puede inventar entero.
            self.assertEqual(ip_real(pedido), "10.0.0.1")
            sin_nada = APIRequestFactory().get("/", REMOTE_ADDR="10.0.0.1")
            self.assertEqual(ip_real(sin_nada), "10.0.0.1")
            valida = APIRequestFactory().get("/", HTTP_X_REAL_IP=" 200.1.1.1 ", HTTP_X_FORWARDED_FOR="7.7.7.7")
            self.assertEqual(ip_real(valida), "200.1.1.1")
        # Sin proxies, ni X-Real-IP ni X-Forwarded-For: la de la conexión.
        self.assertEqual(ip_real(pedido), "10.0.0.1")

    def _ingresar(self, password="otra", username="ana", **encabezados):
        return self.client.post("/api/token/", {"username": username, "password": password}, format="json", **encabezados)

    def test_login_tiene_un_limite_de_intentos_por_ip(self):
        get_user_model().objects.create_user(**USUARIO)
        # Entrar bien no cuenta: muchas personas desde la misma red (un aula) no se bloquean.
        for _ in range(6):
            self.assertEqual(self._ingresar(USUARIO["password"]).status_code, status.HTTP_200_OK)
        for _ in range(5):
            self.assertEqual(self._ingresar().status_code, status.HTTP_401_UNAUTHORIZED)
        respuesta = self._ingresar()
        self.assertEqual(respuesta.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("Demasiados intentos", respuesta.json()["detail"])
        self.assertIn("Retry-After", respuesta.headers)
        # Bloqueado, ni con la contraseña correcta; inventar X-Forwarded-For o X-Real-IP no sirve.
        self.assertEqual(self._ingresar(USUARIO["password"]).status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(self._ingresar(HTTP_X_FORWARDED_FOR="1.2.3.4").status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(self._ingresar(HTTP_X_REAL_IP="1.2.3.4").status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        # Desde otra IP (la de la conexión), sí.
        self.assertEqual(self._ingresar(USUARIO["password"], REMOTE_ADDR="10.0.0.9").status_code, status.HTTP_200_OK)

    def test_login_detras_de_railway_cuenta_por_x_real_ip(self):
        with self._con_proxy():
            for numero in range(5):
                respuesta = self._ingresar(HTTP_X_FORWARDED_FOR=f"5.5.5.{numero}", HTTP_X_REAL_IP="200.1.1.1")
                self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)
            falsa = self._ingresar(HTTP_X_FORWARDED_FOR="5.5.5.99", HTTP_X_REAL_IP="200.1.1.1")
            self.assertEqual(falsa.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            # Otra IP real cuenta aparte.
            otra = self._ingresar(HTTP_X_REAL_IP="200.1.1.2")
            self.assertEqual(otra.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_tiene_un_limite_de_intentos_por_cuenta(self):
        get_user_model().objects.create_user(**USUARIO)
        with self._con_proxy():
            # Cada intento desde otra IP: el límite por IP no alcanza, el de la cuenta sí.
            for numero in range(20):
                respuesta = self._ingresar(HTTP_X_REAL_IP=f"200.1.2.{numero}")
                self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)
            bloqueada = self._ingresar(USUARIO["password"], username="ANA", HTTP_X_REAL_IP="200.1.3.1")
            self.assertEqual(bloqueada.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            # Otra cuenta, desde una IP nueva, sí puede.
            get_user_model().objects.create_user("beto", password=USUARIO["password"])
            otra = self._ingresar(USUARIO["password"], username="beto", HTTP_X_REAL_IP="200.1.3.2")
            self.assertEqual(otra.status_code, status.HTTP_200_OK)
