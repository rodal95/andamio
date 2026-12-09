# Diagramas de estados

andamio no tiene modelos con un campo de estado persistido (no hay base de datos). Los únicos ciclos de vida
con estados reales en el código son el del plan de cambios (en memoria) y el de una pieza según `andamio mapa`.

## Plan de cambios (`andamio/nucleo/plan.py:Plan`)

```mermaid
stateDiagram-v2
  [*] --> armando : Plan(raiz)
  armando --> armando : crear, insertar, modificar
  armando --> con_conflictos : un archivo ya existe
  armando --> validado : validar sin conflictos
  con_conflictos --> [*] : AndamioError, no se escribe nada
  validado --> simulado : --simular
  validado --> cancelado : el alumno responde que no en el menú
  validado --> aplicando : aplicar
  simulado --> [*]
  cancelado --> [*]
  aplicando --> aplicado : todo escrito
  aplicando --> deshecho : error de escritura, archivo cambiado o Ctrl+C
  aplicado --> [*]
  deshecho --> [*]
```

Transiciones: `armando → con_conflictos` en `Plan.crear` / `Plan.exigir_inexistente`; `validado → simulado` y
`validado → cancelado` en `acciones._cerrar`; `aplicando → deshecho` en `Plan.aplicar` → `Plan._deshacer`.

## Pieza según `andamio mapa` (`andamio/inspeccion.py:EstadoPieza`)

```mermaid
stateDiagram-v2
  [*] --> ok : generada, con todos sus archivos y conexiones
  ok --> revisar : falta un archivo o una conexión
  revisar --> ok : se vuelve a generar o se pega la conexión
  [*] --> error : la pieza ya no existe en el stack o no se puede recalcular
  error --> [*]
```

`ok` es `EstadoPieza.completa`; `revisar` es «falta …» o «sin conectar: …»; `error` es `EstadoPieza.error`
(calculado en `revisar_entrada`). El estado no se guarda: se recalcula en cada `mapa`.
