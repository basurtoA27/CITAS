# Fuentes de diagramas para la documentación

Estos diagramas describen la implementación, no sustituyen capturas del sistema. Las fuentes Mermaid/PlantUML pueden incorporarse al manual técnico después de renderizarlas en la herramienta elegida. El proceso AS-IS real queda pendiente de investigación de campo; no se dibuja una operación manual inventada como si se hubiera observado.

## Contexto

```mermaid
flowchart LR
 A[Administrador] --> S[CitaFácil local]
 R[Recepción] --> S
 M[Médico] --> S
 S --> D[(SQLite)]
 S --> C[CSV administrativo]
 O[Operador local] --> B[backup_db.py]
 B --> D
 B --> K[(Copia verificada)]
```

## Casos de uso UML (fuente PlantUML)

```plantuml
@startuml
left to right direction
actor Administrador as A
actor "Recepción" as R
actor "Médico" as M
rectangle "CitaFácil local" {
 usecase "Ingresar / cambiar clave / salir" as Acceso
 usecase "Gestionar pacientes" as Pacientes
 usecase "Gestionar médicos, horarios y ausencias" as Medicos
 usecase "Agendar / confirmar / reprogramar / cancelar" as Agenda
 usecase "Emitir turno" as Turno
 usecase "Iniciar / finalizar atención propia" as Atencion
 usecase "Consultar calendario y reportes según rol" as Consulta
 usecase "Administrar usuarios y claves supervisadas" as Usuarios
 usecase "Consultar auditoría" as Auditoria
}
A --> Acceso
R --> Acceso
M --> Acceso
A --> Pacientes
R --> Pacientes
A --> Medicos
A --> Agenda
R --> Agenda
A --> Turno
R --> Turno
A --> Atencion
M --> Atencion
A --> Consulta
R --> Consulta
M --> Consulta
A --> Usuarios
A --> Auditoria
@enduml
```

Respaldo/restauración es una operación del operador local por CLI; no un botón web del administrador.

## TO-BE y actividades de reserva

```mermaid
flowchart TD
 I[Personal autenticado con rol permitido] --> F[Elegir paciente, médico, fecha y duración]
 F --> T[BEGIN IMMEDIATE]
 T --> V{Activos y fecha/duración válidas}
 V -- No --> E[ROLLBACK y aviso]
 V -- Sí --> H{Cabe en horario semanal}
 H -- No --> E
 H -- Sí --> B{Cruza ausencia activa}
 B -- Sí --> E
 B -- No --> C{Cruza cita activa del médico}
 C -- Sí --> E
 C -- No --> G[Guardar cita y auditoría]
 G --> K[COMMIT]
 K --> L[Mostrar lista y calendario]
```

Para ausencias se invierte la comprobación: antes de guardar el bloqueo se rechaza cualquier cita activa solapada; nunca se cancela una cita de forma silenciosa.

## Secuencia de validación y guardado

```mermaid
sequenceDiagram
 actor R as Recepción/Admin
 participant N as Navegador
 participant A as Flask app.py
 participant B as db.py
 participant D as SQLite
 R->>N: Completar formulario
 N->>A: POST /citas/nueva + CSRF
 A->>A: Verificar sesión, rol y campos
 A->>B: save_appointment
 B->>D: BEGIN IMMEDIATE
 B->>D: Consultar activos, horario, bloqueos y cruces
 alt Intervalo válido
 B->>D: INSERT cita y audit
 B->>D: COMMIT
 B-->>A: ID
 A-->>N: Redirigir con confirmación
 else Regla incumplida
 B->>D: ROLLBACK
 B-->>A: BusinessError
 A-->>N: Redirigir con aviso
 end
```

## Estados de cita y turno

```mermaid
stateDiagram-v2
 [*] --> programada
 programada --> confirmada
 programada --> cancelada
 programada --> no_asistio
 programada --> en_atencion: turno y rol permitido
 confirmada --> cancelada
 confirmada --> no_asistio
 confirmada --> en_atencion: turno y rol permitido
 en_atencion --> completada
 completada --> [*]
 cancelada --> [*]
 no_asistio --> [*]
```

```mermaid
stateDiagram-v2
 [*] --> en_espera: emitir el día de cita
 en_espera --> en_atencion: cita inicia
 en_atencion --> finalizado: cita completa
 en_espera --> cancelado: cita cancela
 en_espera --> ausente: cita no asiste
 finalizado --> [*]
 cancelado --> [*]
 ausente --> [*]
```

## Entidad-relación

```mermaid
erDiagram
 doctors ||--o{ schedules : tiene
 doctors ||--o{ doctor_blocks : tiene
 doctors ||--o{ appointments : atiende
 doctors o|--o{ users : vincula
 patients ||--o{ appointments : solicita
 users o|--o{ appointments : registra
 users o|--o{ doctor_blocks : registra
 users o|--o{ audit : ejecuta
 appointments ||--o| turns : genera
```

Las columnas, nulabilidad, índices, CHECK y ON DELETE definitivos están en ESQUEMA_REAL.sql y DICCIONARIO_DATOS.md; no se omiten de esos entregables aunque el diagrama simplificado no las repita.

## Componentes y despliegue local

```mermaid
flowchart TB
 subgraph PC[Computadora Windows]
  N[Navegador local]
  subgraph P[Proceso Python - 127.0.0.1:5000]
   A[app.py - HTTP, sesión, permisos]
   J[templates - Jinja]
   S[static - Bootstrap, CSS y JS]
   B[db.py - reglas y transacciones]
   T[clock_local.py - UTC-05]
  end
  D[(data/consultorio.sqlite3)]
  K[data/.secret_key]
  C[backup_db.py - CLI]
  R[(Respaldo verificado)]
 end
 N --> A
 A --> J
 A --> S
 A --> B
 A --> T
 B --> T
 B --> D
 A --> K
 C --> D
 C --> R
```

## AS-IS pendiente

Antes de documentar un AS-IS, el autor debe registrar cómo se recibe una solicitud, quién consulta disponibilidad, dónde se escribe la reserva, cómo se detectan cruces y cómo se informa la llegada. Añadir fecha, participantes autorizados y evidencia de observación real. No se dispone de esos datos en el proyecto ni se inventan en esta intervención.
