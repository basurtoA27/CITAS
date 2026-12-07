# Rutas y permisos
Generado desde app.url_map y decoradores AST. HEAD y OPTIONS implícitos no se repiten. Todas las operaciones POST exigen CSRF; sesión inactiva/inválida redirige a /login. La clave pendiente obliga a /perfil.
| Método | Ruta | Acción / función | Rol | Validaciones |
|---|---|---|---|---|
| GET | `/` | dashboard | Sesión autenticada | Conteos persistidos; alcance médico propio |
| GET | `/auditoria` | audit_log | admin | Solo lectura; orden ID descendente; paginación 50 |
| POST | `/ausencias/<int:identificador>/cancelar` | cancel_block | admin | Registro existente; cancelar sin eliminar historial |
| GET | `/calendario` | calendar | admin, recepcion, medico | Semana válida (años 1900–9998); alcance médico propio; excluye canceladas |
| GET | `/citas` | appointments | admin, recepcion, medico | Fecha/estado/médico/paciente; paginación 50; médico solo propios |
| GET, POST | `/citas/<int:identificador>/editar` | appointment_form | admin, recepcion | Paciente/médico activos; fecha no pasada; 15–120 min múltiplo de 5; horario; sin bloqueo/cruce; reprogramación sin turno |
| POST | `/citas/<int:identificador>/estado` | appointment_status | admin, recepcion, medico | Cita existente; alcance médico propio; transición y rol permitidos; turno antes de atención |
| POST | `/citas/<int:identificador>/turno` | issue_turn | admin, recepcion | Cita de hoy programada/confirmada; sin turno previo; consecutivo transaccional |
| GET, POST | `/citas/nueva` | appointment_form | admin, recepcion | Paciente/médico activos; fecha no pasada; 15–120 min múltiplo de 5; horario; sin bloqueo/cruce; reprogramación sin turno |
| POST | `/demo/cargar` | load_demo | admin | Sin médicos y sin documentos reservados; transacción; no sobrescribe registros |
| GET | `/health` | health | Público | Estado del servicio local |
| POST | `/horarios/<int:identificador>/borrar` | delete_schedule | admin | Existe bloque; no dejar citas activas futuras sin cobertura |
| GET, POST | `/login` | login | Público | Usuario activo, hash válido, CSRF; rotación de sesión/token |
| POST | `/logout` | logout | Sesión autenticada | CSRF; registrar salida; vaciar sesión |
| GET | `/medicos` | doctors | admin, recepcion | Estado del servicio local |
| GET, POST | `/medicos/<int:identificador>/ausencias` | doctor_blocks | admin | Médico activo; fecha/intervalo válidos; motivo ≤120; no cruzar citas o bloqueos activos |
| GET, POST | `/medicos/<int:identificador>/editar` | doctor_form | admin | Nombre/especialidad 3–100; registro ≤40 |
| POST | `/medicos/<int:identificador>/estado` | doctor_active | admin | No desactivar con citas activas; acceso médico inactivo se rechaza |
| GET, POST | `/medicos/<int:identificador>/horarios` | schedules | admin | Día 0–6; horas válidas inicio<fin; sin solapamiento |
| GET, POST | `/medicos/nuevo` | doctor_form | admin | Nombre/especialidad 3–100; registro ≤40 |
| GET | `/pacientes` | patients | admin, recepcion | Búsqueda nombre/documento ≤80; paginación 50 |
| GET, POST | `/pacientes/<int:identificador>/editar` | patient_form | admin, recepcion | Nombre 3–100; documento 4–25 único; teléfono ≤25; email ≤100 y formato |
| POST | `/pacientes/<int:identificador>/estado` | patient_active | admin, recepcion | No desactivar con citas activas; conservar historial |
| GET, POST | `/pacientes/nuevo` | patient_form | admin, recepcion | Nombre 3–100; documento 4–25 único; teléfono ≤25; email ≤100 y formato |
| GET, POST | `/perfil` | profile | Sesión autenticada | Clave actual, confirmación, 10–128 caracteres, mayúscula/minúscula/número; diferente de anterior |
| GET | `/reportes` | reports | admin, recepcion, medico | Rango canónico ISO, orden válido, máximo 366 días; médico solo propios |
| GET | `/reportes/exportar.csv` | report_csv | admin, recepcion, medico | Mismas reglas de reportes; CSV UTF-8 BOM; prefijo seguro en fórmulas |
| GET | `/static/<path:filename>` | static | Público | Recurso estático local |
| GET | `/turnos` | turns | admin, recepcion, medico | Fecha ISO o hoy; médico solo propios |
| GET, POST | `/usuarios` | users | admin | Usuario único ASCII 3–40; nombre 3–100; rol válido; médico activo si corresponde; clave válida |
| GET, POST | `/usuarios/<int:identificador>/editar` | user_edit | admin | Usuario único; nombre/rol/vínculo válidos; conservar administrador activo; invalidar otras sesiones |
| POST | `/usuarios/<int:identificador>/estado` | user_active | admin | No desactivar propia cuenta; conservar administrador activo; invalidar sesiones |
| GET, POST | `/usuarios/<int:identificador>/restablecer` | user_reset | admin | Administrador reautenticado; cuenta ajena; clave temporal válida/confirmada; cambio forzado e invalidación de sesiones |

Las rutas de altas/ediciones rechazan IDs inexistentes con 404. Rol incorrecto devuelve 403; CSRF incorrecto 400. Los errores de negocio muestran aviso y redirigen sin guardar. Las consultas y acciones médicas comprueban doctor_id.
Las interfaces se renderizan en templates/; las rutas y permisos están en app.py y las reglas transaccionales de agenda en db.py. Respaldo/restauración se realiza por backup_db.py, sin ruta web pública.
