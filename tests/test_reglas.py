"""Pruebas de lógica; solo usan la biblioteca estándar de Python.
Ejecutar desde la raíz: python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import db


class TestReglas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patcher = patch.object(db, 'DB_PATH', Path(self.tmp.name) / 'test.sqlite3')
        self.patcher.start()
        self.c = db.connect()
        self.c.executescript(db.SCHEMA)
        self.c.execute("INSERT INTO users(username,display_name,password_hash,role,must_change_password) VALUES('qa','Tester','fake','admin',0)")
        self.doctor = self.c.execute("INSERT INTO doctors(name,specialty) VALUES('Doctor Uno','General')").lastrowid
        self.patient = self.c.execute("INSERT INTO patients(name,document) VALUES('Paciente Demo','123456')").lastrowid
        self.another = self.c.execute("INSERT INTO doctors(name,specialty) VALUES('Doctora Dos','Pediatría')").lastrowid
        self.day = date.today() + timedelta(days=5)
        self.c.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',
                       (self.doctor,self.day.weekday(),'09:00','12:00'))
        self.base=f'{self.day.isoformat()}T09:00'

    def tearDown(self):
        self.c.close()
        self.patcher.stop()
        self.tmp.cleanup()

    def make(self, when=None, duration=30, doctor=None):
        return db.save_appointment(self.c,self.patient,doctor or self.doctor,when or self.base,duration,1)

    def test_esquema_y_claves_foraneas(self):
        tables={r['name'] for r in self.c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({'users','patients','doctors','schedules','appointments','turns','audit'}<=tables)
        self.assertEqual(self.c.execute('PRAGMA foreign_keys').fetchone()[0],1)

    def test_registrar_cita_correcta(self):
        ident=self.make()
        row=self.c.execute('SELECT * FROM appointments WHERE id=?',(ident,)).fetchone()
        self.assertEqual(row['start_at'][-5:],'09:00')
        self.assertEqual(row['end_at'][-5:],'09:30')
        self.assertEqual(row['status'],'programada')

    def test_rechaza_superposicion(self):
        self.make()
        with self.assertRaisesRegex(db.BusinessError,'ocupado'):
            self.make(f'{self.day.isoformat()}T09:15')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],1)

    def test_permite_citas_contiguas(self):
        self.make()
        self.make(f'{self.day.isoformat()}T09:30')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],2)

    def test_rechaza_horario_no_disponible(self):
        with self.assertRaisesRegex(db.BusinessError,'dentro de un horario'):
            self.make(f'{self.day.isoformat()}T08:30')
        with self.assertRaisesRegex(db.BusinessError,'dentro de un horario'):
            self.make(f'{self.day.isoformat()}T11:45')

    def test_rechaza_duracion_invalida(self):
        with self.assertRaisesRegex(db.BusinessError,'duración'):
            self.make(duration=13)

    def test_rechaza_cita_pasada(self):
        old=(datetime.now()-timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        with self.assertRaisesRegex(db.BusinessError,'pasado'):
            self.make(old)

    def test_cancelacion_libera_horario(self):
        ident=self.make()
        db.change_status(self.c,ident,'cancelada',1,'recepcion')
        self.make()
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],2)

    def test_reprogramar_ignorando_la_misma_cita(self):
        ident=self.make()
        db.save_appointment(self.c,self.patient,self.doctor,
                            f'{self.day.isoformat()}T10:00',30,1,ident)
        row=self.c.execute('SELECT start_at FROM appointments WHERE id=?',(ident,)).fetchone()
        self.assertTrue(row['start_at'].endswith('10:00'))

    def test_no_se_puede_generar_turno_en_otro_dia(self):
        ident=self.make()
        with self.assertRaisesRegex(db.BusinessError,'día de la cita'):
            db.create_turn(self.c,ident,1,date.today())

    def test_turno_unico_y_secuencial(self):
        first=self.make()
        second=self.make(f'{self.day.isoformat()}T09:30')
        self.assertEqual(db.create_turn(self.c,first,1,self.day)[1],1)
        self.assertEqual(db.create_turn(self.c,second,1,self.day)[1],2)
        with self.assertRaisesRegex(db.BusinessError,'ya tiene un turno'):
            db.create_turn(self.c,first,1,self.day)

    def test_no_inicia_sin_turno(self):
        ident=self.make()
        with self.assertRaisesRegex(db.BusinessError,'Emita un turno'):
            db.change_status(self.c,ident,'en_atencion',1,'admin')

    def test_circuito_turno_completado(self):
        ident=self.make()
        db.create_turn(self.c,ident,1,self.day)
        db.change_status(self.c,ident,'en_atencion',1,'medico')
        db.change_status(self.c,ident,'completada',1,'medico')
        turn=self.c.execute('SELECT status FROM turns WHERE appointment_id=?',(ident,)).fetchone()
        self.assertEqual(turn['status'],'finalizado')
        with self.assertRaises(db.BusinessError):
            db.change_status(self.c,ident,'cancelada',1,'admin')

    def test_rol_medico_no_confirma(self):
        ident=self.make()
        with self.assertRaisesRegex(db.BusinessError,'rol'):
            db.change_status(self.c,ident,'confirmada',1,'medico')

    def test_no_reprograma_cita_con_turno(self):
        ident=self.make()
        db.create_turn(self.c,ident,1,self.day)
        with self.assertRaisesRegex(db.BusinessError,'turno emitido'):
            db.save_appointment(self.c,self.patient,self.doctor,
                                f'{self.day.isoformat()}T10:00',30,1,ident)

    def test_conflicto_no_debe_aparecer_entre_medicos(self):
        self.c.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',
                       (self.another,self.day.weekday(),'09:00','12:00'))
        self.make()
        self.make(doctor=self.another)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0],2)


if __name__=='__main__':
    unittest.main()
