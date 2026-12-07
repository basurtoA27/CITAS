# Instalación y recuperación en Windows 10/11

## Instalación limpia

1. Instalar Python 3.10 o posterior desde el proveedor oficial, con PATH habilitado. El cierre se ejecutó realmente con Python 3.12.14 en Windows; las otras versiones no se certifican por esta prueba.
2. Extraer CitaFacil_Final.zip en una carpeta propia. No requiere MySQL ni XAMPP.
3. Abrir PowerShell dentro de Tesis_Angel_Consultorio y ejecutar:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

También puede usar INICIAR_WINDOWS.bat; instala desde requirements-lock.txt cuando Flask no está disponible. requirements-lock.txt registra las versiones exactas probadas. Se necesita internet para la primera instalación; después no se solicitan recursos remotos.

4. Visitar http://127.0.0.1:5000. Solo en una base nueva se crea admin / Admin12345!; cambiar la clave al primer ingreso. En una base ya utilizada conserve su usuario y clave actuales. El campo Usuario espera el nombre de cuenta, no el correo.
5. Detener con Ctrl+C en la consola donde arrancó. No eliminar data/ para recuperar una clave.

## Actualizar una instalación existente

Detener CitaFácil, hacer un respaldo, copiar el código actualizado conservando data/ y ejecutar app.py. La migración 2 crea doctor_blocks y añade users.session_version si falta; conserva todas las filas existentes. No ejecutar ESQUEMA_REAL.sql sobre una base con tablas ya creadas: es una descripción/reconstrucción de esquema vacío para documentación.

Las fechas administrativas nuevas usan Ecuador continental (UTC−05:00), aunque Windows tenga otra zona. Las marcas SQLite de creación/auditoría son UTC y están etiquetadas. No se convierten fechas históricas automáticamente: si antes se trabajó en otra zona, revisar esos registros antes de usarlos.

## Respaldar sin copiar archivos abiertos

La API SQLite backup produce una instantánea consistente aun con el servidor abierto. El destino debe ser nuevo:

```powershell
.\.venv\Scripts\python.exe backup_db.py data\consultorio.sqlite3 respaldos\consultorio_20261118.sqlite3
```

El comando comprueba integridad y claves foráneas. Guardar la copia en un medio protegido; no compartirla junto con el código. Si decide copiar manualmente el archivo, detener antes el servidor y no mantener transacciones abiertas.

## Restaurar con revisión previa

```powershell
.\.venv\Scripts\python.exe backup_db.py respaldos\consultorio_20261118.sqlite3 data\restaurada.sqlite3
$env:CONSULTORIO_DB = "$PWD\data\restaurada.sqlite3"
$env:PORT = '5002'
.\.venv\Scripts\python.exe app.py
```

Revisar la copia en http://127.0.0.1:5002. Este procedimiento no sobrescribe la base original. Para usarla de forma definitiva, detener ambos servidores y conservar la variable CONSULTORIO_DB apuntando a la copia verificada, o realizar una sustitución manual respaldando primero ambos archivos. Cerrar PowerShell elimina las variables de esa sesión. Las contraseñas en la copia son las del momento del respaldo.

## Demostración aislada

No utilice datos reales. Para una base vacía independiente:

```powershell
$env:CONSULTORIO_DB = "$PWD\data\demostracion_nueva.sqlite3"
$env:CONSULTORIO_SECRET_FILE = "$PWD\data\.demo_secret"
$env:PORT = '5001'
.\.venv\Scripts\python.exe app.py
```

La precarga agrega 2 médicos, 20 horarios semanales, 3 pacientes y 3 citas futuras. Rechaza bases con médicos o documentos DEMO-0001/0002/0003. No altera registros anteriores. Para repetir el recorrido tests/recorrido_http_real.py, usar tests/servidor_evidencias.py con una base QA nueva; si ya existe, renombrarla conservándola antes de arrancar, nunca reutilizar la base real para ese script.

## Problemas frecuentes

- Python abre Microsoft Store: instalar Python y usar py -3, o la ruta completa de un intérprete válido.
- Flask ausente: instalar requirements-lock.txt dentro de .venv, sin mezclar intérpretes.
- Puerto ocupado: configurar `$env:PORT='5002'` y abrir ese puerto. No terminar procesos ajenos.
- Usuario incorrecto: usar el nombre creado; no el email de un paciente. Tras cambiar clave, la inicial deja de servir.
- Olvido de clave: otro administrador puede restablecerla reautenticándose. Se fuerza un nuevo cambio y se invalidan sesiones antiguas. El único administrador sin acceso necesita soporte local asistido; no hay restablecimiento por correo.
- Base ocupada: esperar y reintentar; la aplicación usa timeout de 15 segundos y transacciones breves.
- Sin horas disponibles: configurar horario semanal y revisar ausencias. Una ausencia con citas activas se rechaza hasta resolverlas.

Ejecutar el servidor solo en 127.0.0.1. Este prototipo no se entrega como servicio clínico de producción.
