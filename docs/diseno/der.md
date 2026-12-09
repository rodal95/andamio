# Modelo de datos (DER)

andamio no tiene base de datos: es una herramienta de línea de comandos. Este DER describe sus **estructuras de
datos principales** (dataclasses de Python y los archivos que persisten en el proyecto del alumno), escrito a mano
desde el código. Cuando cambien las dataclasses de `andamio/stacks/base.py`, `andamio/nucleo/` o
`andamio/base_datos.py`, actualizalo.

## Catálogo: stacks, piezas y plantillas (`andamio/stacks/base.py`)

Se declara en código (un módulo por stack en `andamio/stacks/`) y se lee de `andamio/plantillas/`.

```mermaid
erDiagram
  STACK {
    str clave PK
    str titulo
    str senal
    callable detectar
    dict tipos
    str ejemplo_proyecto
    dict variantes
    str extiende FK
  }
  PIEZA {
    str clave PK
    str stack FK
    str titulo
    str descripcion
    str ejemplo
    str nombre_defecto
    bool usa_campos
    bool define_campos
    bool usa_existente
    bool usa_plural
    frozenset opciones
    tuple existe_si
    tuple lectura
  }
  INSERCION {
    str archivo
    str texto
    str marcador
    str descripcion
    str ubicacion
    str comentario
    bool crear_si_falta
  }
  ARCHIVO_PLANTILLA {
    tuple partes PK
    bytes contenido
  }
  STACK ||--o{ PIEZA : "tiene"
  STACK |o--o| STACK : "extiende"
  PIEZA ||--o{ INSERCION : "se conecta con"
  INSERCION |o--o| INSERCION : "alternativa"
  STACK ||--o{ ARCHIVO_PLANTILLA : "_proyecto"
  PIEZA ||--o{ ARCHIVO_PLANTILLA : "plantillas"
```

## Generación: solicitud y plan (`andamio/stacks/base.py`, `andamio/nucleo/`)

En memoria, durante un `crear` o un `nuevo`.

```mermaid
erDiagram
  SOLICITUD {
    Path raiz
    dict opciones
    dict contexto
    str variante
    bool guia
  }
  NOMBRE {
    tuple palabras
    tuple plural_palabras
  }
  CAMPO {
    str nombre
    str tipo
  }
  RELACION {
    str campo FK
    str destino FK
  }
  PLAN {
    Path raiz
    list carpetas
    list mantenidos
    list conflictos
  }
  ARCHIVO_NUEVO {
    Path ruta PK
    bytes contenido
  }
  ARCHIVO_MODIFICADO {
    Path ruta PK
    bytes original
    str texto
    bool bom
    list descripciones
  }
  MANUAL {
    Path ruta
    str texto
    str motivo
    str donde
  }
  STACK ||--o{ SOLICITUD : "para"
  PIEZA ||--o{ SOLICITUD : "de"
  SOLICITUD ||--|| NOMBRE : "nombre"
  SOLICITUD ||--o{ CAMPO : "campos"
  CAMPO ||--o| RELACION : "si es fk"
  RELACION }o--|| NOMBRE : "destino"
  SOLICITUD ||--|| PLAN : "se convierte en"
  PLAN ||--o{ ARCHIVO_NUEVO : "nuevos"
  PLAN ||--o{ ARCHIVO_MODIFICADO : "modificados"
  PLAN ||--o{ MANUAL : "manuales"
```

## Persistido en el proyecto del alumno (`andamio/nucleo/ajustes.py`, `andamio/nucleo/historial.py`)

```mermaid
erDiagram
  PROYECTO {
    Path raiz PK
    str stack FK
  }
  AJUSTES {
    int version
    str stack
    str variante
    bool guia
    str plantillas
    dict conexiones
  }
  ENTRADA_HISTORIAL {
    str fecha
    str andamio
    str pieza
    str nombre
    str plural
    list campos
    dict opciones
    str variante
  }
  PLANTILLA_PROPIA {
    str stack
    str pieza
    tuple partes
  }
  PROYECTO ||--o| AJUSTES : "andamio.json"
  PROYECTO ||--o{ ENTRADA_HISTORIAL : ".andamio/historial.jsonl"
  PROYECTO ||--o{ PLANTILLA_PROPIA : ".andamio/plantillas/"
```

## Conexión a base de datos (`andamio/base_datos.py`, `andamio/base_prisma.py`)

```mermaid
erDiagram
  MOTOR {
    str clave PK
    str titulo
    int puerto
    str usuario
    str imagen
  }
  BACKEND {
    str stack PK
    str variable
    dict esquemas
    dict drivers
    tuple pasos
    str defecto
    str prisma
  }
  CONEXION {
    str host
    int puerto
    str nombre
    str usuario
    str clave
    str opciones
  }
  ADAPTADOR_PRISMA {
    str motor PK
    str paquete
    str clase
    str provider
  }
  PROYECTO_PRISMA {
    str stack PK
    tuple db
    str url
    str url_sqlite
    tuple tests
  }
  MOTOR ||--o{ CONEXION : "motor"
  BACKEND ||--o{ CONEXION : "se escribe en el .env de"
  BACKEND |o--o| PROYECTO_PRISMA : "prisma"
  MOTOR ||--o| ADAPTADOR_PRISMA : "con Prisma"
```
