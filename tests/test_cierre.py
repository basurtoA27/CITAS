"""Aceptación ampliada sobre SQLite temporal; no utiliza la base del usuario."""
import csv
import io
import sqlite3
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import db
import clock_local
from app import create_app
from backup_db import copy_database
from werkzeug.security import generate_password_hash, check_password_hash
from flask import template_rendered


class TestCierre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password='PruebaSegura123!'
        cls.hashed=generate_password_hash(cls.password)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'qa.sqlite3'
        self.patcher=patch.object(db,'DB_PATH',self.path);self.patcher.start()
        db.init_db()
        self.app=create_app({'TESTING':True,'SECRET_KEY':'test-only'})
        self.client=self.app.test_client()
        self.c=db.connect()
        self.c.execute('UPDATE users SET password_hash=?,must_change_password=0 WHERE id=1',(self.hashed,))
        self.d=self.c.execute("INSERT INTO doctors(name,specialty) VALUES('Médico Ficticio Uno','General')").lastrowid
        self.d2=self.c.execute("INSERT INTO doctors(name,specialty) VALUES('Médico Ficticio Dos','General')").lastrowid
        self.p=self.c.execute("INSERT INTO patients(name,document) VALUES('Paciente Ficticio Ñ','QA-0001')").lastrowid
        self.day=clock_local.today()+timedelta(days=2)
        for did in (self.d,self.d2):
            for weekday in range(7):
                self.c.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',(did,weekday,'00:00','23:59'))
        self.reception=self.c.execute("INSERT INTO users(username,display_name,password_hash,role,must_change_password) VALUES('recepcion','Recepción',?,'recepcion',0)",(self.hashed,)).lastrowid
        self.medico=self.c.execute("INSERT INTO users(username,display_name,password_hash,role,doctor_id,must_change_password) VALUES('medico','Médico',?,'medico',?,0)",(self.hashed,self.d)).lastrowid
        self.authenticate(self.client,1)

    def tearDown(self):
        self.c.close();self.patcher.stop();self.tmp.cleanup()

    def authenticate(self,client,uid):
        version=self.c.execute('SELECT session_version FROM users WHERE id=?',(uid,)).fetchone()[0]
        with client.session_transaction() as s: s.update(uid=uid,sv=version,_csrf='qa-token')

    def post(self,path,**data):
        return self.client.post(path,data={'_csrf':'qa-token',**data},follow_redirects=True)

    def appointment(self,hour='09:00',doctor=None):
        return db.save_appointment(self.c,self.p,doctor or self.d,f'{self.day}T{hour}',30,1)

    def test_crud_paciente_y_duplicado(self):
        r=self.post('/pacientes/nuevo',name='Paciente Prueba',document='QA-0002',phone='0990000000',email='prueba@example.invalid')
        self.assertIn(b'guardado correctamente',r.data)
        ident=self.c.execute("SELECT id FROM patients WHERE document='QA-0002'").fetchone()[0]
        self.assertIn(b'Ya existe ese documento',self.post('/pacientes/nuevo',name='Otro Nombre',document='QA-0002').data)
        self.post(f'/pacientes/{ident}/editar',name='Paciente Editado',document='QA-0002')
        self.post(f'/pacientes/{ident}/estado')
        self.assertEqual(self.c.execute('SELECT name,active FROM patients WHERE id=?',(ident,)).fetchone()[:],('Paciente Editado',0))
        self.post(f'/pacientes/{ident}/estado')
        self.assertEqual(self.c.execute('SELECT active FROM patients WHERE id=?',(ident,)).fetchone()[0],1)

    def test_crud_medico_y_horarios(self):
        self.post('/medicos/nuevo',name='Médico Nuevo',specialty='General',license='QA-X')
        ident=self.c.execute("SELECT id FROM doctors WHERE license='QA-X'").fetchone()[0]
        self.post(f'/medicos/{ident}/editar',name='Médico Editado',specialty='Pediatría',license='QA-X')
        path=f'/medicos/{ident}/horarios'
        self.post(path,weekday='1',start_time='08:00',end_time='10:00')
        self.assertIn('superpone',self.post(path,weekday='1',start_time='09:00',end_time='11:00').text)
        self.post(path,weekday='1',start_time='10:00',end_time='12:00')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM schedules WHERE doctor_id=?',(ident,)).fetchone()[0],2)
        self.post(f'/medicos/{ident}/estado')
        self.assertEqual(self.c.execute('SELECT active FROM doctors WHERE id=?',(ident,)).fetchone()[0],0)

    def test_desactivacion_con_citas_conserva_historial(self):
        ident=self.appointment()
        for path in (f'/medicos/{self.d}/estado',f'/pacientes/{self.p}/estado'):
            self.assertIn('pendientes',self.post(path).text)
        self.post(f'/citas/{ident}/estado',status='cancelada')
        self.post(f'/pacientes/{self.p}/estado')
        self.post(f'/medicos/{self.d}/estado')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments WHERE id=?',(ident,)).fetchone()[0],1)

    def test_ciclo_citas_http(self):
        self.post('/citas/nueva',patient_id=self.p,doctor_id=self.d,start_at=f'{self.day}T09:00',duration='30')
        ident=self.c.execute('SELECT id FROM appointments').fetchone()[0]
        self.assertIn('ocupado',self.post('/citas/nueva',patient_id=self.p,doctor_id=self.d,start_at=f'{self.day}T09:15',duration='30').text)
        self.post(f'/citas/{ident}/estado',status='confirmada')
        self.post(f'/citas/{ident}/editar',patient_id=self.p,doctor_id=self.d,start_at=f'{self.day}T10:00',duration='30')
        self.assertTrue(self.c.execute('SELECT start_at FROM appointments').fetchone()[0].endswith('10:00'))
        self.post(f'/citas/{ident}/estado',status='cancelada')
        self.appointment('10:00')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],2)

    def test_ausencia_completa_y_parcial(self):
        path=f'/medicos/{self.d}/ausencias'
        self.assertIn('Ausencia registrada',self.post(path,day=str(self.day),start_time='09:00',end_time='10:00',reason='Actividad administrativa').text)
        self.assertIn('ausencia',self.post('/citas/nueva',patient_id=self.p,doctor_id=self.d,start_at=f'{self.day}T09:30',duration='30').text)
        self.appointment('10:00')
        self.assertIn('citas activas',self.post(path,day=str(self.day)).text)
        ident=self.c.execute('SELECT id FROM doctor_blocks').fetchone()[0]
        self.post(f'/ausencias/{ident}/cancelar');self.appointment('09:00')
        next_day=self.day+timedelta(days=1)
        self.post(path,day=str(next_day))
        with self.assertRaisesRegex(db.BusinessError,'ausencia'):
            db.save_appointment(self.c,self.p,self.d,f'{next_day}T15:00',30,1)

    def test_ausencias_entrada_invalida(self):
        for data in ({'day':'no-fecha'},{'day':str(self.day),'start_time':'10:00'},
                     {'day':str(self.day),'start_time':'11:00','end_time':'10:00'}):
            self.post(f'/medicos/{self.d}/ausencias',**data)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM doctor_blocks').fetchone()[0],0)

    def test_usuarios_edicion_duplicados_y_ultimo_admin(self):
        self.post(f'/usuarios/{self.reception}/editar',username='recepcion_nueva',display_name='Nombre Editado',role='medico',doctor_id=self.d2)
        row=self.c.execute('SELECT username,role,doctor_id FROM users WHERE id=?',(self.reception,)).fetchone()
        self.assertEqual(row[:],('recepcion_nueva','medico',self.d2))
        self.assertIn('ya existe',self.post(f'/usuarios/{self.reception}/editar',username='ADMIN',display_name='Duplicado',role='recepcion').text)
        self.assertIn('administrador activo',self.post('/usuarios/1/editar',username='admin',display_name='Admin',role='recepcion').text)
        self.assertIn('propia cuenta',self.post('/usuarios/1/estado').text)
        self.assertEqual(self.c.execute('SELECT role,active FROM users WHERE id=1').fetchone()[:],('admin',1))

    def test_reset_supervisado_e_invalida_sesion(self):
        other=self.app.test_client();self.authenticate(other,self.reception)
        path=f'/usuarios/{self.reception}/restablecer'
        self.post(path,admin_password='incorrecta',temporary_password='TemporalNueva123!',repeat_password='TemporalNueva123!')
        self.assertEqual(self.c.execute('SELECT must_change_password FROM users WHERE id=?',(self.reception,)).fetchone()[0],0)
        self.post(path,admin_password=self.password,temporary_password='TemporalNueva123!',repeat_password='TemporalNueva123!')
        row=self.c.execute('SELECT * FROM users WHERE id=?',(self.reception,)).fetchone()
        self.assertTrue(check_password_hash(row['password_hash'],'TemporalNueva123!'))
        self.assertEqual(row['must_change_password'],1)
        self.assertIn('/login',other.get('/').location)
        text=' '.join(r[0] for r in self.c.execute('SELECT detail FROM audit'))
        self.assertNotIn('TemporalNueva123!',text);self.assertNotIn(self.hashed,text)

    def test_permisos_navegacion_y_solicitudes_directas(self):
        restricted=['/usuarios','/usuarios/1/editar','/usuarios/1/restablecer','/auditoria',f'/medicos/{self.d}/horarios',f'/medicos/{self.d}/ausencias','/medicos/nuevo']
        for uid in (self.reception,self.medico):
            self.authenticate(self.client,uid)
            self.assertNotIn(b'Usuarios y permisos',self.client.get('/').data)
            for path in restricted:
                self.assertEqual(self.client.get(path).status_code,403,path)
                self.assertIn(self.client.post(path,data={'_csrf':'qa-token'}).status_code,(403,405),path)
        self.assertEqual(self.client.get('/pacientes').status_code,403)
        self.assertEqual(self.client.post('/citas/nueva',data={'_csrf':'qa-token'}).status_code,403)

    def test_medico_solo_agenda_propia_y_no_scope_nulo(self):
        own=self.appointment();other=self.appointment(doctor=self.d2)
        self.authenticate(self.client,self.medico)
        for path in ('/citas','/calendario',f'/reportes?desde={self.day}&hasta={self.day}',f'/reportes/exportar.csv?desde={self.day}&hasta={self.day}'):
            response=self.client.get(path)
            self.assertIn('Ficticio Uno',response.text)
            self.assertNotIn('Ficticio Dos',response.text)
        self.assertEqual(self.client.post(f'/citas/{other}/estado',data={'_csrf':'qa-token','status':'no_asistio'}).status_code,403)
        self.c.execute('UPDATE users SET doctor_id=NULL WHERE id=?',(self.medico,))
        self.assertIn('/login',self.client.get('/citas').location)

    def test_sesion_csrf_y_logout(self):
        self.assertEqual(self.client.post('/pacientes/nuevo',data={'_csrf':'falso'}).status_code,400)
        self.assertEqual(self.client.post('/pacientes/nuevo',data={'_csrf':'inválido'}).status_code,400)
        self.assertEqual(self.client.get('/no-existe').status_code,404)
        r=self.client.get('/')
        self.assertEqual(r.headers['X-Frame-Options'],'DENY')
        self.assertEqual(r.headers['Cache-Control'],'no-store')
        self.post('/logout')
        self.assertIn('/login',self.client.get('/').location)

    def test_turnos_diarios_estados_y_no_asistencia(self):
        ident=self.appointment()
        self.c.execute('UPDATE appointments SET start_at=?,end_at=? WHERE id=?',(f'{clock_local.today()} 09:00',f'{clock_local.today()} 09:30',ident))
        self.post(f'/citas/{ident}/turno')
        self.post(f'/citas/{ident}/turno')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM turns').fetchone()[0],1)
        self.authenticate(self.client,self.reception)
        self.assertIn('médico o administrador',self.post(f'/citas/{ident}/estado',status='en_atencion').text)
        self.authenticate(self.client,self.medico)
        self.post(f'/citas/{ident}/estado',status='en_atencion')
        self.post(f'/citas/{ident}/estado',status='completada')
        self.assertEqual(self.c.execute('SELECT status FROM turns').fetchone()[0],'finalizado')
        another=self.appointment('10:00')
        self.post(f'/citas/{another}/estado',status='no_asistio')
        self.assertEqual(self.c.execute('SELECT status FROM appointments WHERE id=?',(another,)).fetchone()[0],'no_asistio')

    def test_csv_totales_unicode_formulas_y_filtros(self):
        self.c.execute("UPDATE patients SET name='=PRUEBA Ñ' WHERE id=?",(self.p,))
        ident=self.appointment()
        response=self.client.get(f'/reportes/exportar.csv?desde={self.day}&hasta={self.day}')
        self.assertTrue(response.data.startswith(b'\xef\xbb\xbf'))
        rows=list(csv.reader(io.StringIO(response.data.decode('utf-8-sig'))))
        self.assertEqual(len(rows),2);self.assertEqual(rows[1][3],"'=PRUEBA Ñ")
        self.assertEqual(rows[1][0],str(ident));self.assertEqual(rows[1][7],'Programada')
        contexts=[]
        def capture(sender,template,context,**extra): contexts.append(context)
        with template_rendered.connected_to(capture,self.app):
            self.assertEqual(self.client.get(f'/reportes?desde={self.day}&hasta={self.day}').status_code,200)
        self.assertEqual(len(contexts[-1]['rows']),1)
        self.assertEqual(contexts[-1]['summary']['programada'],1)
        self.assertEqual(contexts[-1]['summary']['completada'],0)
        self.assertEqual(self.client.get('/reportes/exportar.csv?desde=2027-01-02&hasta=2027-01-01').status_code,400)

    def test_paginacion_pacientes_y_citas(self):
        self.c.executemany('INSERT INTO patients(name,document) VALUES(?,?)',[(f'Paciente {n:03d}',f'PAGE-{n:03d}') for n in range(305)])
        r=self.client.get('/pacientes?pagina=7');self.assertIn('Página 7 de 7',r.text)
        self.assertIn('306 registros',r.text)
        self.assertNotIn('<nav',r.text.split('<title>')[1].split('</title>')[0])
        self.assertIn('Paciente 304',self.client.get('/pacientes?q=PAGE-304').text)
        self.c.executemany('INSERT INTO appointments(patient_id,doctor_id,start_at,end_at) VALUES(?,?,?,?)',[(self.p,self.d,f'{self.day} 09:00',f'{self.day} 09:30')]*355)
        r=self.client.get('/citas?pagina=8');self.assertIn('Página 8 de 8',r.text);self.assertIn('355 registros',r.text)

    def test_concurrencia_dos_solicitudes_http(self):
        barrier=threading.Barrier(2)
        def attempt(_):
            client=self.app.test_client()
            with client.session_transaction() as s: s.update(uid=1,sv=0,_csrf='concurrente')
            barrier.wait(timeout=5)
            r=client.post('/citas/nueva',data={'_csrf':'concurrente','patient_id':self.p,'doctor_id':self.d,'start_at':f'{self.day}T09:00','duration':'30'},follow_redirects=True)
            return r.status_code, r.text
        with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(attempt,range(2)))
        self.assertTrue(all(r[0]==200 for r in results))
        self.assertEqual(sum('Horario ocupado' in r[1] for r in results),1)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],1)

    def test_respaldo_restauracion_ficticia(self):
        ident=self.appointment()
        backup=Path(self.tmp.name)/'backup.sqlite3';restored=Path(self.tmp.name)/'restaurada.sqlite3'
        copy_database(self.path,backup);copy_database(backup,restored)
        with closing(sqlite3.connect(restored)) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(c.execute('SELECT id FROM appointments').fetchone()[0],ident)
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
        with self.assertRaises(ValueError): copy_database(backup,self.path)

    def test_migracion_idempotente_no_pierde_datos(self):
        ident=self.appointment();db.init_db();db.init_db()
        self.assertEqual(self.c.execute('SELECT id FROM appointments').fetchone()[0],ident)
        self.assertEqual(self.c.execute('PRAGMA user_version').fetchone()[0],2)
        self.assertIn('session_version',[r['name'] for r in self.c.execute('PRAGMA table_info(users)')])

    def test_hora_ecuador_con_fecha_utc_diferente(self):
        class Clock:
            @staticmethod
            def now(tz): return datetime(2026,11,18,2,0,tzinfo=timezone.utc).astimezone(tz)
        with patch.object(clock_local,'datetime',Clock):
            self.assertEqual(clock_local.today().isoformat(),'2026-11-17')
            self.assertEqual(clock_local.now().hour,21)

    def test_migracion_desde_esquema_anterior(self):
        legacy=Path(self.tmp.name)/'anterior.sqlite3'
        with closing(sqlite3.connect(legacy)) as conn:
            schema=db.SCHEMA.split('CREATE TABLE IF NOT EXISTS doctor_blocks')[0]
            schema=schema.replace(' session_version INTEGER NOT NULL DEFAULT 0,\n','')
            conn.executescript(schema)
            conn.execute("INSERT INTO users(username,display_name,password_hash,role) VALUES('anterior','Cuenta anterior','hash-preservado','admin')")
            conn.execute("INSERT INTO patients(name,document) VALUES('Paciente anterior','ANT-001')")
            conn.commit()
        with patch.object(db,'DB_PATH',legacy): db.init_db();db.init_db()
        with closing(sqlite3.connect(legacy)) as conn:
            self.assertEqual(conn.execute('SELECT username,password_hash,session_version FROM users').fetchone(),('anterior','hash-preservado',0))
            self.assertEqual(conn.execute('SELECT document FROM patients').fetchone()[0],'ANT-001')
            self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0],'ok')

    def test_demo_documentos_reservados_no_modifica_datos(self):
        isolated=Path(self.tmp.name)/'demo.sqlite3'
        with patch.object(db,'DB_PATH',isolated):
            db.init_db()
            with closing(db.connect()) as conn:
                conn.execute("INSERT INTO patients(name,document) VALUES('Paciente anterior','DEMO-0001')")
            self.assertFalse(db.demo_seed(1))
            with closing(db.connect()) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM doctors').fetchone()[0],0)
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM patients').fetchone()[0],1)

    def test_cookie_y_sesion_desactivada(self):
        client=self.app.test_client()
        self.authenticate(client,self.reception)
        self.post(f'/usuarios/{self.reception}/estado')
        self.assertIn('/login',client.get('/').location)
        self.post(f'/usuarios/{self.reception}/estado')
        self.assertIn('/login',client.get('/').location)

    def test_sesion_expira_tras_inactividad(self):
        self.client.get('/')
        with patch('itsdangerous.timed.TimestampSigner.get_timestamp',return_value=int(time.time())+3600):
            self.assertIn('/login',self.client.get('/').location)

    def test_backup_no_incluye_cambios_sin_confirmar(self):
        self.c.execute('BEGIN IMMEDIATE')
        self.c.execute("INSERT INTO patients(name,document) VALUES('Sin confirmar','UNCOMMITTED')")
        target=Path(self.tmp.name)/'snapshot.sqlite3'
        copy_database(self.path,target)
        self.c.execute('ROLLBACK')
        with closing(sqlite3.connect(target)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM patients WHERE document='UNCOMMITTED'").fetchone()[0],0)
            self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    def test_fechas_extremas_calendario_sin_error_interno(self):
        for day in ('0001-01-01','9999-12-31','no-fecha'):
            self.assertEqual(self.client.get('/calendario?fecha='+day).status_code,200)

    def test_no_elimina_horario_con_citas_activas(self):
        ident=self.appointment()
        schedule=self.c.execute('SELECT id FROM schedules WHERE doctor_id=? AND weekday=?',(self.d,self.day.weekday())).fetchone()[0]
        self.assertIn('citas activas',self.post(f'/horarios/{schedule}/borrar').text)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM schedules WHERE id=?',(schedule,)).fetchone()[0],1)
        self.post(f'/citas/{ident}/estado',status='cancelada')
        self.post(f'/horarios/{schedule}/borrar')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM schedules WHERE id=?',(schedule,)).fetchone()[0],0)

    def test_validacion_backend_no_guarda_entradas_invalidas(self):
        for path in ('/pacientes/0/editar','/medicos/0/editar','/citas/0/editar'):
            self.assertEqual(self.client.get(path).status_code,404)
            self.assertEqual(self.client.post(path,data={'_csrf':'qa-token'}).status_code,404)
        for data in ({'name':'x','document':'1234'},{'name':'Válido','document':'1'},{'name':'Válido','document':'1234','email':'sin-arroba'}):
            self.post('/pacientes/nuevo',**data)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM patients').fetchone()[0],1)
        for value in ('ayer',f'{self.day}T25:00'):
            self.post('/citas/nueva',patient_id=self.p,doctor_id=self.d,start_at=value,duration='30')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],0)
