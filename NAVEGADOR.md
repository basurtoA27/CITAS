# Registro de revisión en navegador

Fecha: 18 de noviembre de 2026, Ecuador. Navegador integrado Chromium, contra http://127.0.0.1:5001 y base separada data/qa_evidencias.sqlite3. Los nombres y documentos EVID-* son ficticios. La base de uso normal del puerto 5000 no se utilizó para estos recorridos.

## Acciones y resultados observados

- Inicio con admin inicial: redirección obligatoria a /perfil; captura 02. El cambio de clave y restablecimientos se verificaron por HTTP automatizado, no se automatizó la entrada de nuevas credenciales en navegador.
- Alta de Paciente Ficticio Bruno, documento EVID-0002: aviso de guardado y fila visible; captura 04.
- Consulta de médicos/horarios y registro de ausencia completa del 20/11/2026: nuevo bloqueo 00:00 a 00:00 del día siguiente; captura 07.
- Cita #4 del 19/11 a las 11:00: guardada; segunda solicitud igual: rechazo visible por cruce (09). Confirmación y reprogramación a 11:30: guardada (10).
- Edición de nombre visible de recepción: persistida y registrada en auditoría (15/16).
- Acceso como recepción: menú sin administración y /usuarios denegado con 403 (22). Acceso como médico: menú restringido y /pacientes denegado con 403 (23/24). Separación entre dos médicos se verifica además en unittest.
- Cita #6 del 18/11 a las 22:00, 15 minutos: guardada desde navegador. Emisión de turno 2, inicio de atención y finalización desde Citas: turno Finalizado visible (25–27).
- Reportes de hoy: 2 citas y 2 completadas después de las dos atenciones; captura 28. Descarga real del navegador: reporte_descargado_navegador.csv. El CSV anterior reporte_ficticio.csv corresponde al recorrido HTTP previo y contiene 3 citas en otro rango; no se espera que ambos archivos sean idénticos.
- Cierre de sesión: redirección a login y aviso visible (21).

## Resoluciones

Se revisaron Resumen, Nueva cita, Usuarios, Calendario y Ausencias en 1440×900, 1024×768 y 390×844. responsive.json contiene 15 mediciones DOM reales: ancho solicitado, ancho efectivo y scrollWidth. No se detectó desbordamiento horizontal de la página; las tablas anchas conservan desplazamiento horizontal dentro de su contenedor. Se abrió el menú móvil y se comprobó el formulario de usuarios. Las capturas 17–20 muestran el móvil. La captura de usuarios móvil se recuperó tras un fallo intermitente. Se limitó el ancho del encabezado para conservar títulos largos dentro del panel.

La primera captura de pacientes detectó HTML de paginación dentro del título. Se corrigió y se añadió una aserción de regresión. Durante el recorrido hubo navegación aún en curso y capturas fallidas: se reobservó el estado antes de continuar, sin registrar intentos como éxitos. Los JPG entregados son los archivos efectivamente guardados, sin composición ni generación de imágenes.

## Límites explícitos

Las pruebas completas de alta/edición/desactivación de médicos y pacientes, eliminación protegida de horarios, cambios de contraseña, restablecimiento y permisos POST se ejecutaron por HTTP/unittest; no se afirma que cada variante se repitió en navegador. No se probó un teléfono físico, todos los navegadores, lectores de pantalla ni una auditoría integral de accesibilidad.

Se adjunta el log de consola auténtico pruebas_consola.log y su JSON. No se adjunta una captura de terminal: el navegador no permitió abrir el archivo local del log por su política de URL. No se generó una imagen simulada del resultado.
