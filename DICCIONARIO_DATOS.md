# Diccionario de datos — esquema real
Versión de migración: 2. Fuente: PRAGMA y sqlite_master de la base local migrada. No se exportan filas.
Las citas y bloqueos usan hora de pared de Ecuador continental (UTC−05:00); created_at/updated_at de SQLite y auditoría usan UTC. Las fechas antiguas se conservan sin conversión.

## appointments
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| patient_id | INTEGER | 0 | 1 | — | Paciente asociado |
| doctor_id | INTEGER | 0 | 1 | — | Profesional asociado |
| start_at | TEXT | 0 | 1 | — | Inicio ISO YYYY-MM-DD HH:MM Ecuador |
| end_at | TEXT | 0 | 1 | — | Fin ISO exclusivo Ecuador |
| status | TEXT | 0 | 1 | 'programada' | Estado controlado por CHECK |
| created_by | INTEGER | 0 | 0 | — | Usuario que registró la operación |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |
| updated_at | TEXT | 0 | 1 | datetime('now') | Última modificación UTC |

Relaciones:
- created_by → users.id; ON DELETE SET NULL.
- doctor_id → doctors.id; ON DELETE RESTRICT.
- patient_id → patients.id; ON DELETE RESTRICT.

Índices (incluidos los automáticos de UNIQUE):
- ix_appointment_patient: (patient_id); único=0.
- ix_appointment_doctor_time: (doctor_id, start_at, end_at, status); único=0.

## audit
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| user_id | INTEGER | 0 | 0 | — | Usuario responsable, opcional en acceso fallido |
| action | TEXT | 0 | 1 | — | Nombre de operación |
| detail | TEXT | 0 | 1 | '' | Referencia administrativa; no guardar claves ni datos clínicos |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |

Relaciones:
- user_id → users.id; ON DELETE SET NULL.

Índices (incluidos los automáticos de UNIQUE):

## doctor_blocks
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| doctor_id | INTEGER | 0 | 1 | — | Profesional asociado |
| start_at | TEXT | 0 | 1 | — | Inicio ISO YYYY-MM-DD HH:MM Ecuador |
| end_at | TEXT | 0 | 1 | — | Fin ISO exclusivo Ecuador |
| reason | TEXT | 0 | 1 | '' | Motivo administrativo de ausencia, máximo 120 por backend |
| active | INTEGER | 0 | 1 | 1 | 1 activo, 0 inactivo |
| created_by | INTEGER | 0 | 0 | — | Usuario que registró la operación |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |

Relaciones:
- created_by → users.id; ON DELETE SET NULL.
- doctor_id → doctors.id; ON DELETE RESTRICT.

Índices (incluidos los automáticos de UNIQUE):
- ix_blocks_doctor_time: (doctor_id, start_at, end_at, active); único=0.

## doctors
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| name | TEXT | 0 | 1 | — | Nombre administrativo |
| specialty | TEXT | 0 | 1 | — | Especialidad administrativa |
| license | TEXT | 0 | 0 | '' | Registro profesional opcional |
| active | INTEGER | 0 | 1 | 1 | 1 activo, 0 inactivo |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |

Relaciones:
- Sin claves foráneas.

Índices (incluidos los automáticos de UNIQUE):

## patients
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| name | TEXT | 0 | 1 | — | Nombre administrativo |
| document | TEXT | 0 | 1 | — | Documento administrativo único |
| phone | TEXT | 0 | 1 | '' | Teléfono opcional |
| email | TEXT | 0 | 1 | '' | Correo opcional |
| active | INTEGER | 0 | 1 | 1 | 1 activo, 0 inactivo |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |

Relaciones:
- Sin claves foráneas.

Índices (incluidos los automáticos de UNIQUE):
- sqlite_autoindex_patients_1: (document); único=1.

## schedules
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| doctor_id | INTEGER | 0 | 1 | — | Profesional asociado |
| weekday | INTEGER | 0 | 1 | — | 0 lunes a 6 domingo |
| start_time | TEXT | 0 | 1 | — | Inicio semanal HH:MM |
| end_time | TEXT | 0 | 1 | — | Fin semanal HH:MM |

Relaciones:
- doctor_id → doctors.id; ON DELETE RESTRICT.

Índices (incluidos los automáticos de UNIQUE):
- ix_schedule_doctor: (doctor_id, weekday); único=0.

## turns
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| appointment_id | INTEGER | 0 | 1 | — | Cita asociada, única en turnos |
| day | TEXT | 0 | 1 | — | Día Ecuador YYYY-MM-DD |
| number | INTEGER | 0 | 1 | — | Consecutivo diario positivo |
| status | TEXT | 0 | 1 | 'en_espera' | Estado controlado por CHECK |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |

Relaciones:
- appointment_id → appointments.id; ON DELETE RESTRICT.

Índices (incluidos los automáticos de UNIQUE):
- sqlite_autoindex_turns_2: (day, number); único=1.
- sqlite_autoindex_turns_1: (appointment_id); único=1.

## users
| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |
|---|---|---|---|---|---|
| id | INTEGER | 1 | 0 | — | Identificador interno |
| username | TEXT | 0 | 1 | — | Nombre de acceso, único sin distinguir mayúsculas ASCII |
| display_name | TEXT | 0 | 1 | — | Nombre mostrado |
| password_hash | TEXT | 0 | 1 | — | Hash Werkzeug; nunca mostrar ni exportar |
| role | TEXT | 0 | 1 | — | admin, recepcion o medico |
| doctor_id | INTEGER | 0 | 0 | — | Profesional asociado |
| must_change_password | INTEGER | 0 | 1 | 1 | Exigir reemplazo de clave en primer acceso/restablecimiento |
| active | INTEGER | 0 | 1 | 1 | 1 activo, 0 inactivo |
| created_at | TEXT | 0 | 1 | datetime('now') | Marca de creación UTC |
| session_version | INTEGER | 0 | 1 | 0 | Versión para invalidar sesiones |

Relaciones:
- doctor_id → doctors.id; ON DELETE SET NULL.

Índices (incluidos los automáticos de UNIQUE):
- sqlite_autoindex_users_1: (username); único=1.

## Reglas en SQL y en backend
Las definiciones exactas de CHECK, UNIQUE, claves e índices están en ESQUEMA_REAL.sql. INTEGER PRIMARY KEY es una clave no nula aunque PRAGMA table_info muestre notnull=0.
El SQL limita roles/estados, indicadores activos, orden de intervalos, día de semana, número positivo y unicidad de documento/usuario/cita-turno/número-día. El backend valida longitudes, formato, contraseñas, vínculos médicos y disponibilidad.
Los cruces de citas y bloqueos se validan dentro de BEGIN IMMEDIATE. No son una restricción SQL de exclusión: escribir directamente en SQLite puede saltarse esas reglas. Use las rutas del sistema.
No se borran pacientes, médicos ni usuarios. Las ausencias se cancelan por active=0. Los horarios sí se eliminan físicamente después de comprobar cobertura de citas.
La tabla interna sqlite_sequence mantiene AUTOINCREMENT y no es una entidad del dominio.
