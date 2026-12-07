# Pruebas ejecutadas
Fecha Ecuador: 2026-11-18T19:22:44. Ambiente real: Windows-11-10.0.26300-SP0. Python 3.12.14 (main, Aug 25 2026, 14:01:42) [MSC v.1944 64 bit (AMD64)]; SQLite 3.53.1.
Resultado unittest: **50 ejecutadas; 0 fallos; 0 errores; 0 omitidas**.
Comando base: `.venv-qa\Scripts\python.exe -m unittest discover -s tests -v`. Registro reproducible: `.venv-qa\Scripts\python.exe tests/ejecutar_y_registrar.py`. Se instaló Flask en .venv-qa creado vacío y se repitió la instalación fijada en .venv-clean-final. Log real: EVIDENCIAS/instalacion_limpia.log; versiones exactas en requirements-lock.txt.
Entrada por caso y resultado esperado: definidos por los fixtures y las aserciones de cada función de tests/. Resultado observado: las aserciones finalizaron sin error en los casos marcados APROBADO. El log completo, sin edición de resultados, está en EVIDENCIAS/pruebas_consola.log; JSON por caso en pruebas_resultados.json.
| CP | Prueba ejecutada | Observado |
|---|---|---|
| CP-001 | `test_cierre.TestCierre.test_ausencia_completa_y_parcial` | APROBADO |
| CP-002 | `test_cierre.TestCierre.test_ausencias_entrada_invalida` | APROBADO |
| CP-003 | `test_cierre.TestCierre.test_backup_no_incluye_cambios_sin_confirmar` | APROBADO |
| CP-004 | `test_cierre.TestCierre.test_ciclo_citas_http` | APROBADO |
| CP-005 | `test_cierre.TestCierre.test_concurrencia_dos_solicitudes_http` | APROBADO |
| CP-006 | `test_cierre.TestCierre.test_cookie_y_sesion_desactivada` | APROBADO |
| CP-007 | `test_cierre.TestCierre.test_crud_medico_y_horarios` | APROBADO |
| CP-008 | `test_cierre.TestCierre.test_crud_paciente_y_duplicado` | APROBADO |
| CP-009 | `test_cierre.TestCierre.test_csv_totales_unicode_formulas_y_filtros` | APROBADO |
| CP-010 | `test_cierre.TestCierre.test_demo_documentos_reservados_no_modifica_datos` | APROBADO |
| CP-011 | `test_cierre.TestCierre.test_desactivacion_con_citas_conserva_historial` | APROBADO |
| CP-012 | `test_cierre.TestCierre.test_fechas_extremas_calendario_sin_error_interno` | APROBADO |
| CP-013 | `test_cierre.TestCierre.test_hora_ecuador_con_fecha_utc_diferente` | APROBADO |
| CP-014 | `test_cierre.TestCierre.test_medico_solo_agenda_propia_y_no_scope_nulo` | APROBADO |
| CP-015 | `test_cierre.TestCierre.test_migracion_desde_esquema_anterior` | APROBADO |
| CP-016 | `test_cierre.TestCierre.test_migracion_idempotente_no_pierde_datos` | APROBADO |
| CP-017 | `test_cierre.TestCierre.test_no_elimina_horario_con_citas_activas` | APROBADO |
| CP-018 | `test_cierre.TestCierre.test_paginacion_pacientes_y_citas` | APROBADO |
| CP-019 | `test_cierre.TestCierre.test_permisos_navegacion_y_solicitudes_directas` | APROBADO |
| CP-020 | `test_cierre.TestCierre.test_reset_supervisado_e_invalida_sesion` | APROBADO |
| CP-021 | `test_cierre.TestCierre.test_respaldo_restauracion_ficticia` | APROBADO |
| CP-022 | `test_cierre.TestCierre.test_sesion_csrf_y_logout` | APROBADO |
| CP-023 | `test_cierre.TestCierre.test_sesion_expira_tras_inactividad` | APROBADO |
| CP-024 | `test_cierre.TestCierre.test_turnos_diarios_estados_y_no_asistencia` | APROBADO |
| CP-025 | `test_cierre.TestCierre.test_usuarios_edicion_duplicados_y_ultimo_admin` | APROBADO |
| CP-026 | `test_cierre.TestCierre.test_validacion_backend_no_guarda_entradas_invalidas` | APROBADO |
| CP-027 | `test_plantillas.TestTemplates.test_assets_locales` | APROBADO |
| CP-028 | `test_plantillas.TestTemplates.test_sintaxis_jinja_de_todas_las_paginas` | APROBADO |
| CP-029 | `test_reglas.TestReglas.test_cancelacion_libera_horario` | APROBADO |
| CP-030 | `test_reglas.TestReglas.test_circuito_turno_completado` | APROBADO |
| CP-031 | `test_reglas.TestReglas.test_conflicto_no_debe_aparecer_entre_medicos` | APROBADO |
| CP-032 | `test_reglas.TestReglas.test_esquema_y_claves_foraneas` | APROBADO |
| CP-033 | `test_reglas.TestReglas.test_no_inicia_sin_turno` | APROBADO |
| CP-034 | `test_reglas.TestReglas.test_no_reprograma_cita_con_turno` | APROBADO |
| CP-035 | `test_reglas.TestReglas.test_no_se_puede_generar_turno_en_otro_dia` | APROBADO |
| CP-036 | `test_reglas.TestReglas.test_permite_citas_contiguas` | APROBADO |
| CP-037 | `test_reglas.TestReglas.test_rechaza_cita_pasada` | APROBADO |
| CP-038 | `test_reglas.TestReglas.test_rechaza_duracion_invalida` | APROBADO |
| CP-039 | `test_reglas.TestReglas.test_rechaza_horario_no_disponible` | APROBADO |
| CP-040 | `test_reglas.TestReglas.test_rechaza_superposicion` | APROBADO |
| CP-041 | `test_reglas.TestReglas.test_registrar_cita_correcta` | APROBADO |
| CP-042 | `test_reglas.TestReglas.test_reprogramar_ignorando_la_misma_cita` | APROBADO |
| CP-043 | `test_reglas.TestReglas.test_rol_medico_no_confirma` | APROBADO |
| CP-044 | `test_reglas.TestReglas.test_turno_unico_y_secuencial` | APROBADO |
| CP-045 | `test_web_flask.TestWebFlask.test_bloquear_recepcion_con_un_solo_administrador` | APROBADO |
| CP-046 | `test_web_flask.TestWebFlask.test_csrf_necesario` | APROBADO |
| CP-047 | `test_web_flask.TestWebFlask.test_demo_con_pacientes_existentes` | APROBADO |
| CP-048 | `test_web_flask.TestWebFlask.test_inicio_acceso_y_paginas` | APROBADO |
| CP-049 | `test_web_flask.TestWebFlask.test_permisos_sin_login` | APROBADO |
| CP-050 | `test_web_flask.TestWebFlask.test_precarga_y_reporte_csv` | APROBADO |

