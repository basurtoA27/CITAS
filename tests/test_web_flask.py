"""Pruebas HTTP de integración: necesitan pip install -r requirements.txt.
En entornos sin Flask se omiten, pero siguen incluidas para ejecutarse en el PC.
"""
import importlib.util
import re
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

AVAILABLE = importlib.util.find_spec('flask') is not None


@unittest.skipUnless(AVAILABLE,'Flask no está instalado en este entorno')
class TestWebFlask(unittest.TestCase):
    def setUp(self):
        import db
        from app import create_app
        self.tmp=tempfile.TemporaryDirectory()
        self.patch=patch.object(db,'DB_PATH',Path(self.tmp.name)/'integracion.sqlite3')
        self.patch.start()
        db.init_db()
        self.app=create_app()
        self.app.config.update(TESTING=True)
        self.client=self.app.test_client()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def token(self,content):
        match=re.search(rb'name="_csrf" value="([^"]+)"',content)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def signin(self):
        page=self.client.get('/login')
        token=self.token(page.data)
        res=self.client.post('/login',data={'username':'admin','password':'Admin12345!','_csrf':token})
        self.assertEqual(res.status_code,302)
        self.assertIn('/perfil',res.location)
        page=self.client.get('/perfil')
        res=self.client.post('/perfil',data={'old_password':'Admin12345!',
            'new_password':'ClaveNueva123!','repeat_password':'ClaveNueva123!','_csrf':self.token(page.data)})
        self.assertEqual(res.status_code,302)
        self.assertEqual(res.location,'/')
        return self.token(self.client.get('/').data)

    def test_permisos_sin_login(self):
        self.assertIn('/login',self.client.get('/pacientes').location)
        self.assertEqual(self.client.get('/health').json['status'],'ok')

    def test_csrf_necesario(self):
        self.assertEqual(self.client.post('/login',data={'username':'admin','password':'x'}).status_code,400)

    def test_inicio_acceso_y_paginas(self):
        self.signin()
        for page in ('/','/pacientes','/medicos','/citas','/calendario','/turnos','/reportes','/usuarios'):
            with self.subTest(page=page):
                resp=self.client.get(page)
                self.assertEqual(resp.status_code,200,resp.data[:200])

    def test_precarga_y_reporte_csv(self):
        token=self.signin()
        response=self.client.post('/demo/cargar',data={'_csrf':token})
        self.assertEqual(response.status_code,302)
        self.assertIn(b'Valeria Torres',self.client.get('/medicos').data)
        csvresponse=self.client.get('/reportes/exportar.csv?desde=2025-01-01&hasta=2025-12-31')
        self.assertEqual(csvresponse.status_code,200)
        self.assertIn('attachment',csvresponse.headers['Content-Disposition'])

    def test_bloquear_recepcion_con_un_solo_administrador(self):
        import db
        token = self.signin()
        with closing(db.connect()) as conn:
            ident = conn.execute("INSERT INTO users(username,display_name,password_hash,role) VALUES('recepcion','Recepción','fake','recepcion')").lastrowid
        response = self.client.post(f'/usuarios/{ident}/estado', data={'_csrf': token})
        self.assertEqual(response.status_code, 302)
        with closing(db.connect()) as conn:
            self.assertEqual(conn.execute('SELECT active FROM users WHERE id=?', (ident,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT active FROM users WHERE username='admin'").fetchone()[0], 1)

    def test_demo_con_pacientes_existentes(self):
        import db
        token = self.signin()
        with closing(db.connect()) as conn:
            ident = conn.execute("INSERT INTO patients(name,document) VALUES('Paciente previo','PREVIO-001')").lastrowid
        response = self.client.post('/demo/cargar', data={'_csrf': token})
        self.assertEqual(response.status_code, 302)
        with closing(db.connect()) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM appointments WHERE patient_id=?', (ident,)).fetchone()[0], 0)
            documents = [r[0] for r in conn.execute('SELECT p.document FROM appointments a JOIN patients p ON p.id=a.patient_id ORDER BY a.id')]
            self.assertEqual(documents, ['DEMO-0001', 'DEMO-0002', 'DEMO-0003'])

if __name__=='__main__':
    unittest.main()
