# Modelo funcional implementado

## Actores y alcance

Administrador: pacientes, médicos, disponibilidad, ausencias, citas, turnos, reportes, usuarios y auditoría. Recepción: pacientes, consulta de médicos, agendamiento/reprogramación/confirmación/cancelación/no asistencia, emisión de turnos y reportes. Médico: consulta de su propia agenda, calendario, turnos y reportes; inicia/finaliza atención y marca no asistencia de citas propias. Todos pueden cambiar su clave y cerrar sesión.

El sistema administra citas y turnos de pequeños consultorios; no implementa historia clínica, diagnóstico, receta, pagos, inteligencia artificial ni servicios externos. El modelo no demuestra por sí mismo mejoras de tiempos de atención en un consultorio real.

## Reglas comprobadas

1. La clave inicial o restablecida exige reemplazo antes de acceder a módulos. Clave de 10 a 128 caracteres, con mayúscula, minúscula y dígito; hashes Werkzeug. Edición de cuenta, bloqueo y restablecimiento incrementan session_version.
2. Siempre debe quedar un administrador activo; el administrador no puede desactivar su propia cuenta. Se permite editar el nombre de usuario, pero no duplicarlo sin distinguir mayúsculas ASCII.
3. Documento de paciente único; pacientes, médicos y usuarios no se eliminan físicamente. No desactivar paciente/médico con citas activas (programada, confirmada o en atención), incluso si su fecha ya pasó: resolver el estado pendiente.
4. Horarios semanales: día 0–6, inicio anterior al fin y sin superposición por médico. Se permiten bloques contiguos. No borrar disponibilidad que deje sin cobertura una cita activa futura.
5. Ausencia: día completo [00:00,00:00 del día siguiente) o intervalo de un día. Rechazar superposición con citas activas u otra ausencia activa. Cancelar ausencia conserva su fila; no cancela citas.
6. Reserva: paciente y médico activos, fecha no pasada según Ecuador continental, duración entre 15 y 120 minutos múltiplo de 5, termina el mismo día y cabe dentro de un único bloque semanal. Inicio exactamente en el minuto actual se admite; la UI permite precisión de minuto.
7. Dos citas activas del mismo médico no pueden cruzarse: inicio existente < fin nuevo y fin existente > inicio nuevo. El límite fin es exclusivo. No se implementa una regla adicional que impida a un paciente tener citas simultáneas con profesionales diferentes.
8. La validación y escritura de citas/ausencias se ejecutan dentro de BEGIN IMMEDIATE. Cancelar libera el intervalo. La reprogramación se admite solo en Programada o Confirmada sin turno emitido y devuelve estado Programada.
9. Turnos: solo el día de la cita; uno por cita; número consecutivo global por día para el consultorio. No hay un consecutivo separado por médico. Iniciar atención requiere turno.
10. Recepción no inicia ni finaliza atención. El médico solo cambia sus citas a En atención, Completada o No asistió según la transición; no confirma ni cancela.
11. Calendario excluye canceladas; mantiene completadas y no asistencia para consulta histórica. Reportes incluyen todos los estados dentro del período, y CSV usa los mismos datos y alcance de rol.
12. Los horarios de atención son Ecuador continental UTC−05:00. Las marcas created_at/updated_at y audit se registran en UTC. No hay conversión automática de registros anteriores.

## Estados de cita

| Origen | Destinos | Condición |
|---|---|---|
| programada | confirmada, cancelada, no_asistio, en_atencion | Rol permitido; turno para atención |
| confirmada | cancelada, no_asistio, en_atencion | Rol permitido; turno para atención |
| en_atencion | completada | Médico propio o administrador |
| completada, cancelada, no_asistio | Sin transición | Estados terminales |

Una reprogramación no es la transición genérica de estado: es una operación de agenda con reglas adicionales.

## Estados de turno

Se crea en en_espera. Cita en_atencion → turno en_atencion; completada → finalizado; cancelada → cancelado; no_asistio → ausente. Los turnos no se editan por separado de la cita.

## Arquitectura y persistencia

Navegador local → Flask/Jinja en 127.0.0.1 → validaciones app.py y reglas db.py → SQLite por conexión de petición. CSS, Bootstrap y JS se sirven localmente desde static/. No hay servidor SQL separado ni ORM. El módulo clock_local.py define la zona administrativa y backup_db.py usa la API de instantáneas SQLite.

La migración 2 es aditiva, idempotente y no convierte fechas ni contraseñas. ESQUEMA_REAL.sql y DICCIONARIO_DATOS.md derivan de SQLite; RUTAS_Y_PERMISOS.md deriva del inventario Flask. El esquema no proporciona por sí solo exclusión temporal: usar las rutas para escribir.

## Metodología realmente aplicada

Lectura del código/documentación, respaldo, revisión de defectos, implementación incremental, regresión automatizada, recorridos HTTP por sockets, revisión de navegador, corrección de hallazgos y generación de evidencia desde el sistema. No se simularon reuniones, encuestas, sprints, aprobación docente ni estadísticas de consultorios.

El proceso AS-IS del consultorio no se investigó en campo en esta intervención; requiere entrevista/observación documentada del autor. Los diagramas de software adjuntos describen el código; el proceso previo no debe presentarse como dato observado.
