# CitaFácil 2.0 — 18 de noviembre de 2026

| Archivo | Cambio y razón | Verificación |
|---|---|---|
| db.py | Migración aditiva 2: session_version y doctor_blocks; conserva tablas y registros. Bloqueos y reservas serializados por BEGIN IMMEDIATE. Precarga comprueba documentos reservados dentro de transacción. | Migración desde esquema antiguo e idempotencia; concurrencia; ausencias; preservacion_datos.json |
| app.py | Edición de usuarios, restablecimiento supervisado, invalidación de sesiones, auditoría de lectura. Corrección de alcance médico nulo, permisos de recepción, paginación, fechas extremas y errores de SQLite. | tests/test_cierre.py y recorrido HTTP real |
| clock_local.py | Reloj Ecuador continental UTC−05:00 independiente de la configuración horaria del SO. | Test con UTC del día siguiente |
| backup_db.py | Copia consistente mediante API backup; comprobación de integridad; restauración a archivo nuevo sin sobrescritura. | Respaldo/restauración sobre SQLite ficticia |
| templates/ | Pantallas de ausencias, edición/restablecimiento, auditoría y paginación; autocompletado de usuarios; títulos corregidos durante QA visual. | Sintaxis Jinja, HTTP y capturas auténticas |
| static/ | Menú móvil con estado expandido y Escape; navegación oculta fuera del foco cuando está cerrada; reduced-motion; contraste de textos secundarios. | Revisión real de tamaños y menú móvil |
| INICIAR_* | Se mantiene ejecución local/offline una vez instalado Flask; muestra PORT configurado. | Arranque real Windows; script Linux conservado, no ejecutado en este cierre |
| requirements-lock.txt | Dependencias exactas observadas en entorno virtual limpio. | pip check y registro de ambiente |
| tests/ | Se conservan todas las pruebas previas y se añaden aceptación, concurrencia, migración, recuperación y recorridos HTTP por sockets. | PRUEBAS_EJECUTADAS.md y log sin omisiones |
| generar_documentacion.py | Extrae esquema real, PRAGMA, rutas Flask y resultados reales para evitar documentación inventada. | ESQUEMA_REAL.sql, diccionario e inventario |

Se mantuvieron Flask, SQLite, Bootstrap local, idioma español, paleta azul/turquesa y ejecución en 127.0.0.1. No se añadieron servicios externos ni módulos clínicos. El respaldo previo permanece únicamente en data/ del equipo y queda excluido del ZIP.
