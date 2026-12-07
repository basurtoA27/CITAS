# Manual técnico — CitaFácil

## 1. Arquitectura

Aplicación web con renderizado del lado del servidor (Flask + Jinja2), persistencia relacional en SQLite y recursos CSS/JavaScript locales. El proceso es monolítico deliberadamente para facilitar la instalación, el soporte y la defensa académica en una máquina común. El cliente web envía formularios por HTTP a Flask; la aplicación valida roles, parámetros y reglas de negocio; SQLite almacena cambios transaccionales. No hay servicios externos obligatorios.

```mermaid
flowchart LR
  A[Personal del consultorio] --> B[Navegador local]
  B --> C[Flask y Jinja2]
  C --> D[Validaciones y control de roles]
  D --> E[SQLite]
  C --> F[HTML, Bootstrap y JS local]
```

## 2. Modelo de datos

```mermaid
erDiagram
  DOCTORS ||--o{ SCHEDULES : posee
  DOCTORS ||--o{ APPOINTMENTS : atiende
  PATIENTS ||--o{ APPOINTMENTS : solicita
  USERS ||--o{ APPOINTMENTS : registra
  DOCTORS o|--o{ USERS : vincula
  APPOINTMENTS ||--o| TURNS : genera
  USERS ||--o{ AUDIT : ejecuta
  DOCTORS { int id PK string name string specialty string license bool active }
  PATIENTS { int id PK string name string document UK string phone string email bool active }
  SCHEDULES { int id PK int doctor_id FK int weekday string start_time string end_time }
  USERS { int id PK string username UK string password_hash string role int doctor_id FK bool active }
  APPOINTMENTS { int id PK int patient_id FK int doctor_id FK string start_at string end_at string status int created_by FK }
  TURNS { int id PK int appointment_id UK string day int number string status }
  AUDIT { int id PK int user_id FK string action string detail string created_at }
```

La definición ejecutable y completa está en `db.py` (`SCHEMA`). Las claves foráneas se habilitan con `PRAGMA foreign_keys=ON`. Se crean índices para búsquedas de agenda, pacientes y disponibilidad. La combinación `(day,number)` de turnos es única. Los intervalos administrativos nuevos usan Ecuador continental UTC−05:00; las marcas SQLite de creación/actualización y audit son UTC. Las fechas/horas se registran como texto ISO `YYYY-MM-DD HH:MM` (o `YYYY-MM-DD` en turnos).

## 3. Reglas de negocio

1. `save_appointment()` toma un bloqueo de escritura `BEGIN IMMEDIATE`, valida paciente/médico activos, horario y solapamiento y confirma con `COMMIT`. Ante errores ejecuta `ROLLBACK`.
2. El solapamiento se determina por **inicio existente menor que fin nuevo** y **fin existente mayor que inicio nuevo**, solo para estados activos (programada, confirmada, en atención). Un intervalo que acaba exactamente al inicio de otro no se superpone.
3. La cita debe quedar íntegramente dentro de un único bloque semanal del profesional. Se prohíben fechas anteriores al reloj de Ecuador continental.
4. `create_turn()` asigna `MAX(number)+1` para el día de atención, dentro de transacción con bloqueo. `appointment_id` es único, por lo que no puede emitirse un segundo turno para la misma cita.
5. `change_status()` controla transiciones y permisos de rol; al comenzar/finalizar la atención actualiza además el turno asociado.
6. No se permite desactivar pacientes o médicos con citas activas. Borrar un bloque no debe dejar citas futuras activas sin cobertura.

## 4. Seguridad del prototipo

- Contraseñas mediante funciones de hash verificadas de Werkzeug (incluida en Flask).
- Autenticación en servidor, sesiones firmadas por Flask, expiración nominal de 45 minutos y actualización obligatoria de contraseña inicial.
- Token CSRF generado por sesión y validado en todas las peticiones POST.
- Roles comprobados en rutas. Las consultas médicas están filtradas por `doctor_id` del usuario autenticado.
- SQL parametrizado y claves foráneas activas para integridad.
- Cabeceras de seguridad: CSP, no-frame, no-sniff, no-store.
- Enlace por defecto a `127.0.0.1`, sin exposición a la LAN ni a internet.
- La clave secreta de la aplicación se genera al primer inicio en `data/.secret_key`; no se distribuye en el repositorio.
- El prototipo conserva registros administrativos pero no almacena información clínica ni dispone de las certificaciones, políticas de privacidad, cifrado de base en reposo ni medidas operativas necesarias para producción real.

