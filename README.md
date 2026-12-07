# CitaFácil — Sistema web para la gestión de citas y turnos

**Proyecto de tesis de Desarrollo de Software · Convocatoria 11 · Prototipo académico local**

Título de la propuesta: **Desarrollo de un sistema web para la gestión de citas y turnos de atención en pequeños consultorios médicos.**

El sistema ayuda a recepción y al personal médico a registrar pacientes, definir disponibilidad, programar/reprogramar/cancelar citas sin superposición, emitir turnos y consultar reportes administrativos. Es un proyecto de complejidad intermedia, diseñado para correr en una computadora corriente sin servidor de base de datos externo.

## Cierre técnico 2.0 — 18 de noviembre de 2026

Consulte [ESTADO_FUNCIONAL.md](ESTADO_FUNCIONAL.md) para distinguir lo implementado, probado y limitado. Los resultados reales y las evidencias están en [PRUEBAS_EJECUTADAS.md](PRUEBAS_EJECUTADAS.md) y EVIDENCIAS/. No se afirma certificación de producción clínica.

- [Instalación Windows, actualización y recuperación](GUIA_INSTALACION_WINDOWS.md).
- [Rutas y permisos](RUTAS_Y_PERMISOS.md), [esquema SQL real](ESQUEMA_REAL.sql) y [diccionario](DICCIONARIO_DATOS.md).
- [Modelo funcional](MODELO_FUNCIONAL.md), [historias y trazabilidad](HISTORIAS_Y_TRAZABILIDAD.md) y [fundamentos de diagramas](DIAGRAMAS_FUNDAMENTO.md).
- [Guion de sustentación](FLUJO_SUSTENTACION.md), [cambios](CHANGELOG.md) y [revisión de navegador](NAVEGADOR.md).

Se añadieron edición/restablecimiento supervisado de usuarios, ausencias por fecha, auditoría de consulta y paginación de pacientes/citas. La migración 2 conserva registros. Las horas administrativas nuevas son Ecuador continental UTC−05:00; las marcas de creación y auditoría SQLite son UTC. Las fechas antiguas no se convierten automáticamente.

## Instalar y ejecutar en Windows (recomendado)

1. Instale **Python 3.10 o posterior**, desde https://www.python.org/downloads/ . En Windows active **Add python.exe to PATH**.
2. Descomprima todo el archivo `.zip` en una carpeta (por ejemplo `Documentos\Tesis_Angel_Consultorio`).
3. Haga doble clic en **`INICIAR_WINDOWS.bat`**. La primera vez necesita internet para instalar Flask. El script crea `.venv` automáticamente. Una vez instalado, el sistema puede funcionar sin internet.
4. Abra **http://127.0.0.1:5000** en Chrome, Edge, Firefox u otro navegador.
5. Primer acceso: **usuario `admin` / clave `Admin12345!`**. Cambie obligatoriamente la contraseña después del primer ingreso.
6. En el panel inicial, use **"Cargar datos de demostración"** para agregar información ficticia (solo si todavía no registró médicos ni documentos reservados DEMO-0001/0002/0003). También puede agregar los datos manualmente.
7. Para detener la aplicación, vuelva a la ventana de comandos y presione `Ctrl+C`.

Si Windows muestra una advertencia al ejecutar el `.bat`, puede abrir PowerShell en la carpeta y ejecutar los comandos manuales de abajo. No se requiere instalar MySQL, XAMPP ni configurar servidores.

## Instalación manual en cualquier sistema

```bash
python -m venv .venv
```

