"""Recorrido reproducible por sockets HTTP contra servidor_evidencias.py.

Solo usa el puerto 5001 y una base QA. Requiere QA recién creada.
La salida no contiene contraseñas ni cookies.
"""
import csv
import io
import json
import re
import sys
from datetime import timedelta
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from clock_local import today, now

BASE='http://127.0.0.1:5001'
OUT=ROOT/'EVIDENCIAS'
records=[]


class Client:
    def __init__(self):
        self.opener=build_opener(HTTPCookieProcessor(CookieJar()))
        self.csrf=''

    def request(self,path,data=None,expected=200,contains=None):
        if data is not None: data=urlencode({'_csrf':self.csrf,**data}).encode()
        try:
            with self.opener.open(BASE+path,data=data,timeout=15) as response:
                status=response.status;body=response.read();url=response.url
        except HTTPError as error:
            status=error.code;body=error.read();url=error.url
        text=body.decode('utf-8-sig')
        match=re.search(r'name="_csrf" value="([^"]+)"',text)
        if match: self.csrf=match.group(1)
        assert status==expected,(path,status,expected)
        if contains: assert contains in text,(path,contains)
        records.append({'method':'POST' if data else 'GET','path':path,'expected':expected,'observed':status,'assertion':contains or 'HTTP esperado','result':'APROBADO'})
        return text,url

    def login(self,username,password):
        self.request('/login')
        return self.request('/login',{'username':username,'password':password})


def run():
    c=Client();_,url=c.login('admin','Admin12345!');assert url.endswith('/perfil')
    _,url=c.request('/citas');assert url.endswith('/perfil')
    c.request('/perfil',{'old_password':'Admin12345!','new_password':'Sustentacion2026!','repeat_password':'Sustentacion2026!'},contains='Contraseña actualizada')
    c.request('/pacientes/nuevo',{'name':'Paciente Ficticio Ángela','document':'EVID-0001','phone':'0990000000','email':'ejemplo@example.invalid'},contains='guardado correctamente')
    c.request('/pacientes/1/editar',{'name':'Paciente Ficticio Ángela Editada','document':'EVID-0001'},contains='guardado correctamente')
    c.request('/pacientes/nuevo',{'name':'Paciente Duplicado','document':'EVID-0001'},contains='Ya existe ese documento')
    c.request('/pacientes/1/estado',{},contains='Estado del paciente actualizado')
    c.request('/pacientes/1/estado',{},contains='Estado del paciente actualizado')
    c.request('/medicos/nuevo',{'name':'Dra. Profesional Ficticia','specialty':'Medicina general','license':'EVID-M01'},contains='Médico guardado')
    c.request('/medicos/1/editar',{'name':'Dra. Profesional Ficticia','specialty':'Medicina general','license':'EVID-M01'},contains='Médico guardado')
    c.request('/medicos/1/estado',{},contains='Estado del médico actualizado')
    c.request('/medicos/1/estado',{},contains='Estado del médico actualizado')
    for weekday in range(7): c.request('/medicos/1/horarios',{'weekday':weekday,'start_time':'00:00','end_time':'23:59'},contains='Horario añadido')
    c.request('/medicos/1/horarios',{'weekday':0,'start_time':'09:00','end_time':'10:00'},contains='superpone')
    day=today()+timedelta(days=1)
    appointment={'patient_id':1,'doctor_id':1,'start_at':f'{day}T09:00','duration':30}
    c.request('/citas/nueva',appointment,contains='guardada sin conflictos')
    c.request('/citas/nueva',appointment,contains='Horario ocupado')
    c.request('/citas/1/estado',{'status':'confirmada'},contains='Estado actualizado')
    c.request('/citas/1/editar',{**appointment,'start_at':f'{day}T10:00'},contains='guardada sin conflictos')
    c.request('/citas/1/estado',{'status':'cancelada'},contains='Estado actualizado')
    c.request('/citas/nueva',{**appointment,'start_at':f'{day}T10:00'},contains='guardada sin conflictos')
    c.request('/citas/2/estado',{'status':'no_asistio'},contains='Estado actualizado')
    c.request('/medicos/1/ausencias',{'day':str(day),'start_time':'14:00','end_time':'16:00','reason':'Actividad administrativa ficticia'},contains='Ausencia registrada')
    c.request('/citas/nueva',{**appointment,'start_at':f'{day}T14:00'},contains='ausencia o bloqueo')
    # Atención de hoy: reservar minutos futuros según el reloj de Ecuador.
    start=(now()+timedelta(minutes=5)).replace(second=0,microsecond=0)
    assert start.date()==today() and start.hour<23,'Ejecute este recorrido antes de las 23:00 de Ecuador.'
    c.request('/citas/nueva',{**appointment,'start_at':start.strftime('%Y-%m-%dT%H:%M'),'duration':15},contains='guardada sin conflictos')
    c.request('/citas/3/turno',{},contains='emitido correctamente')
    c.request('/citas/3/turno',{},contains='ya tiene un turno')
    c.request('/citas/3/estado',{'status':'en_atencion'},contains='Estado actualizado')
    c.request('/citas/3/estado',{'status':'completada'},contains='Estado actualizado')
    c.request('/citas/3/estado',{'status':'cancelada'},contains='no está permitido')
    c.request('/usuarios',{'username':'recepcion_qa','display_name':'Recepción Ficticia','role':'recepcion','password':'Recepcion2026!'},contains='Usuario creado')
    c.request('/usuarios',{'username':'medico_qa','display_name':'Médico Ficticio','role':'medico','doctor_id':1,'password':'MedicoClave2026!'},contains='Usuario creado')
    c.request('/usuarios/2/editar',{'username':'recepcion_qa','display_name':'Recepción Ficticia Editada','role':'recepcion'},contains='Usuario actualizado')
    for username,password in [('recepcion_qa','Recepcion2026!'),('medico_qa','MedicoClave2026!')]:
        role=Client();role.login(username,password)
        role.request('/perfil',{'old_password':password,'new_password':password+'Nuevo','repeat_password':password+'Nuevo'})
        role.request('/usuarios',expected=403);role.request('/auditoria',expected=403)
        role.request('/usuarios',{'username':'intruso'},expected=403)
        role.request('/citas');role.request('/calendario');role.request('/reportes')
        role.request('/logout',{})
    for path in ('/','/pacientes','/medicos','/medicos/1/horarios','/medicos/1/ausencias','/citas','/calendario','/turnos','/reportes','/usuarios','/auditoria'):
        c.request(path)
    report=f'/reportes/exportar.csv?desde={today()}&hasta={day}'
    text,_=c.request(report)
    rows=list(csv.reader(io.StringIO(text)))
    assert len(rows)==4 and any(row[7]=='Completada' for row in rows[1:])
    (OUT/'reporte_ficticio.csv').write_text('\ufeff'+text,encoding='utf-8')
    c.request('/logout',{});_,url=c.request('/');assert url.endswith('/login')
    (OUT/'http_real.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(records)} solicitudes HTTP reales verificadas; CSV con {len(rows)-1} citas ficticias.')
    print('Primer acceso, CRUD, horarios, conflictos, estados, turnos, roles, reportes y cierre: APROBADOS.')


if __name__=='__main__':run()