## 5. Estructura del código

`app.py` crea las rutas HTTP y valida permisos. `db.py` es responsable de esquema, consultas transaccionales y reglas de negocio. `templates/` contiene los formularios y vistas (Jinja). `static/` contiene Bootstrap 5.3.6, CSS propio y JavaScript local. `tests/` contiene pruebas de reglas y de integración con cliente de prueba Flask. Se utiliza SQLite de la biblioteca estándar, sin servidor SQL aparte.

## 6. Pruebas

Ejecutar desde la carpeta raíz con las dependencias instaladas:

```bash
python -m unittest discover -s tests -v
```

El archivo `CASOS_DE_PRUEBA.md` permite registrar los resultados reales de las pruebas funcionales y la evidencia requerida para el informe de titulación. Debe adjuntarse información del equipo, fecha, capturas de pantalla y resultados observados; no se deben inventar mediciones.

## 7. Mantenimiento

- Para nuevos entornos, copiar el proyecto sin `.venv`, crear virtualenv e instalar `requirements.txt`.
- Para respaldo de datos, detener primero el proceso y copiar `data/consultorio.sqlite3` a almacenamiento seguro.
- Para modificar tablas, crear migraciones SQL documentadas en lugar de eliminar la BD con información existente.
- Cambiar la contraseña de demostración antes de utilizar cuentas personalizadas.
- No usar el servidor de desarrollo de Flask como servicio productivo público.

## 8. Alineación con cronograma entregado

| Período | Módulo del seminario | Evidencia en proyecto |
|---|---|---|
| 19 al 30 de octubre de 2026 | Documentación | Propuesta, README y manuales de alcance y requisitos |
| 2 al 13 de noviembre de 2026 | Base de datos | Esquema SQLite, relaciones, restricciones e índices |
| 16 de noviembre de 2026 al 22 de enero de 2027 | Desarrollo de software | Rutas, formularios, control de citas, turnos, CSV, pruebas y documentación de uso |

La tabla anterior refleja las etapas del cronograma académico; **no indica que las evidencias hayan sido revisadas o aprobadas por un docente**.

## 9. Cierre técnico 2.0 y fuentes definitivas

El esquema completo vigente se extrae de SQLite en ESQUEMA_REAL.sql y DICCIONARIO_DATOS.md; incluye doctor_blocks y users.session_version. El diagrama anterior es una síntesis inicial: use el modelo actualizado de DIAGRAMAS_FUNDAMENTO.md. Migración 2 aditiva en init_db: crea tabla/índice de bloqueos y añade la versión de sesión a usuarios existentes, sin borrar registros.

clock_local.py usa un desplazamiento fijo UTC−05:00 con nombre America/Guayaquil, sin depender de tzdata ni de la zona del SO. Corresponde a Ecuador continental; no a Galápagos. No se reinterpretaron fechas previas. Los permisos y todas las rutas se inventarían desde Flask/AST en RUTAS_Y_PERMISOS.md.

Las sesiones firmadas se invalidan al editar, bloquear o restablecer una cuenta usando session_version. La recuperación supervisada exige contraseña del administrador y reemplazo obligatorio de clave temporal. Los bloqueos se registran con BEGIN IMMEDIATE y rechazan citas activas solapadas. Las citas comprueban horario, bloqueos y reservas dentro del mismo bloqueo de escritura.

backup_db.py usa Connection.backup para obtener una copia consistente, verifica integridad/FK y rechaza destinos existentes. La restauración es a un archivo nuevo para revisión; no se sobrescribe la base real. Procedimiento Windows y variables: GUIA_INSTALACION_WINDOWS.md.

Los resultados definitivos de este cierre están en PRUEBAS_EJECUTADAS.md; el registro inicial VERIFICACION.md ya no debe utilizarse como estado vigente. La documentación fue generada/revisada desde implementación y ejecución, sin simular procesos de investigación de campo.
