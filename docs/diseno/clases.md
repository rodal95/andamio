# UML de clases

Escrito a mano desde el código (andamio no usa Django: no se genera con `barandal diseno`). Atributos
(`+Tipo nombre`), propiedades y métodos principales; composición y asociaciones con su cardinalidad. Los módulos
que son solo funciones (`cli.py`, `acciones.py`, `menu.py`, `generador.py`, `motor.py`, `inspeccion.py`…) aparecen
en el DFD y en los diagramas de secuencia.

## Catálogo y generación (`andamio/stacks/base.py`, `andamio/nucleo/`)

```mermaid
classDiagram
  class Stack {
    +str clave
    +str titulo
    +str senal
    +Callable detectar
    +dict tipos
    +dict piezas
    +dict variantes
    +str extiende
    +Callable contexto_env
    +Callable validar_nombre
  }
  class Pieza {
    +str clave
    +str titulo
    +str descripcion
    +str ejemplo
    +str nombre_defecto
    +bool usa_campos
    +bool define_campos
    +bool usa_existente
    +bool usa_plural
    +frozenset opciones
    +tuple inserciones
    +tuple lectura
    +Callable contexto
    +Callable despues
  }
  class Insercion {
    +str archivo
    +str texto
    +str marcador
    +str descripcion
    +str ubicacion
    +str comentario
    +bool crear_si_falta
    +Callable condicion
    +Insercion alternativa
  }
  class Solicitud {
    +Path raiz
    +dict opciones
    +dict contexto
    +str variante
    +bool guia
  }
  class Nombre {
    +tuple palabras
    +tuple plural_palabras
    +desde_texto(texto, plural) Nombre
    +desde_palabras(palabras, plural) Nombre
    +con_plural(plural) Nombre
    +snake() str
    +pascal() str
    +camel() str
    +kebab() str
    +plural() str
    +marcadores() dict
  }
  class Campo {
    +str nombre
    +str tipo
    +titulo() str
  }
  class Relacion {
    +Campo campo
    +Nombre destino
    +list campos
    +texto() str
  }
  class Plan {
    +Path raiz
    +dict nuevos
    +dict modificados
    +list carpetas
    +list manuales
    +list mantenidos
    +list conflictos
    +crear(rel, contenido, si_no_existe)
    +crear_carpeta(rel)
    +exigir_inexistente(rel)
    +insertar(rel, bloque, marcador)
    +modificar(rel, cambio) bool
    +validar()
    +mostrar()
    +mostrar_manuales()
    +aplicar()
  }
  class Nuevo {
    +Path ruta
    +bytes contenido
  }
  class Modificado {
    +Path ruta
    +bytes original
    +str texto
    +bool bom
    +list descripciones
    +a_bytes() bytes
  }
  class Manual {
    +Path ruta
    +str texto
    +str motivo
    +str donde
  }
  class ArchivoPlantilla {
    +tuple partes
    +bytes contenido
    +ruta() str
    +texto() str
  }
  class CarpetaCombinada {
    -Traversable propia
    -Traversable base
    +iterdir()
    +is_dir() bool
    +joinpath(partes) CarpetaCombinada
  }
  class AndamioError {
    +str mensaje
    +str sugerencia
  }
  class Cancelado
  Exception <|-- AndamioError
  Exception <|-- Cancelado
  Stack "1" *-- "1..*" Pieza : piezas
  Stack "0..1" --> "1" Stack : extiende
  Pieza "1" *-- "0..*" Insercion : inserciones
  Insercion "0..1" --> "1" Insercion : alternativa
  Solicitud "0..*" --> "1" Stack
  Solicitud "0..*" --> "1" Pieza
  Solicitud "1" *-- "1" Nombre
  Solicitud "1" *-- "0..*" Campo
  Relacion "1" --> "1" Campo
  Relacion "0..*" --> "1" Nombre : destino
  Plan "1" *-- "0..*" Nuevo
  Plan "1" *-- "0..*" Modificado
  Plan "1" *-- "0..*" Manual
  CarpetaCombinada ..> ArchivoPlantilla : se lee como
```

`Nuevo` y `Modificado` se llaman `_Nuevo` y `_Modificado` en el código (son privados de `plan.py`).

## Proyecto del alumno: configuración, historial y revisión

```mermaid
classDiagram
  class Ajustes {
    +str stack
    +str variante
    +bool guia
    +str plantillas
    +dict conexiones
  }
  class Entrada {
    +str pieza
    +Nombre nombre
    +list campos
    +dict opciones
    +str variante
    +str fecha
    +str version
    +resumen() str
  }
  class Pendiente {
    +str archivo
    +int linea
    +str texto
  }
  class PuntoDeConexion {
    +str archivo
    +str marcador
    +str linea
    +str ubicacion
    +list piezas
    +str estado
  }
  class EstadoPieza {
    +Entrada entrada
    +list archivos
    +list conexiones
    +str error
    +completa() bool
  }
  class Nombre
  class Campo
  Entrada "1" --> "1" Nombre
  Entrada "1" *-- "0..*" Campo
  EstadoPieza "1" --> "1" Entrada
```

Funciones de módulo asociadas: `ajustes.leer`, `ajustes.desde_texto`, `ajustes.guia`, `ajustes.texto`;
`historial.linea`, `historial.leer`, `historial.ultima`, `historial.campos_de`; `inspeccion.init`, `mapa`,
`pendientes`, `revisar_entrada`.

## Conexión a base de datos (`andamio/base_datos.py`, `andamio/base_prisma.py`)

```mermaid
classDiagram
  class Motor {
    +str clave
    +str titulo
    +int puerto
    +str usuario
    +str imagen
  }
  class Backend {
    +str variable
    +dict esquemas
    +dict drivers
    +tuple pasos
    +str defecto
    +str prisma
  }
  class Conexion {
    +Motor motor
    +str host
    +int puerto
    +str nombre
    +str usuario
    +str clave
    +str opciones
    +url(esquema) str
    +oculta(esquema) str
  }
  class Adaptador {
    +str paquete
    +str clase
    +str provider
  }
  class ProyectoPrisma {
    +tuple db
    +str url
    +str url_sqlite
    +tuple tests
  }
  Conexion "0..*" --> "1" Motor
  Backend "0..1" --> "0..1" ProyectoPrisma : prisma
  Motor "1" --> "0..1" Adaptador : con Prisma
```

`ProyectoPrisma` se llama `Proyecto` en `base_prisma.py`.
