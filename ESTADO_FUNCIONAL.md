# Estado funcional — versión 2.0

La palabra probado se limita a las verificaciones registradas en PRUEBAS_EJECUTADAS.md. Esta entrega es un prototipo administrativo académico local.

| Módulo | Implementado | Comprobación ejecutada | Código | Limitación |
|---|---|---|---|---|
| Acceso y perfil | Login, clave forzada, CSRF, sesión, logout | unittest, HTTP por sockets, navegador (ingreso/redirección/logout) | app.py login/profile/before/logout | Sin email, MFA ni recuperación remota; HTTP solo loopback |
| Pacientes | Crear, editar, buscar, paginar, desactivar/reactivar sin borrar historial | unittest, HTTP real, alta en navegador | app.py patient_form/patients/patient_active | Sin historia clínica ni validación estatal de documento |
| Médicos | Crear, editar, desactivar/reactivar, consulta | unittest, HTTP real y pantalla en navegador | app.py doctor_form/doctor_active | No verifica registro profesional externamente |
| Horarios | Bloques semanales no superpuestos, eliminación con cobertura controlada | unittest, HTTP real y pantalla | app.py schedules/delete_schedule; db.py check_schedule | No hay edición directa; eliminar y añadir según cobertura |
| Ausencias | Día completo o intervalo de un día, rechazo por citas activas, cancelación lógica | unittest, HTTP real, creación en navegador | db.py save_block; app.py doctor_blocks/cancel_block | Para varios días registrar un bloqueo por día; no cancela citas automáticamente |
| Citas | Crear, confirmar, reprogramar, cancelar, no asistencia, iniciar/finalizar | unittest, HTTP real, navegador para alta/cruce/confirmación/reprogramación | db.py save_appointment/change_status; app.py rutas citas | Solo agendamiento interno; sin recordatorios |
| Concurrencia | Evitar doble reserva por médico e intervalo | Dos clientes Flask concurrentes y dos solicitudes por sockets | db.py BEGIN IMMEDIATE; tests/test_cierre.py; concurrencia_http_real.py | No es prueba de carga ni garantía ante escritura SQL externa |
| Turnos | Uno por cita, consecutivo global diario, estados sincronizados | unittest y HTTP real; consulta en navegador | db.py create_turn/change_status | Se emite solo el día de cita; sin impresora ni pantalla pública |
| Calendario | Semana, navegación y separación por médico | unittest, HTTP real, captura auténtica | app.py calendar | Excluye canceladas, incluye no asistencia y completadas; no muestra ausencias como eventos |
| Reportes | Período, totales persistidos, detalle y CSV UTF-8 BOM con protección de fórmulas | unittest, HTTP real, descarga y captura | app.py report_data/reports/report_csv | Rango máximo 366 días; detalle completo sin paginar |
| Usuarios | Crear/editar, activar/desactivar, vínculo, clave temporal supervisada, conservar admin | unittest y HTTP real; edición en navegador | app.py users/user_edit/user_active/user_reset | Restablecer cuenta ajena exige clave admin; si se pierde el único admin requiere soporte local asistido |
| Auditoría | Operaciones críticas, accesos/salidas, consulta admin de lectura paginada | Aserciones de no registrar clave/hash; HTTP y captura | db.py audit; app.py audit_log | Sin mecanismo criptográfico antimanipulación; registros antiguos se conservan |
| Respaldo | SQLite backup y restauración a destino nuevo verificado | unittest con datos ficticios | backup_db.py | CLI local; no reemplaza automáticamente la base activa |
| Instalación | Entorno limpio Windows y arranque con recursos locales | .venv-qa, pip check, servidor real | requirements-lock.txt, INICIAR_WINDOWS.bat | No probado este cierre en Linux/macOS ni cada versión Windows |
| Adaptación visual | Escritorio, portátil y móvil; tablas con desplazamiento interno | Navegador y responsive.json | static/style.css, app.js | Sin auditoría integral WCAG ni validación en teléfono físico |

Ningún módulo implementa diagnóstico, receta, facturación, pagos, reservas públicas ni tratamiento clínico. Las capturas y CSV usan exclusivamente datos ficticios de data/qa_evidencias.sqlite3, excluida de la entrega.
