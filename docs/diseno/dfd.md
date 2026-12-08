# Diagrama de flujo de datos (DFD)

andamio es una herramienta de línea de comandos: los «almacenes» son el catálogo y las plantillas que trae el
paquete, y los archivos que escribe en el proyecto del alumno. Convención: entidades externas `[ ]`, procesos
`( )`, almacenes `[( )]`, flechas con el nombre del dato.

## Nivel 0 (contexto)

```mermaid
flowchart LR
  alumno["Alumno"]
  docente["Docente"]
  herramientas["Herramientas del proyecto: manage.py, npx prisma, reflex"]
  base["Servidor de base de datos"]
  windows["Registro de Windows"]
  github["GitHub Actions y Releases"]
  sistema(("0 andamio"))
  alumno -->|"comando, nombre, campos, opciones, respuestas del menú"| sistema
  sistema -->|"archivos generados, resumen, mapa de lectura, pasos, errores con sugerencia"| alumno
  docente -->|"plantillas modificadas, piezas y stacks nuevos"| sistema
  sistema -->|"plantillas exportadas con LEEME"| docente
  sistema -->|"makemigrations, migrate, prisma migrate, reflex db"| herramientas
  herramientas -->|"código de salida"| sistema
  sistema -->|"prueba de puerto TCP"| base
  base -->|"responde o no"| sistema
  sistema -->|"PATH del usuario"| windows
  windows -->|"PATH actual"| sistema
  github -->|".whl, andamio.pyz, .zip"| alumno
```

## Nivel 1

```mermaid
flowchart TB
  alumno["Alumno o docente"]
  herramientas["manage.py, npx prisma, reflex"]
  windows["Registro de Windows"]
  base["Servidor de base de datos"]
  p1("1.0 Interpretar el comando o el menú")
  p2("2.0 Detectar el proyecto")
  p3("3.0 Validar nombre, campos y opciones")
  p4("4.0 Armar el plan de cambios")
  p5("5.0 Validar y aplicar el plan")
  p6("6.0 Acciones posteriores y guía")
  p7("7.0 Revisar el proyecto: info, mapa, pendientes, init")
  p8("8.0 Exportar plantillas")
  p9("9.0 Conectar la base de datos")
  p10("10.0 Configurar el PATH")
  d1[("D1 Catálogo de stacks y piezas")]
  d2[("D2 Plantillas incorporadas")]
  d3[("D3 Plantillas propias")]
  d4[("D4 andamio.json")]
  d5[("D5 Historial")]
  d6[("D6 Código del proyecto")]
  d7[("D7 .env y docker-compose.yml")]
  alumno -->|"argumentos o respuestas"| p1
  p1 -->|"comando y carpeta actual"| p2
  d4 -->|"stack configurado"| p2
  d1 -->|"señales de cada stack"| p2
  d6 -->|"archivos señal"| p2
  p2 -->|"stack y raíz"| p3
  d1 -->|"pieza, tipos, opciones"| p3
  p3 -->|"solicitud"| p4
  d3 -->|"plantilla propia"| p4
  d2 -->|"plantilla incorporada"| p4
  d4 -->|"conexiones y guía"| p4
  d5 -->|"campos y plural de la pieza relacionada"| p4
  d6 -->|"archivos con marcadores"| p4
  p4 -->|"plan"| p5
  p5 -->|"archivos nuevos y modificados"| d6
  p5 -->|"línea de historial"| d5
  p5 -->|"resumen y líneas para pegar a mano"| alumno
  p5 -->|"solicitud aplicada"| p6
  p6 -->|"migraciones"| herramientas
  p6 -->|"andamio-guia.html"| d6
  p6 -->|"mapa de lectura, TODO(logica), pasos"| alumno
  p2 -->|"stack y raíz"| p7
  d5 -->|"piezas generadas"| p7
  d6 -->|"archivos, conexiones, TODO(logica)"| p7
  p7 -->|"andamio.json nuevo"| d4
  p7 -->|"estado de cada pieza"| alumno
  p2 -->|"stack y raíz"| p8
  d2 -->|"plantillas"| p8
  p8 -->|"copias con LEEME"| d3
  p2 -->|"stack y raíz"| p9
  p9 -->|"URL de conexión, driver, compose"| d7
  p9 -->|"prueba de puerto"| base
  p9 -->|"URL sin contraseña y pasos"| alumno
  p1 -->|"configurar"| p10
  p10 -->|"carpeta de andamio"| windows
```

## Almacenes de datos

| Almacén | Qué guarda | Tablas | Lo escriben | Lo leen |
|---|---|---|---|---|
| D1 Catálogo de stacks y piezas | Los 12 tipos de proyecto, sus piezas, tipos de campo y puntos de conexión (código de `andamio/stacks/`) | Stack, Pieza, Insercion | El docente (al programar) | 1.0, 2.0, 3.0, 4.0, 7.0 |
| D2 Plantillas incorporadas | `andamio/plantillas/` y `andamio/estilos/` del paquete | ArchivoPlantilla | El docente (al programar) | 4.0, 8.0 |
| D3 Plantillas propias | `.andamio/plantillas/<stack>/<pieza>/` en el proyecto | ArchivoPlantilla | 8.0 y el docente o alumno a mano | 4.0 |
| D4 andamio.json | Configuración del proyecto | Ajustes | 5.0 (`crear --sin-guia`), 7.0 (`init`), a mano | 2.0, 4.0, 7.0 |
| D5 Historial | `.andamio/historial.jsonl`, una línea por pieza | Entrada | 5.0 | 4.0 (relaciones `:fk`, campos de servicios), 7.0 (`mapa`) |
| D6 Código del proyecto | Archivos generados, marcadores `andamio:<clave>`, `TODO(logica)`, `andamio-guia.html` | — (archivos; en memoria: Plan) | 5.0, 6.0 | 2.0, 4.0, 7.0 |
| D7 .env y docker-compose.yml | Conexión a la base, ejemplo sin datos, driver, compose y archivos de Prisma | Conexion, Backend, Motor | 9.0 | 9.0, y el proyecto generado al correr |
