# Manual de usuario — CitaFácil

## 1. Ingreso inicial

Abra la aplicación en `http://127.0.0.1:5000`. Ingrese con `admin` / `Admin12345!`. Por seguridad, el primer acceso obliga a crear una contraseña nueva: mínimo 10 caracteres, con al menos una mayúscula, una minúscula y un número. El sistema protege la sesión y permite cerrar el acceso desde la esquina superior derecha.

## 2. Preparar la demostración

En el resumen del administrador seleccione **Cargar datos de demostración**: se registran dos profesionales, sus bloques de atención de lunes a viernes (08:00 a 13:00 y 14:00 a 18:00), tres pacientes ficticios y tres citas futuras. Si ya existen médicos, no se agregan datos para evitar duplicados. También se puede hacer todo manualmente en el orden: Médicos → Horarios → Pacientes → Citas.

## 3. Registrar pacientes

En **Pacientes**, pulse **Agregar paciente**. Introduzca nombres, documento, teléfono y correo opcional. El documento es único. Puede buscar por nombre/documento, editar datos o desactivar una ficha que no tenga citas pendientes. No se registran diagnósticos ni datos clínicos.

## 4. Registrar médicos y disponibilidad

Entre a **Médicos → Agregar médico** (solo administrador). Registre nombre, especialidad y código de registro si corresponde. Después, pulse **Horarios** junto al profesional, seleccione día, inicio y fin de un bloque. Por ejemplo, lunes 09:00–13:00. Se pueden definir varios bloques en un mismo día, siempre que no se superpongan.

## 5. Programar una cita

Vaya a **Citas → Agendar cita**, elija paciente, médico, fecha/hora y duración. Pulse **Crear cita**. Si la hora está ocupada o fuera de la disponibilidad médica, la pantalla mostrará el motivo y no guardará la reserva. La nueva cita aparece en la lista y en el calendario semanal.

Para **reprogramar**, use el botón correspondiente en una cita Programada o Confirmada sin turno emitido. Para **cancelar** o **confirmar**, use el selector **Cambiar estado** y pulse **Aplicar**.

## 6. Emitir turnos de atención

En **Turnos**, aparecen las citas correspondientes al día actual que aún no tienen número. Pulse **Emitir turno** cuando el paciente llegue. El sistema asigna 1, 2, 3, etc. en orden de emisión para ese día; el contador comienza otra vez al día siguiente.

En **Citas**, el médico o administrador puede pasar una cita con turno a **En atención** y, después, a **Completada**. El estado del turno se actualiza automáticamente. Si el paciente no se presenta, use **No asistió**.

## 7. Consultar el calendario y reportes

**Calendario:** permite avanzar/retroceder semanas o buscar una fecha. Muestra las citas organizadas por día, incluidas completadas y no asistencia, excluyendo canceladas.

**Reportes:** seleccione fechas `desde` y `hasta` (máximo un año), consulte conteos y detalle, y pulse **Exportar CSV**. Puede abrir el archivo con Microsoft Excel. Los médicos solo ven citas de su propia agenda vinculada.

## 8. Roles de acceso

| Funcionalidad | Administrador | Recepción | Médico |
|---|---|---|---|
| Registrar pacientes | Sí | Sí | No |
| Registrar médicos y horarios | Sí | Solo consulta de médicos | No |
| Programar/reprogramar y cancelar citas | Sí | Sí | No |
| Emitir turnos | Sí | Sí | No |
| Iniciar atención | Sí | No | Sí, únicamente sus pacientes |
| Completar atención | Sí | No | Sí, únicamente sus pacientes |
| Consultar agenda y reportes | Sí | Sí | Solo propios |
| Administrar cuentas | Sí | No | No |

Para crear usuarios entre en **Usuarios y permisos**. Los usuarios con rol Médico deben vincularse a un profesional creado previamente. Cada nueva cuenta tendrá que actualizar su clave en el primer inicio.

## 9. Seguridad y uso de datos

Solo se deben usar datos ficticios en una exposición o defensa de tesis. Nunca almacene historias clínicas, recetas o diagnósticos en el sistema: no forma parte de su propósito ni de su alcance. Los respaldos deben estar en almacenamiento protegido.

## 10. Ausencias y bloqueos (versión 2.0)

En Médicos → Ausencias, indique fecha y, opcionalmente, ambas horas. Sin horas bloquea el día completo. Si ya existen citas activas en ese intervalo, primero reprogramarlas o cancelarlas expresamente. El sistema rechaza el bloqueo sin modificar las citas. Cancelar una ausencia conserva su historial. Captura auténtica: EVIDENCIAS/07_ausencias.jpg.

## 11. Editar usuarios y restablecer claves

En Usuarios y permisos → Editar puede cambiar nombre, nombre de acceso, rol y médico asociado. No se permite dejar el sistema sin un administrador activo ni desactivar su propia cuenta. Los cambios invalidan las otras sesiones de la cuenta modificada. Para una clave olvidada use Restablecer clave sobre una cuenta ajena: confirme su contraseña de administrador e introduzca/repite una clave temporal. Comuníquela personalmente; el usuario deberá cambiarla al ingresar. No se muestran hashes ni se envían correos. Capturas 14 y 15 de EVIDENCIAS/.

## 12. Auditoría, paginación y recuperación

Solo el administrador ve Registro de auditoría, consulta de lectura con marcas UTC. Pacientes y Citas muestran 50 registros por página; Anterior/Siguiente conserva filtros y búsqueda. Los reportes no recortan sus resultados al límite de la lista de citas. Las tablas anchas se desplazan dentro del panel en móvil; abra el menú con ☰ y ciérrelo con Escape.

Para respaldo/restauración use GUIA_INSTALACION_WINDOWS.md y backup_db.py. No elimine la base activa. Evidencias auténticas, condiciones de ejecución y límites: NAVEGADOR.md, PRUEBAS_EJECUTADAS.md y EVIDENCIAS/INDICE.md.
