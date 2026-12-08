# Estado de andamio

Última actualización: 2026-12-07.

## Versión

- Publicada: **v1.6.0** (2026-11-22), con su `.whl` y `andamio.pyz` en Releases.
- En `main`, sin publicar: lo que figura en «Sin publicar» del [CHANGELOG](../CHANGELOG.md) (PR #9).

## Hecho (2026-12-07, PR #9)

- Django: los decimales viajan como texto (`"10.50"`), la API pide login por defecto y las listas vienen por páginas.
- Django: límite de registros por IP real; detrás de Railway la IP sale de `X-Real-IP` (`NUM_PROXIES=1`).
- Next.js: el login es un BFF con el token en una cookie httpOnly; la lista del `crud` busca, pagina y explica cuando
  está vacía.
- Tests: CI en verde con la versión nueva de FastAPI (aviso de opentelemetry) y con decimales como texto.

## Hecho (2026-12-08, rama docs/ficha)

- Ficha del sistema: lógica de negocio (`docs/negocio.md`), arquitectura (`docs/arquitectura.md`) y diseño
  (`docs/diseno/`), escritos desde el código. Solo documentación: no cambia la herramienta.

## Pruebas

- `pytest` (rápidas): 920 pasan, 176 salteadas (las que necesitan Node, npm u otro sistema operativo).
- `pytest --lento` (crea proyectos reales, instala y compila): React, React Native, FastAPI, Next.js y web en verde.
- CI (`.github/workflows/ci.yml`): Ubuntu y Windows con Python 3.10 y 3.13, más los proyectos generados.

## Pendientes

| Qué | Quién |
|---|---|
| Probar en Railway que el límite de registros toma la IP real cuando el Next.js con login le pide a la API por la dirección pública (hoy se recomienda la red privada) | IA, con un proyecto generado desplegado |
| Publicar la próxima versión (v1.7.0) con lo de «Sin publicar» | Rodrigo decide cuándo |
