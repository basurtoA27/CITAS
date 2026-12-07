# Matriz mínima de aceptación ejecutada

Datos sintéticos en SQLite temporal de unittest y data/qa_evidencias.sqlite3 para sockets/navegador. Ver nombres exactos de pruebas y ambiente en PRUEBAS_EJECUTADAS.md.

| ID | Entrada real de prueba | Esperado | Observado | Evidencia |
|---|---|---|---|---|
| AT-01 | admin inicial; reemplazo de clave y POST logout | /perfil obligatorio, nueva clave habilita módulos; salida vuelve a /login | Aserciones y recorrido HTTP aprobados; redirección/salida visibles | test_inicio_acceso_y_paginas, http_real.json, 01/02/21 |
| AT-02 | Paciente Prueba QA-0002; editar y desactivar; duplicar documento | Registro preservado/inactivo; duplicado rechazado | Fila con nombre editado/active=0; una sola ficha por documento | test_crud_paciente_y_duplicado, test_desactivacion_con_citas_conserva_historial; 04 |
| AT-03 | Médico nuevo QA-X; bloques martes 08–10/10–12; ausencia 09–10 | Contiguos admitidos; cruce/ausencia rechazan cita; bloqueo con cita activa rechazado | Conteos y avisos esperados; citas no canceladas por ausencia | test_crud_medico_y_horarios, test_ausencia_completa_y_parcial; 05–07 |
| AT-04 | Dos reservas simultáneas, mismo médico/intervalo 09:00 (unittest) y 12:00 (sockets) | Una persistida y una rechazada | 1 fila final en unittest; GUARDADA/RECHAZADA_POR_CRUCE en sockets | test_concurrencia_dos_solicitudes_http, concurrencia_http_real.json, 09 |
| AT-05 | Cita 09:00 → 10:00; cancelar y reservar 10:00 | Nueva hora, cancelación y liberación | Estados/horas persistidos correctos; segunda cita admitida | test_ciclo_citas_http; http_real.json; 10 |
| AT-06 | Cita de hoy; doble emisión; iniciar y completar; otra fecha | Un turno diario por cita; sincronización; fecha ajena rechazada | Un turno por cita en test; navegador turno 2 Finalizado | test_turnos_diarios_estados_y_no_asistencia, test_turno_unico_y_secuencial; 25–28 |
| AT-07 | Recepción/médico GET/POST admin; médico solicita cita de otro | 403 o 405 para método no admitido; agenda propia | Matriz directa y separación de datos pasan; navegador muestra 403 | test_permisos_navegacion_y_solicitudes_directas, test_medico_solo_agenda_propia_y_no_scope_nulo; 22–24 |
| AT-08 | Paciente =PRUEBA Ñ, rango de un día | BOM UTF-8, fila/cuenta exacta, prefijo de fórmula seguro | CSV con 1 fila y nombre prefijado; reporte context programada=1; descarga navegador con 2 completadas | test_csv_totales_unicode_formulas_y_filtros; CSV y 28 |
| AT-09 | Base ficticia con cita → backup → restaurada a archivo nuevo | Cita e integridad preservadas; no sobrescribir original | ID conservado; integrity_check ok, FK sin errores; sobrescritura rechazada | test_respaldo_restauracion_ficticia, test_backup_no_incluye_cambios_sin_confirmar; log |
| AT-10 | Python 3.12.14, entorno .venv-clean-final vacío, lock fijado | Instalar y ejecutar suite sin fallos/omisiones | Ver conteo exacto de ejecución final y pip check en log | instalacion_limpia.log, pruebas_consola.log, pruebas_resultados.json |

Las capturas no sustituyen aserciones backend. Los pasos de cambio/restablecimiento de clave se comprobaron por HTTP, sin automatizar introducción de nuevas credenciales por navegador. Los ámbitos de revisión y pendientes de evidencia están explícitos en NAVEGADOR.md.
