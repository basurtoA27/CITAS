# Entrega CitaFácil 2.0

El código conserva Flask, SQLite, Bootstrap local y el diseño azul/turquesa. El ZIP no contiene data/, bases SQLite, claves de sesión ni entornos virtuales. La instalación existente conserva sus datos y su contraseña actual; para una instalación nueva se sigue GUIA_INSTALACION_WINDOWS.md.

## Código y operación

- app.py: 33 reglas de rutas Flask (incluido recurso estático); inventario exacto en RUTAS_Y_PERMISOS.md.
- db.py: esquema, migración 2 y reglas transaccionales; 8 tablas de dominio, detalladas en ESQUEMA_REAL.sql y DICCIONARIO_DATOS.md.
- clock_local.py: reloj Ecuador continental; backup_db.py: copia/restauración a destino nuevo.
- templates/ y static/: interfaz local conservada, nuevas pantallas administrativas y adaptación móvil.
- requirements-lock.txt: versiones exactas instaladas y probadas.

## Resultado comprobado

50 pruebas unittest aprobadas, 0 fallos, 0 errores, 0 omitidas. Se conservaron las 24 anteriores y se agregaron 26. Instalación desde lock en entorno limpio registrada. Además: 73 solicitudes HTTP reales, una prueba adicional de reservas simultáneas por sockets, revisión de navegador con 15 mediciones de tamaño y 28 capturas auténticas.

Los registros de consola/JSON y CSV se adjuntan en EVIDENCIAS/; el esquema y las rutas se generaron desde la base y la aplicación reales. La comparación de todas las filas/columnas anteriores a la migración confirmó su conservación; el respaldo privado permanece en data/ de este equipo y no se distribuye.

## Material para titulación

1. PRUEBAS_EJECUTADAS.md y ACEPTACION.md: resultados, ambiente, entradas, esperado, observado y referencias de pruebas.
2. ESTADO_FUNCIONAL.md y CHANGELOG.md: módulos, cambios, ubicación y límites.
3. MODELO_FUNCIONAL.md: actores, reglas y estados.
4. HISTORIAS_Y_TRAZABILIDAD.md: HU-01 a HU-15 y vínculos a RF/CU/código/pruebas/evidencias.
5. DIAGRAMAS_FUNDAMENTO.md: fuentes de contexto, casos UML, proceso implementado, secuencia, estados, ER y componentes/despliegue.
6. MANUAL_TECNICO.md, MANUAL_USUARIO.md, GUIA_INSTALACION_WINDOWS.md y FLUJO_SUSTENTACION.md.
7. EVIDENCIAS/INDICE.md y NAVEGADOR.md: capturas auténticas y alcance exacto del recorrido visual.

## Límites que no se ocultan

No se realizó investigación de campo del proceso AS-IS, prueba en teléfono físico, auditoría externa ni certificación clínica de producción. Cambio/restablecimiento de contraseña se probó por HTTP, sin automatizar la entrada de nuevas claves en navegador. El log de pruebas es auténtico; no se incluye una captura simulada de terminal. Las variantes CRUD/permisos adicionales verificadas por unittest/HTTP se distinguen de los recorridos de navegador en NAVEGADOR.md.

Los diagramas son fuentes técnicas para preparar la documentación académica, no evidencia de entrevistas o validación docente. No se declara «100% probado».
