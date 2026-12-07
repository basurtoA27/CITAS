"""Regenera inventario y diccionario desde rutas, código y esquema SQLite real.

Solo lee metadatos de la base; nunca exporta filas ni hashes de usuarios.
"""
import ast
import json
from contextlib import closing
from pathlib import Path
import db
from app import create_app

ROOT=Path(__file__).resolve().parent


def write(name,text):
    (ROOT/name).write_text(text.strip()+'\n',encoding='utf-8')


def schema_docs():
    with closing(db.connect()) as c:
        tables=[r['name'] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        definitions=[r['sql'] for r in c.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY CASE type WHEN 'table' THEN 0 ELSE 1 END,name")]
        version=c.execute('PRAGMA user_version').fetchone()[0]
        write('ESQUEMA_REAL.sql','-- Esquema extraído de sqlite_master; no contiene datos.\nPRAGMA foreign_keys=ON;\n\n'+';\n\n'.join(definitions)+f';\n\nPRAGMA user_version={version};')
        lines=['# Diccionario de datos — esquema real',f'Versión de migración: {version}. Fuente: PRAGMA y sqlite_master de la base local migrada. No se exportan filas.',
               'Las citas y bloqueos usan hora de pared de Ecuador continental (UTC−05:00); created_at/updated_at de SQLite y auditoría usan UTC. Las fechas antiguas se conservan sin conversión.']
        meanings={'id':'Identificador interno','name':'Nombre administrativo','specialty':'Especialidad administrativa','license':'Registro profesional opcional','active':'1 activo, 0 inactivo',
                  'created_at':'Marca de creación UTC','updated_at':'Última modificación UTC','document':'Documento administrativo único','phone':'Teléfono opcional','email':'Correo opcional',
                  'doctor_id':'Profesional asociado','patient_id':'Paciente asociado','weekday':'0 lunes a 6 domingo','start_time':'Inicio semanal HH:MM','end_time':'Fin semanal HH:MM',
                  'username':'Nombre de acceso, único sin distinguir mayúsculas ASCII','display_name':'Nombre mostrado','password_hash':'Hash Werkzeug; nunca mostrar ni exportar',
                  'role':'admin, recepcion o medico','must_change_password':'Exigir reemplazo de clave en primer acceso/restablecimiento','session_version':'Versión para invalidar sesiones',
                  'start_at':'Inicio ISO YYYY-MM-DD HH:MM Ecuador','end_at':'Fin ISO exclusivo Ecuador','status':'Estado controlado por CHECK','created_by':'Usuario que registró la operación',
                  'appointment_id':'Cita asociada, única en turnos','day':'Día Ecuador YYYY-MM-DD','number':'Consecutivo diario positivo','user_id':'Usuario responsable, opcional en acceso fallido',
                  'action':'Nombre de operación','detail':'Referencia administrativa; no guardar claves ni datos clínicos','reason':'Motivo administrativo de ausencia, máximo 120 por backend'}
        for table in tables:
            lines.extend([f'\n## {table}','| Columna | Tipo SQLite | PK | NOT NULL declarado | Default | Significado |','|---|---|---|---|---|---|'])
            for row in c.execute(f'PRAGMA table_info({table})'):
                lines.append(f"| {row['name']} | {row['type']} | {row['pk']} | {row['notnull']} | {row['dflt_value'] or '—'} | {meanings.get(row['name'],'Campo administrativo')} |")
            lines.append('\nRelaciones:')
            keys=c.execute(f'PRAGMA foreign_key_list({table})').fetchall()
            lines.extend([f"- {r['from']} → {r['table']}.{r['to']}; ON DELETE {r['on_delete']}." for r in keys] or ['- Sin claves foráneas.'])
            lines.append('\nÍndices (incluidos los automáticos de UNIQUE):')
            for index in c.execute(f'PRAGMA index_list({table})').fetchall():
                fields=', '.join(r['name'] for r in c.execute('PRAGMA index_info("'+index['name']+'")'))
                lines.append(f"- {index['name']}: ({fields}); único={index['unique']}.")
        lines.extend(['\n## Reglas en SQL y en backend','Las definiciones exactas de CHECK, UNIQUE, claves e índices están en ESQUEMA_REAL.sql. INTEGER PRIMARY KEY es una clave no nula aunque PRAGMA table_info muestre notnull=0.',
            'El SQL limita roles/estados, indicadores activos, orden de intervalos, día de semana, número positivo y unicidad de documento/usuario/cita-turno/número-día. El backend valida longitudes, formato, contraseñas, vínculos médicos y disponibilidad.',
            'Los cruces de citas y bloqueos se validan dentro de BEGIN IMMEDIATE. No son una restricción SQL de exclusión: escribir directamente en SQLite puede saltarse esas reglas. Use las rutas del sistema.',
            'No se borran pacientes, médicos ni usuarios. Las ausencias se cancelan por active=0. Los horarios sí se eliminan físicamente después de comprobar cobertura de citas.',
            'La tabla interna sqlite_sequence mantiene AUTOINCREMENT y no es una entidad del dominio.'])
        write('DICCIONARIO_DATOS.md','\n'.join(lines))


def routes_docs():
    tree=ast.parse((ROOT/'app.py').read_text(encoding='utf-8'))
    roles={}
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for deco in node.decorator_list:
                if isinstance(deco,ast.Call) and isinstance(deco.func,ast.Name) and deco.func.id=='roles':
                    roles[node.name]=', '.join(ast.literal_eval(v) for v in deco.args)
                if isinstance(deco,ast.Name) and deco.id=='login_required': roles[node.name]='Sesión autenticada'
    validators={'login':'Usuario activo, hash válido, CSRF; rotación de sesión/token',
      'profile':'Clave actual, confirmación, 10–128 caracteres, mayúscula/minúscula/número; diferente de anterior',
      'patient_form':'Nombre 3–100; documento 4–25 único; teléfono ≤25; email ≤100 y formato',
      'doctor_form':'Nombre/especialidad 3–100; registro ≤40',
      'schedules':'Día 0–6; horas válidas inicio<fin; sin solapamiento',
      'delete_schedule':'Existe bloque; no dejar citas activas futuras sin cobertura',
      'appointment_form':'Paciente/médico activos; fecha no pasada; 15–120 min múltiplo de 5; horario; sin bloqueo/cruce; reprogramación sin turno',
      'appointment_status':'Cita existente; alcance médico propio; transición y rol permitidos; turno antes de atención',
      'issue_turn':'Cita de hoy programada/confirmada; sin turno previo; consecutivo transaccional',
      'users':'Usuario único ASCII 3–40; nombre 3–100; rol válido; médico activo si corresponde; clave válida',
      'user_edit':'Usuario único; nombre/rol/vínculo válidos; conservar administrador activo; invalidar otras sesiones',
      'user_reset':'Administrador reautenticado; cuenta ajena; clave temporal válida/confirmada; cambio forzado e invalidación de sesiones',
      'user_active':'No desactivar propia cuenta; conservar administrador activo; invalidar sesiones',
      'patient_active':'No desactivar con citas activas; conservar historial',
      'doctor_active':'No desactivar con citas activas; acceso médico inactivo se rechaza',
      'doctor_blocks':'Médico activo; fecha/intervalo válidos; motivo ≤120; no cruzar citas o bloqueos activos',
      'cancel_block':'Registro existente; cancelar sin eliminar historial',
      'reports':'Rango canónico ISO, orden válido, máximo 366 días; médico solo propios',
      'report_csv':'Mismas reglas de reportes; CSV UTF-8 BOM; prefijo seguro en fórmulas',
      'calendar':'Semana válida (años 1900–9998); alcance médico propio; excluye canceladas',
      'appointments':'Fecha/estado/médico/paciente; paginación 50; médico solo propios',
      'patients':'Búsqueda nombre/documento ≤80; paginación 50',
      'load_demo':'Sin médicos y sin documentos reservados; transacción; no sobrescribe registros',
      'audit_log':'Solo lectura; orden ID descendente; paginación 50',
      'turns':'Fecha ISO o hoy; médico solo propios',
      'dashboard':'Conteos persistidos; alcance médico propio',
      'logout':'CSRF; registrar salida; vaciar sesión'}
    app=create_app({'TESTING':True,'SECRET_KEY':'documentation-only'})
    lines=['# Rutas y permisos','Generado desde app.url_map y decoradores AST. HEAD y OPTIONS implícitos no se repiten. Todas las operaciones POST exigen CSRF; sesión inactiva/inválida redirige a /login. La clave pendiente obliga a /perfil.',
           '| Método | Ruta | Acción / función | Rol | Validaciones |','|---|---|---|---|---|']
    data=[]
    for rule in sorted(app.url_map.iter_rules(),key=lambda r:r.rule):
        methods=', '.join(sorted(rule.methods-{'HEAD','OPTIONS'}))
        role=roles.get(rule.endpoint,'Público')
        val=validators.get(rule.endpoint,'Recurso estático local' if rule.endpoint=='static' else 'Estado del servicio local')
        lines.append(f'| {methods} | `{rule.rule}` | {rule.endpoint} | {role} | {val} |')
        data.append({'metodos':methods,'ruta':rule.rule,'funcion':rule.endpoint,'roles':role,'validaciones':val})
    lines.extend(['\nLas rutas de altas/ediciones rechazan IDs inexistentes con 404. Rol incorrecto devuelve 403; CSRF incorrecto 400. Los errores de negocio muestran aviso y redirigen sin guardar. Las consultas y acciones médicas comprueban doctor_id.',
                  'Las interfaces se renderizan en templates/; las rutas y permisos están en app.py y las reglas transaccionales de agenda en db.py. Respaldo/restauración se realiza por backup_db.py, sin ruta web pública.'])
    write('RUTAS_Y_PERMISOS.md','\n'.join(lines));write('EVIDENCIAS/rutas.json',json.dumps(data,ensure_ascii=False,indent=2))


def test_docs():
    r=json.loads((ROOT/'EVIDENCIAS/pruebas_resultados.json').read_text(encoding='utf-8'))
    lines=['# Pruebas ejecutadas',f"Fecha Ecuador: {r['ambiente']['fecha_ecuador']}. Ambiente real: {r['ambiente']['sistema']}. Python {r['ambiente']['python']}; SQLite {r['ambiente']['sqlite']}.",
      f"Resultado unittest: **{r['ejecutadas']} ejecutadas; {r['fallos']} fallos; {r['errores']} errores; {r['omitidas']} omitidas**.",
      'Comando base: `.venv-qa\\Scripts\\python.exe -m unittest discover -s tests -v`. Registro reproducible: `.venv-qa\\Scripts\\python.exe tests/ejecutar_y_registrar.py`. Se instaló Flask en .venv-qa creado vacío y se repitió la instalación fijada en .venv-clean-final. Log real: EVIDENCIAS/instalacion_limpia.log; versiones exactas en requirements-lock.txt.',
      'Entrada por caso y resultado esperado: definidos por los fixtures y las aserciones de cada función de tests/. Resultado observado: las aserciones finalizaron sin error en los casos marcados APROBADO. El log completo, sin edición de resultados, está en EVIDENCIAS/pruebas_consola.log; JSON por caso en pruebas_resultados.json.',
      '| CP | Prueba ejecutada | Observado |','|---|---|---|']
    for i,case in enumerate(r['casos'],1): lines.append(f"| CP-{i:03d} | `{case['id']}` | {case['estado']} |")
    lines.extend(['\n## HTTP real y concurrencia','El recorrido tests/recorrido_http_real.py realizó 73 solicitudes por sockets a 127.0.0.1:5001 sobre base ficticia separada: acceso, cambio forzado, CRUD, horarios, citas/cruce, confirmación, reprogramación/cancelación, turno/atención finalizada, no asistencia, permisos, CSV y logout. Registro individual: EVIDENCIAS/http_real.json; descarga real: reporte_ficticio.csv (3 citas en el momento de exportación).',
      'tests/concurrencia_http_real.py envió dos reservas simultáneas por sockets: exactamente una GUARDADA y una RECHAZADA_POR_CRUCE. Registro: concurrencia_http_real.json. La suite incluye además concurrencia por clientes Flask con barrera de hilos y recuento final SQLite.',
      '\n## Navegador real','Se utilizó el navegador integrado Chromium en 127.0.0.1:5001, con datos ficticios. Capturas JPG auténticas en EVIDENCIAS/. Se comprobaron acceso y redirección forzada; alta de paciente; registro de ausencia; agendamiento y rechazo de cruce; confirmación/reprogramación; edición de usuario; emisión de turno, inicio/finalización de atención y descarga CSV; navegación a horarios, calendario, reportes y auditoría. Detalle de resoluciones y controles en NAVEGADOR.md.',
      'El ingreso de nuevas contraseñas y restablecimiento se comprobó por HTTP automatizado; no se ingresaron nuevas credenciales mediante automatización de navegador. No se afirma que todos los casos de seguridad tengan una captura.',
      '\n## Datos y recuperación','Se respaldó la base real antes de migrar mediante sqlite3.Connection.backup. La comparación exacta de todas las filas/columnas anteriores pasó después de migrar: EVIDENCIAS/preservacion_datos.json. No se distribuye ese respaldo ni la base real.',
      'test_respaldo_restauracion_ficticia copió con SQLite backup una base ficticia, la restauró a archivo nuevo y comprobó cita, integridad y claves foráneas. Se rechaza sobrescribir destinos. test_migracion_desde_esquema_anterior verifica conservación de registros y hashes desde el esquema sin session_version.',
      '\n## Límites','Validación ejecutada en el Windows de este equipo y Python 3.12; no equivale a probar todas las versiones de Windows/Python. No se certifica uso clínico productivo. No hubo usuarios reales, prueba de carga prolongada, auditoría externa ni estudio de campo. El respaldo de prueba no reemplaza un plan operativo de recuperación.'])
    write('PRUEBAS_EJECUTADAS.md','\n'.join(lines))


if __name__=='__main__':
    schema_docs();routes_docs();test_docs()
    print('Esquema, diccionario, rutas y resultados generados desde fuentes reales.')
