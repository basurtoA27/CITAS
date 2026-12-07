# Guion de sustentación — 8 a 10 minutos

Preparación: usar una base ficticia nueva aislada según GUIA_INSTALACION_WINDOWS.md, navegador local y fecha actual de Ecuador. Elegir una hora futura de hoy con al menos 30 minutos hasta medianoche. No utilizar fotografías, documentos ni pacientes reales. No afirmar métricas de campo.

| Tiempo | Acción | Resultado esperado y evidencia |
|---|---|---|
| 0:00–1:00 | Ingresar como admin en base nueva y cambiar la clave inicial. Explicar roles. | Acceso restringido hasta reemplazar clave; 01_acceso y 02_cambio_obligatorio |
| 1:00–2:00 | Crear un médico ficticio y un bloque para el día actual que cubra la hora elegida. | Profesional y horario visibles; 05_medicos y 06_horarios |
| 2:00–2:45 | Crear paciente ficticio con documento DEMO-DEFENSA. | Registro persistido; 04_pacientes |
| 2:45–4:00 | Agendar cita hoy dentro del bloque, 15 minutos. Intentar otra igual. | Primera guardada, segunda rechazada; 08_nueva_cita y 09_cruce_rechazado |
| 4:00–4:45 | Confirmar y reprogramar a otro intervalo libre de hoy. | Nueva hora guardada; vuelve a Programada; 10_reprogramacion |
| 4:45–6:00 | Emitir turno en Turnos. Desde Citas iniciar atención y completarla. | Un turno, estado Finalizado y cita Completada; 12_turnos |
| 6:00–7:00 | Consultar calendario y reportes de hoy; descargar CSV. | Cita visible y total completadas actualizado; 11_calendario, 13_reportes y reporte_ficticio.csv |
| 7:00–8:00 | Registrar ausencia en otro intervalo libre; intentar agendar dentro. | Rechazo por bloqueo, sin cancelar citas; 07_ausencias |
| 8:00–9:00 | Mostrar usuarios, edición y auditoría; explicar restablecimiento supervisado. | Restricciones admin; 14_usuarios, 15_edicion_usuario y 16_auditoria |
| 9:00–10:00 | Mostrar log real de pruebas, respaldo y cierre de sesión. | PRUEBAS_EJECUTADAS.md, pruebas_consola.log, redirección a login |

No marcar No asistió sobre la cita de demostración que se completará. Si necesita mostrar cancelación, crear otra cita futura, cancelarla y volver a reservar su intervalo. Si el bloque de ausencia cruza una cita activa, resolverla primero: el sistema debe rechazar el bloqueo sin cancelar nada silenciosamente.

La suite y el recorrido HTTP adjuntos respaldan los resultados técnicos; el tiempo del guion es una planificación, no una medición de una defensa efectuada.
