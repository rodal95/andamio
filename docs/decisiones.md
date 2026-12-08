# Decisiones

La más nueva arriba. Cada una: qué se decidió, por qué y qué se descartó.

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
