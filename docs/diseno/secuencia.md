# Diagramas de secuencia

## Generar una pieza (`andamio nuevo recurso producto nombre:str --migrar`)

```mermaid
sequenceDiagram
  actor Alumno
  participant CLI as cli.main
  participant Acc as acciones
  participant Det as deteccion
  participant Gen as generador
  participant Plan as Plan
  participant FS as Archivos del proyecto
  participant Mig as manage.py
  Alumno->>CLI: nuevo recurso producto nombre:str --migrar
  CLI->>Acc: nuevo(cwd, pieza, nombre, campos, opciones)
  Acc->>Det: buscar_proyecto(cwd)
  Det->>FS: andamio.json y archivos señal, subiendo por las carpetas
  Det-->>Acc: stack y raíz
  Acc->>Acc: validar opciones, nombre en singular y campos
  Acc->>Gen: planificar_pieza(solicitud)
  Gen->>FS: plantillas propias o incorporadas
  Gen->>Plan: crear archivos renderizados
  Gen->>Plan: insertar en los puntos de conexión
  Gen->>Plan: insertar la línea del historial
  Gen->>Gen: controlar choques de identificadores
  Gen-->>Acc: plan validado
  Acc->>Plan: validar y aplicar
  alt algún archivo ya existe
    Plan-->>Alumno: error, no se escribió nada
  else escritura correcta
    Plan->>FS: escribir nuevos y modificados
    Plan-->>Acc: listo
  end
  Acc->>Mig: makemigrations y migrate (subproceso)
  Mig-->>Acc: código de salida
  Acc->>FS: actualizar andamio-guia.html
  Acc-->>Alumno: archivos, mapa de lectura, TODO(logica) y pasos
```

## Escritura con vuelta atrás (`Plan.aplicar`)

```mermaid
sequenceDiagram
  participant Llamador as acciones o base_datos
  participant Plan as Plan
  participant FS as Archivos del proyecto
  Llamador->>Plan: aplicar()
  Plan->>Plan: validar() sin conflictos
  loop cada carpeta y archivo nuevo
    Plan->>FS: crear carpeta y abrir en modo x
    FS-->>Plan: escrito
  end
  loop cada archivo modificado
    Plan->>FS: leer y comparar con el original
    alt cambió mientras andamio trabajaba
      Plan->>Plan: AndamioError
    else igual
      Plan->>FS: escribir el texto nuevo
    end
  end
  alt error o Ctrl+C en cualquier paso
    Plan->>FS: restaurar modificados, borrar nuevos y carpetas creadas
    Plan-->>Llamador: AndamioError con sugerencia
  else todo bien
    Plan-->>Llamador: ok
  end
```

## Conectar la base en Docker (`andamio base postgres --docker`)

```mermaid
sequenceDiagram
  actor Alumno
  participant CLI as cli.main
  participant BD as base_datos
  participant Plan as Plan
  participant FS as Archivos del proyecto
  participant Red as Puerto local
  Alumno->>CLI: base postgres --docker
  CLI->>BD: base(cwd, opciones)
  BD->>BD: detectar proyecto y backend
  BD->>BD: conexión con usuario app y contraseña al azar
  BD->>FS: controlar que no haya Docker Compose
  BD->>Plan: .env con DATABASE_URL y DB_*
  BD->>Plan: .env.example con datos de ejemplo
  BD->>Plan: docker-compose.yml
  BD->>Plan: driver en requirements.txt o cambios de Prisma
  Plan->>FS: aplicar
  BD->>Red: hay algo escuchando en el puerto
  Red-->>BD: libre u ocupado
  BD-->>Alumno: URL sin contraseña y pasos (pip install, docker compose up -d, migrate)
```
