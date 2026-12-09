# Decisiones

La más nueva arriba. Cada una: qué se decidió, por qué y qué se descartó.

## D6 — Límites de intentos en memoria, contando solo los fallidos; Django publicado va por https (2026-12-08)

El login de las APIs generadas (Django, FastAPI, Express y Next.js full stack) cuenta los intentos **fallidos**: 5 por
minuto por IP y 20 por hora por cuenta; el registro, 10 por hora por IP (todos los pedidos). Contar solo los fallidos evita
que un aula entera detrás de la misma IP pública se bloquee al entrar. Los contadores viven en la memoria del proceso (en
Django, en su caché): alcanzan para una réplica; con varias, hace falta un almacén compartido y se documenta así. La IP sigue
D4; sin `X-Real-IP` válida, la de la conexión (Next.js no la expone: sin proxy, todos los pedidos cuentan juntos).
Django con `DEBUG=False` activa `SECURE_PROXY_SSL_HEADER`, la redirección a https, HSTS sin subdominios y cookies `Secure`;
el Next.js que reenvía a la API le pasa `X-Forwarded-Proto: https` para que la red privada de Railway no caiga en la
redirección. **Descartado:** slowapi y express-rate-limit (una dependencia más para lo que resuelven 60 líneas sin
dependencias, y no distinguen intentos fallidos sin configuración extra); el fallback de DRF a `X-Forwarded-For`.

## D5 — Los tests ignoran solo el aviso de opentelemetry, sin fijar versiones (2026-12-07)

FastAPI 0.16x importa `opentelemetry._logs`, que opentelemetry 1.46 marcó como deprecado. Nuestro test corre los tests
generados con `-W error`, así que fallaba. Se ignora ese aviso por su texto exacto; cualquier otro sigue siendo error.
**Descartado:** fijar fastapi u opentelemetry en la plantilla, porque dejaría a los proyectos de los alumnos atados a
versiones viejas por un aviso que no es de su código.

## D4 — La IP real detrás de Railway sale de `X-Real-IP` (2026-12-07)

El proxy de Railway pisa `X-Real-IP` con la IP real y reenvía `X-Forwarded-For` tal como lo manda el cliente, así que
este último se puede falsificar entero. Con `NUM_PROXIES=1` el límite de registros usa `X-Real-IP`; con 0 (en la PC),
la IP de la conexión. **Descartado:** el último valor de `X-Forwarded-For`, que en Railway también lo pone el cliente.

## D3 — El login de Next.js es un BFF con cookie httpOnly (2026-12-07)

El token JWT queda en una cookie httpOnly que el navegador no puede leer, y Next.js le habla a la API. **Descartado:**
guardar el token en `localStorage`, que cualquier script de la página puede leer.

## D2 — La API de Django pide login por defecto y las listas vienen por páginas (2026-12-07)

Lo seguro y lo que escala es lo que viene hecho; abrir un recurso es una decisión explícita. Los clientes generados
(React, React Native, Next.js) aceptan la lista por páginas (`{results}`) y la lista entera.

## D1 — Los decimales viajan como texto (2026-12-07)

Django REST Framework serializa `DecimalField` como texto (`"10.50"`) para no perder precisión. Los tipos de los
clientes son `number | string` y se convierten con `Number(...)` para mostrar.