**Windows, PowerShell:**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe app.py
```

**Linux / macOS:**

```bash
source .venv/bin/activate
pip install -r requirements-lock.txt
python app.py
```

En Linux o macOS también puede ejecutar `./INICIAR_MAC_LINUX.sh` (se requiere Python 3.10+ y el módulo `venv`).

## Módulos terminados en el código fuente

| Módulo | Funcionalidad |
|---|---|
| Acceso | Login seguro con contraseñas hasheadas, sesión, cambio obligatorio de clave inicial y roles `admin`, `recepcion`, `medico` |
| Pacientes | Alta, edición, consulta, búsqueda y desactivación controlada |
| Médicos | Alta, edición, consulta y desactivación controlada |
| Horarios | Definición de bloques semanales para cada médico; sin solapamientos de disponibilidad |
| Citas | Alta, reprogramación, confirmación, cancelación, no asistencia, atención y finalización; controles de agenda |
| Calendario | Vista semanal para revisar citas y profesionales |
| Turnos | Emisión el día de la cita, numeración diaria consecutiva, estado sincronizado con atención |
| Reportes | Conteos por estado, período de consulta y exportación CSV legible por Excel |
| Administración | Cuentas, edición, vínculo médico, bloqueo, restablecimiento supervisado y auditoría |
| Ausencias | Bloqueos por fecha o intervalo; rechaza conflictos con citas activas sin cancelarlas |

## Alcance excluido

No contiene historias clínicas, diagnósticos, recetas, pagos, facturación, reservas públicas, integración con WhatsApp, inteligencia artificial, aplicación móvil ni notificaciones. La propuesta es un **prototipo de uso interno**, no un sistema clínico validado para producción. No ingrese datos personales reales de pacientes para demostraciones.

## Reglas importantes

- Las citas se crean en el minuto actual o futuro de Ecuador continental y dentro de un único bloque horario de un médico activo.
- Cada médico no puede tener dos citas activas superpuestas en el tiempo. Dos citas contiguas, que no se solapan, sí se permiten.
- Cancelar una cita libera su intervalo. Una cita con turno emitido ya no puede reprogramarse.
- Recepción genera los turnos solamente el día de la cita; el personal médico puede iniciar y completar la atención correspondiente.
- No hay eliminación física de pacientes, médicos o cuentas: se pueden desactivar, preservando la integridad del historial.
- La aplicación escucha **exclusivamente en `127.0.0.1`**, por lo que no se expone a otros equipos de la red.

## Archivos principales

```text
Tesis_Angel_Consultorio/
├── app.py                    # Rutas, sesiones, roles, validaciones HTTP, reportes
├── db.py                     # SQLite, estructura de tablas, reglas de negocio y transacciones
├── requirements.txt          # Flask
├── INICIAR_WINDOWS.bat       # Inicio para Windows
├── INICIAR_MAC_LINUX.sh      # Inicio para Linux/macOS
├── templates/                # 16 plantillas Jinja/HTML
├── static/                   # CSS, Bootstrap 5.3.6 local y JavaScript local
├── tests/                    # Pruebas unitarias y de integración
├── MANUAL_USUARIO.md
├── MANUAL_TECNICO.md
├── CASOS_DE_PRUEBA.md
└── data/                     # Creada automáticamente al iniciar; DB y clave de sesión
```

## Probar los módulos

Después de instalar Flask:

```bash
python -m unittest discover -s tests -v
```

La batería incluye reglas, ausencias, concurrencia, recuperación, migración, sesiones, permisos y endpoints HTTP. Consulte el resultado exacto de este cierre en PRUEBAS_EJECUTADAS.md. Para validar el proyecto como tesis, ejecute las pruebas en su propia computadora y documente sus resultados reales (capturas, fecha, ambiente, esperado y obtenido).

## Respaldo de datos

La base está en `data/consultorio.sqlite3` y se crea al ejecutar por primera vez. Para respaldarla, **detenga el sistema** y copie el archivo `consultorio.sqlite3` a otro directorio seguro. No suba a Git ni comparta bases con información de pacientes. El directorio `.venv/` no necesita incluirse en la copia.

## Problemas frecuentes

- **`python` no se reconoce:** reinstale Python y active la opción de agregarlo a PATH; también puede usar `py -3`.
- **`No module named flask`:** ejecute `INICIAR_WINDOWS.bat` o instale las dependencias desde `requirements.txt` dentro de `.venv`.
- **No abre `127.0.0.1:5000`:** mantenga abierta la consola, revise el error e intente cerrar otras aplicaciones que usan el puerto 5000. Puede iniciar con `set PORT=5001` en `cmd` antes de `python app.py`.
- **No aparecen horas disponibles:** el administrador debe registrar horarios para el médico antes de crear la cita.
- **Se perdió una contraseña:** otro administrador puede restablecerla desde Usuarios, confirmando su propia clave. Si se pierde el único administrador, haga copia de la BD y realice una recuperación asistida local. No elimine la base de datos para recuperar la contraseña.

## Compatibilidad y límites

Python 3.10–3.13, Windows 10/11, Linux o macOS con Python 3.10+. SQLite viene con Python. Bootstrap se incluye como archivo estático y no requiere CDN. Flask se instala con `pip` la primera vez; las versiones exactas probadas están en requirements-lock.txt. requirements.txt conserva el rango de compatibilidad `>=3.0,<4.0`.

Este proyecto se entrega como **implementación académica lista para instalar y validar localmente**, no como despliegue hospitalario o servicio comercial auditado.