## HTTP real y concurrencia
El recorrido tests/recorrido_http_real.py realizó 73 solicitudes por sockets a 127.0.0.1:5001 sobre base ficticia separada: acceso, cambio forzado, CRUD, horarios, citas/cruce, confirmación, reprogramación/cancelación, turno/atención finalizada, no asistencia, permisos, CSV y logout. Registro individual: EVIDENCIAS/http_real.json; descarga real: reporte_ficticio.csv (3 citas en el momento de exportación).
tests/concurrencia_http_real.py envió dos reservas simultáneas por sockets: exactamente una GUARDADA y una RECHAZADA_POR_CRUCE. Registro: concurrencia_http_real.json. La suite incluye además concurrencia por clientes Flask con barrera de hilos y recuento final SQLite.

## Navegador real
Se utilizó el navegador integrado Chromium en 127.0.0.1:5001, con datos ficticios. Capturas JPG auténticas en EVIDENCIAS/. Se comprobaron acceso y redirección forzada; alta de paciente; registro de ausencia; agendamiento y rechazo de cruce; confirmación/reprogramación; edición de usuario; emisión de turno, inicio/finalización de atención y descarga CSV; navegación a horarios, calendario, reportes y auditoría. Detalle de resoluciones y controles en NAVEGADOR.md.
El ingreso de nuevas contraseñas y restablecimiento se comprobó por HTTP automatizado; no se ingresaron nuevas credenciales mediante automatización de navegador. No se afirma que todos los casos de seguridad tengan una captura.

## Datos y recuperación
Se respaldó la base real antes de migrar mediante sqlite3.Connection.backup. La comparación exacta de todas las filas/columnas anteriores pasó después de migrar: EVIDENCIAS/preservacion_datos.json. No se distribuye ese respaldo ni la base real.
test_respaldo_restauracion_ficticia copió con SQLite backup una base ficticia, la restauró a archivo nuevo y comprobó cita, integridad y claves foráneas. Se rechaza sobrescribir destinos. test_migracion_desde_esquema_anterior verifica conservación de registros y hashes desde el esquema sin session_version.

## Límites
Validación ejecutada en el Windows de este equipo y Python 3.12; no equivale a probar todas las versiones de Windows/Python. No se certifica uso clínico productivo. No hubo usuarios reales, prueba de carga prolongada, auditoría externa ni estudio de campo. El respaldo de prueba no reemplaza un plan operativo de recuperación.
