# Matriz manual para la tesis — CitaFácil

Esta plantilla conserva espacios para la validación independiente del estudiante. Los resultados técnicos ya ejecutados por Codex están en PRUEBAS_EJECUTADAS.md; no confundir los campos pendientes de esta plantilla con el resultado de la suite.

Se incluyen pruebas automáticas en `tests/`, más esta matriz para documentar las pruebas **manuales realizadas por el estudiante**. No rellenar resultados sin ejecutar el caso.

| ID | Caso de prueba | Resultado esperado | Resultado observado | Estado | Evidencia |
|---|---|---|---|---|---|
| CP-01 | Ingresar con usuario y contraseña correctos | Solicita cambiar la clave inicial y habilita el sistema | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-02 | Ingresar con contraseña incorrecta | Muestra error y no permite el acceso | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-03 | Registrar un paciente válido | Paciente visible en la tabla | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-04 | Registrar dos pacientes con igual documento | Rechaza el segundo registro | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-05 | Configurar horarios superpuestos para un médico | Rechaza el segundo horario | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-06 | Agendar cita dentro de horario disponible | Guarda la cita | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-07 | Agendar segunda cita superpuesta, mismo médico | Rechaza reserva e informa conflicto | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-08 | Agendar citas contiguas, mismo médico | Permite ambas | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-09 | Agendar cita fuera de horario | Rechaza la reserva | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-10 | Reprogramar cita sin turno | Guarda nueva hora si está disponible | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-11 | Cancelar cita y usar su intervalo | Permite nueva cita en ese intervalo | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-12 | Emitir turno en fecha distinta a cita | Rechaza emisión | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-13 | Emitir turno dos veces para la misma cita | Rechaza duplicado | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-14 | Iniciar y completar una atención con turno | Sincroniza estado de cita y de turno | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-15 | Entrar como médico a citas de otro médico | Bloquea acceso y filtra la agenda | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-16 | Exportar reporte de un período válido | Descarga CSV con cabeceras y filas de ese rango | Pendiente de ejecutar en PC | Pendiente | Captura por adjuntar |
| CP-17 | Enviar formulario sin token CSRF | Devuelve error HTTP 400 | Pendiente de ejecutar en PC | Pendiente | Registro por adjuntar |

**Ambiente de prueba a completar:** Equipo: ______ · SO: ______ · Python: ______ · Navegador: ______ · Fecha: ______ · Evaluador: ______.

**Indicador sugerido para evidencia de tesis:** tasa de casos aprobados = (casos aprobados / casos ejecutados) × 100. No afirmar porcentajes hasta contar con resultados ejecutados.
