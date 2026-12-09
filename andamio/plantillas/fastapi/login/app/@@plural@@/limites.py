# guía: Los límites de intentos: cuántas cuentas se crean y cuántas contraseñas se prueban desde una IP.
"""Límites de intentos para el registro y el login, contados en la memoria del proceso.

- Registro: 10 cuentas por hora desde una misma IP (frena a un programa que crea miles).
- Login: 5 intentos fallidos por minuto desde una IP y 20 por hora a una misma cuenta (frena
  a quien prueba contraseñas). Entrar bien no cuenta: muchas personas desde la misma red
  (un aula, una oficina) no se bloquean entre sí.
Pasado un límite, la API responde 429 con un mensaje y Retry-After (cuántos segundos esperar).

Se cuentan en la memoria: con varias réplicas o varios procesos (uvicorn --workers 3), cada
uno cuenta por su lado y al reiniciar se borra. Para un límite común, guardalos en un almacén
compartido (Redis o la base de datos).
"""

import hashlib
import ipaddress
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

from app import config


def ip_real(request: Request) -> str:
    """La IP de quien pide, una que no se pueda inventar.

    - Sin proxies delante (NUM_PROXIES=0, en tu PC): la de la conexión. Los encabezados no se
      miran: los puede mandar cualquiera.
    - Con un proxy delante (NUM_PROXIES=1, en Railway): X-Real-IP, que el proxy de Railway pisa
      con la IP real. Si falta o no es una IP, la de la conexión.
    - X-Forwarded-For nunca: Railway lo reenvía tal como lo manda quien pide (se puede inventar).
    """
    if config.NUM_PROXIES:
        try:
            return str(ipaddress.ip_address(request.headers.get("x-real-ip", "").strip()))
        except ValueError:
            pass
    return request.client.host if request.client else "desconocida"


def clave_de_cuenta(username: str) -> str:
    """La cuenta, sin mayúsculas y con hash (en la memoria no quedan nombres de usuario)."""
    return hashlib.sha256(username.strip().lower().encode()).hexdigest()


class Limite:
    """Hasta `cantidad` intentos cada `segundos`, por clave (una IP o una cuenta)."""

    def __init__(self, cantidad: int, segundos: int):
        self.cantidad = cantidad
        self.segundos = segundos
        self._intentos: dict[str, deque[float]] = {}
        self._candado = threading.Lock()  # FastAPI atiende varios pedidos a la vez

    def _vigentes(self, clave: str, ahora: float) -> deque[float]:
        intentos = self._intentos.get(clave, deque())
        while intentos and intentos[0] <= ahora - self.segundos:
            intentos.popleft()
        return intentos

    def espera(self, clave: str) -> int:
        """0 si puede seguir; si no, cuántos segundos faltan para que se libere un intento."""
        with self._candado:
            ahora = time.monotonic()
            intentos = self._vigentes(clave, ahora)
            if len(intentos) < self.cantidad:
                return 0
            return max(1, int(intentos[0] + self.segundos - ahora) + 1)

    def anotar(self, clave: str) -> None:
        with self._candado:
            ahora = time.monotonic()
            if len(self._intentos) > 10_000:  # que la memoria no crezca sin fin
                self._intentos = {c: i for c, i in self._intentos.items() if self._vigentes(c, ahora)}
            intentos = self._vigentes(clave, ahora)
            intentos.append(ahora)
            self._intentos[clave] = intentos

    def reiniciar(self) -> None:
        """Borra lo contado (lo usan los tests)."""
        with self._candado:
            self._intentos.clear()


REGISTRO_POR_IP = Limite(10, 60 * 60)
LOGIN_POR_IP = Limite(5, 60)
LOGIN_POR_CUENTA = Limite(20, 60 * 60)


def frenar(limites: list[tuple[Limite, str]], mensaje: str) -> None:
    """429 si alguno de los límites (con su clave) ya se alcanzó."""
    espera = max(limite.espera(clave) for limite, clave in limites)
    if espera:
        raise HTTPException(429, mensaje, {"Retry-After": str(espera)})


def reiniciar_todos() -> None:
    for limite in (REGISTRO_POR_IP, LOGIN_POR_IP, LOGIN_POR_CUENTA):
        limite.reiniciar()
