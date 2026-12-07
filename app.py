"""Sistema web local de citas y turnos para pequeños consultorios.
Ejecutar: python app.py  (solo escucha en 127.0.0.1).
"""
from __future__ import annotations

import csv
import io
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import urlencode
from clock_local import today as local_today

from flask import (Flask, Response, abort, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import (STATUSES, TURN_STATES, WEEKDAYS,
                BusinessError, audit, change_status, connect, create_turn,
                demo_seed, init_db, save_appointment, save_block)

ROOT = Path(__file__).resolve().parent


def valid_password(value):
    return 10 <= len(value) <= 128 and re.search(r'[A-Z]',value) and re.search(r'[a-z]',value) and re.search(r'\d',value)


def secret_key():
    """Clave de sesiones persistente, local y NO incluida en el ZIP."""
    path = Path(os.environ.get('CONSULTORIO_SECRET_FILE', str(ROOT / 'data' / '.secret_key')))
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        return path.read_text(encoding='utf-8').strip()
    except FileNotFoundError:
        key = secrets.token_hex(32)
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as out:
                out.write(key)
        except FileExistsError:
            return path.read_text(encoding='utf-8').strip()
        return key


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=(config or {}).get('SECRET_KEY') or secret_key(), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Lax', PERMANENT_SESSION_LIFETIME=timedelta(minutes=45),
                      MAX_CONTENT_LENGTH=1024 * 128)
    app.config.update(config or {})

    @app.before_request
    def before():
        g.db = connect()
        g.user = None
        if 'uid' in session:
            g.user = g.db.execute('SELECT * FROM users WHERE id=? AND active=1',
                                  (session['uid'],)).fetchone()
            if not g.user or session.get('sv', 0) != g.user['session_version'] or (
                    g.user['role']=='medico' and not g.db.execute(
                    'SELECT 1 FROM doctors WHERE id=? AND active=1',(g.user['doctor_id'],)).fetchone()):
                session.clear()
                g.user = None
        if request.method == 'POST':
            saved = session.get('_csrf', '')
            sent = request.form.get('_csrf', '')
            if not saved or not secrets.compare_digest(saved.encode('utf-8'), sent.encode('utf-8')):
                abort(400, description='Solicitud no válida. Actualice la página y vuelva a intentar.')
        if g.user and g.user['must_change_password'] and request.endpoint not in (
                'profile','logout','static'):
            return redirect(url_for('profile'))

    @app.teardown_request
    def close_db(exc):
        db = getattr(g, 'db', None)
        if db is not None:
            db.close()

    @app.after_request
    def security_headers(resp):
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        resp.headers['X-Frame-Options'] = 'DENY'
        resp.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        # Bootstrap se incluye localmente, sin dependencias de CDN.
        resp.headers['Content-Security-Policy'] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; form-action 'self'; base-uri 'self'; frame-ancestors 'none'")
        resp.headers['Cache-Control'] = 'no-store'
        return resp

    @app.context_processor
    def inject():
        if '_csrf' not in session:
            session['_csrf'] = secrets.token_hex(24)
        return dict(csrf=session['_csrf'], me=g.get('user'), today=local_today().isoformat(),
                    weekday_names=WEEKDAYS, statuses=STATUSES, turn_states=TURN_STATES)

    def login_required(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if g.user is None:
                return redirect(url_for('login'))
            session.permanent = True
            session.modified = True
            return fn(*args, **kwargs)
        return wrapper

    def roles(*allowed):
        def deco(fn):
            @wraps(fn)
            @login_required
            def wrapped(*args, **kwargs):
                if g.user['role'] not in allowed:
                    abort(403)
                return fn(*args, **kwargs)
            return wrapped
        return deco

    def ensure_length(label, value, minimum=1, maximum=120):
        val = (value or '').strip()
        if not minimum <= len(val) <= maximum:
            raise BusinessError(f'{label}: longitud permitida entre {minimum} y {maximum} caracteres.')
        return val

    def integer(value, label):
        try:
            n = int(value)
            if n < 1:
                raise ValueError()
            return n
        except (ValueError, TypeError) as exc:
            raise BusinessError(f'Seleccione un valor válido para {label}.') from exc

    def failure(exc, target):
        flash(str(exc), 'error')
        return redirect(target)

    def paginated(sql, params=(), size=50):
        try: page=max(1,int(request.args.get('pagina','1')))
        except ValueError: page=1
        total=g.db.execute('SELECT COUNT(*) FROM ('+sql+')',params).fetchone()[0]
        pages=max(1,(total+size-1)//size)
        page=min(page,pages)
        rows=g.db.execute(sql+' LIMIT ? OFFSET ?',list(params)+[size,(page-1)*size]).fetchall()
        args=request.args.to_dict()
        def link(n):
            return request.path+'?'+urlencode({**args,'pagina':n})
        return rows,dict(page=page,pages=pages,total=total,previous=link(page-1),following=link(page+1))

    def doctor_scope():
        return (g.user['doctor_id'] or -1) if g.user['role'] == 'medico' else None

    def scoped_appointment(identifier):
        a = g.db.execute('SELECT * FROM appointments WHERE id=?', (identifier,)).fetchone()
        if a is None:
            abort(404)
        if g.user['role'] == 'medico' and a['doctor_id'] != doctor_scope():
            abort(403)
        return a

    @app.get('/health')
    def health():
        return {'status':'ok','service':'consultorio-local'}

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if g.user:
            return redirect(url_for('dashboard'))
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            u=g.db.execute('SELECT * FROM users WHERE username=? AND active=1',(username,)).fetchone()
            if u and check_password_hash(u['password_hash'],password):
                session.clear()
                session['uid'] = u['id']
                session['sv'] = u['session_version']
                session['_csrf'] = secrets.token_hex(24)
                session.permanent = True
                audit(g.db,u['id'],'inicio_sesion')
                return redirect(url_for('profile' if u['must_change_password'] else 'dashboard'))
            audit(g.db,None,'acceso_fallido')
            flash('Usuario o contraseña incorrectos.', 'error')
        return render_template('login.html')

    @app.post('/logout')
    @login_required
    def logout():
        audit(g.db,g.user['id'],'cerrar_sesion')
        session.clear()
        flash('La sesión se cerró correctamente.', 'success')
        return redirect(url_for('login'))

    @app.route('/perfil', methods=['GET','POST'])
    @login_required
    def profile():
        if request.method == 'POST':
            old=request.form.get('old_password','')
            new=request.form.get('new_password','')
            repeat=request.form.get('repeat_password','')
            if not check_password_hash(g.user['password_hash'],old):
                return failure(BusinessError('La contraseña actual no es correcta.'),url_for('profile'))
            if new != repeat or not valid_password(new):
                return failure(BusinessError('La nueva clave debe coincidir y tener 10 caracteres, mayúscula, minúscula y número.'),url_for('profile'))
            if new == old:
                return failure(BusinessError('Utilice una contraseña distinta a la anterior.'),url_for('profile'))
            g.db.execute('UPDATE users SET password_hash=?,must_change_password=0,session_version=session_version+1 WHERE id=?',
                         (generate_password_hash(new),g.user['id']))
            session['sv'] = g.user['session_version']+1
            session['_csrf'] = secrets.token_hex(24)
            audit(g.db,g.user['id'],'cambiar_clave')
            flash('Contraseña actualizada.', 'success')
            return redirect(url_for('dashboard'))
        return render_template('profile.html')

    @app.get('/')
    @login_required
    def dashboard():
        params=[]; scope=''
        if doctor_scope() is not None:
            scope=' AND doctor_id=?';params=[doctor_scope()]
        today_s=local_today().isoformat()
        counts=g.db.execute(f'''SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN status IN ('programada','confirmada') THEN 1 ELSE 0 END),0) AS pendientes,
            COALESCE(SUM(CASE WHEN status='completada' THEN 1 ELSE 0 END),0) AS completadas,
            COALESCE(SUM(CASE WHEN status='cancelada' THEN 1 ELSE 0 END),0) AS canceladas
            FROM appointments WHERE 1=1 {scope}''',params).fetchone()
        upcoming=g.db.execute(f'''SELECT a.*, p.name patient_name, d.name doctor_name,
            t.number turn_number FROM appointments a JOIN patients p ON p.id=a.patient_id
            JOIN doctors d ON d.id=a.doctor_id LEFT JOIN turns t ON t.appointment_id=a.id
            WHERE a.start_at>=? {scope.replace('doctor_id=?','a.doctor_id=?')} AND a.status IN ('programada','confirmada','en_atencion')
            ORDER BY a.start_at LIMIT 8''',[f'{today_s} 00:00']+params).fetchall()
        daily=g.db.execute(f'''SELECT substr(start_at,1,10) day, COUNT(*) total FROM appointments
            WHERE start_at >= ? {scope} AND status != 'cancelada' GROUP BY day ORDER BY day LIMIT 7''',
            [today_s]+params).fetchall()
        return render_template('dashboard.html',counts=counts,upcoming=upcoming,daily=daily,
                               patient_count=g.db.execute('SELECT COUNT(*) FROM patients WHERE active=1').fetchone()[0],
                               doctor_count=g.db.execute('SELECT COUNT(*) FROM doctors WHERE active=1').fetchone()[0])

    @app.get('/pacientes')
    @roles('admin','recepcion')
    def patients():
        search=request.args.get('q','').strip()[:80]
        rows,pagination=paginated('''SELECT * FROM patients WHERE name LIKE ? OR document LIKE ?
            ORDER BY active DESC, name,id''',(f'%{search}%',f'%{search}%'))
        return render_template('patients.html',rows=rows,q=search,pagination=pagination)

    @app.route('/pacientes/nuevo',methods=['GET','POST'])
    @app.route('/pacientes/<int:identificador>/editar',methods=['GET','POST'])
    @roles('admin','recepcion')
    def patient_form(identificador=None):
        if identificador is not None and identificador<1: abort(404)
        current = g.db.execute('SELECT * FROM patients WHERE id=?',(identificador,)).fetchone() if identificador else None
        if identificador and not current: abort(404)
        if request.method=='POST':
            try:
                name=ensure_length('Nombre',request.form.get('name'),3,100)
                document=ensure_length('Documento',request.form.get('document'),4,25)
                phone=ensure_length('Teléfono',request.form.get('phone'),0,25)
                email=ensure_length('Correo',request.form.get('email'),0,100)
                if email and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):
                    raise BusinessError('El correo no tiene formato válido.')
                if identificador:
                    g.db.execute('UPDATE patients SET name=?,document=?,phone=?,email=? WHERE id=?',
                                 (name,document,phone,email,identificador))
                else:
                    created=g.db.execute('INSERT INTO patients(name,document,phone,email) VALUES(?,?,?,?)',
                                 (name,document,phone,email)).lastrowid
                audit(g.db,g.user['id'],'editar_paciente' if identificador else 'crear_paciente',f'Paciente #{identificador or created}')
                flash('Paciente guardado correctamente.','success')
                return redirect(url_for('patients'))
            except (BusinessError,sqlite3.IntegrityError) as exc:
                return failure(BusinessError('Ya existe ese documento.' if isinstance(exc,sqlite3.IntegrityError) else str(exc)),request.path)
        return render_template('patient_form.html',item=current)

    @app.post('/pacientes/<int:identificador>/estado')
    @roles('admin','recepcion')
    def patient_active(identificador):
        g.db.execute('BEGIN IMMEDIATE')
        existing=g.db.execute('SELECT active FROM patients WHERE id=?',(identificador,)).fetchone()
        if not existing: abort(404)
        if existing['active'] and g.db.execute('''SELECT 1 FROM appointments WHERE patient_id=?
            AND status IN ('programada','confirmada','en_atencion') LIMIT 1''',(identificador,)).fetchone():
            return failure(BusinessError('El paciente tiene citas pendientes; cancélelas primero.'),url_for('patients'))
        g.db.execute('UPDATE patients SET active=? WHERE id=?',(0 if existing['active'] else 1,identificador))
        audit(g.db,g.user['id'],'estado_paciente',str(identificador))
        g.db.execute('COMMIT')
        flash('Estado del paciente actualizado.','success')
        return redirect(url_for('patients'))

    @app.get('/medicos')
    @roles('admin','recepcion')
    def doctors():
        rows=g.db.execute('SELECT * FROM doctors ORDER BY active DESC,name').fetchall()
        return render_template('doctors.html',rows=rows)

    @app.route('/medicos/nuevo',methods=['GET','POST'])
    @app.route('/medicos/<int:identificador>/editar',methods=['GET','POST'])
    @roles('admin')
    def doctor_form(identificador=None):
        if identificador is not None and identificador<1: abort(404)
        current=g.db.execute('SELECT * FROM doctors WHERE id=?',(identificador,)).fetchone() if identificador else None
        if identificador and not current: abort(404)
        if request.method=='POST':
            try:
                values=(ensure_length('Nombre',request.form.get('name'),3,100),
                        ensure_length('Especialidad',request.form.get('specialty'),3,100),
                        ensure_length('Registro',request.form.get('license'),0,40))
                if identificador:
                    g.db.execute('UPDATE doctors SET name=?,specialty=?,license=? WHERE id=?',values+(identificador,))
                else:
                    created=g.db.execute('INSERT INTO doctors(name,specialty,license) VALUES(?,?,?)',values).lastrowid
                audit(g.db,g.user['id'],'guardar_medico',f'Médico #{identificador or created}');flash('Médico guardado.','success')
                return redirect(url_for('doctors'))
            except BusinessError as exc:
                return failure(exc,request.path)
        return render_template('doctor_form.html',item=current)

    @app.post('/medicos/<int:identificador>/estado')
    @roles('admin')
    def doctor_active(identificador):
        g.db.execute('BEGIN IMMEDIATE')
        d=g.db.execute('SELECT * FROM doctors WHERE id=?',(identificador,)).fetchone()
        if not d: abort(404)
        if d['active'] and g.db.execute('''SELECT 1 FROM appointments WHERE doctor_id=?
            AND status IN ('programada','confirmada','en_atencion') LIMIT 1''',(identificador,)).fetchone():
            return failure(BusinessError('El médico tiene citas pendientes.'),url_for('doctors'))
        g.db.execute('UPDATE doctors SET active=? WHERE id=?',(0 if d['active'] else 1,identificador))
        audit(g.db,g.user['id'],'estado_medico',str(identificador))
        g.db.execute('COMMIT')
        flash('Estado del médico actualizado.','success')
        return redirect(url_for('doctors'))

    @app.route('/medicos/<int:identificador>/horarios',methods=['GET','POST'])
    @roles('admin')
    def schedules(identificador):
        d=g.db.execute('SELECT * FROM doctors WHERE id=?',(identificador,)).fetchone()
        if not d: abort(404)
        if request.method=='POST':
            try:
                day=int(request.form.get('weekday','-1'))
                start=request.form.get('start_time','')
                end=request.form.get('end_time','')
                if day not in range(7) or not re.fullmatch(r'\d\d:\d\d',start) or not re.fullmatch(r'\d\d:\d\d',end):
                    raise BusinessError('Día y horas deben ser válidos.')
                try:
                    datetime.strptime(start,'%H:%M');datetime.strptime(end,'%H:%M')
                except ValueError as exc: raise BusinessError('Hora inválida.') from exc
                if start >= end:
                    raise BusinessError('La hora de fin debe ser posterior al inicio.')
                g.db.execute('BEGIN IMMEDIATE')
                overlap=g.db.execute('''SELECT 1 FROM schedules WHERE doctor_id=? AND weekday=?
                    AND start_time<? AND end_time>? LIMIT 1''',(identificador,day,end,start)).fetchone()
                if overlap: raise BusinessError('Este horario se superpone con otro bloque.')
                g.db.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',
                             (identificador,day,start,end))
                audit(g.db,g.user['id'],'crear_horario',f'Médico #{identificador}, {WEEKDAYS[day]} {start}-{end}')
                g.db.execute('COMMIT')
                flash('Horario añadido.','success')
            except (BusinessError,ValueError) as exc:
                if g.db.in_transaction: g.db.execute('ROLLBACK')
                flash(str(exc),'error')
            return redirect(url_for('schedules',identificador=identificador))
        rows=g.db.execute('SELECT * FROM schedules WHERE doctor_id=? ORDER BY weekday,start_time',
                          (identificador,)).fetchall()
        return render_template('schedules.html',doctor=d,rows=rows)

    @app.post('/horarios/<int:identificador>/borrar')
    @roles('admin')
    def delete_schedule(identificador):
        g.db.execute('BEGIN IMMEDIATE')
        s=g.db.execute('SELECT * FROM schedules WHERE id=?',(identificador,)).fetchone()
        if not s: abort(404)
        # Evitar que un cambio de disponibilidad deje citas activas sin respaldo.
        affected=g.db.execute('''SELECT 1 FROM appointments WHERE doctor_id=?
            AND status IN ('programada','confirmada','en_atencion')
            AND start_at>=? LIMIT 1''',(s['doctor_id'],local_today().isoformat())).fetchall()
        if affected:
            # Se permite borrar otros bloques si cada cita mantiene cobertura en horario distinto.
            rows=g.db.execute('''SELECT start_at,end_at FROM appointments WHERE doctor_id=?
                AND status IN ('programada','confirmada','en_atencion') AND start_at>=?''',
                (s['doctor_id'],local_today().isoformat())).fetchall()
            remaining=g.db.execute('SELECT * FROM schedules WHERE doctor_id=? AND id!=?',
                                   (s['doctor_id'],identificador)).fetchall()
            for row in rows:
                dt=datetime.strptime(row['start_at'],'%Y-%m-%d %H:%M')
                if dt.weekday()==s['weekday'] and not any(x['weekday']==s['weekday'] and
                    x['start_time']<=row['start_at'][11:] and x['end_time']>=row['end_at'][11:] for x in remaining):
                    return failure(BusinessError('Existen citas activas cubiertas por este bloque; reprogramelas antes.'),
                                   url_for('schedules',identificador=s['doctor_id']))
        g.db.execute('DELETE FROM schedules WHERE id=?',(identificador,))
        audit(g.db,g.user['id'],'borrar_horario',str(identificador))
        g.db.execute('COMMIT')
        flash('Horario eliminado.','success')
        return redirect(url_for('schedules',identificador=s['doctor_id']))

    def list_appointments_filters():
        sql='''SELECT a.*,p.name patient_name,p.document patient_document,d.name doctor_name,
                t.number turn_number,t.status turn_status
                FROM appointments a JOIN patients p ON p.id=a.patient_id
                JOIN doctors d ON d.id=a.doctor_id LEFT JOIN turns t ON t.appointment_id=a.id WHERE 1=1'''
        params=[]
        if doctor_scope() is not None:
            sql+=' AND a.doctor_id=?';params.append(doctor_scope())
        elif request.args.get('doctor','').isdigit():
            sql+=' AND a.doctor_id=?';params.append(int(request.args['doctor']))
        date_filter=request.args.get('fecha','').strip()
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',date_filter):
            sql+=' AND substr(a.start_at,1,10)=?';params.append(date_filter)
        state=request.args.get('estado','')
        if state in STATUSES:
            sql+=' AND a.status=?';params.append(state)
        query=request.args.get('q','').strip()[:80]
        if query:
            sql+=' AND (p.name LIKE ? OR p.document LIKE ?)';params.extend([f'%{query}%',f'%{query}%'])
        sql+=' ORDER BY a.start_at DESC,a.id DESC'
        return paginated(sql,params)

    @app.get('/citas')
    @roles('admin','recepcion','medico')
    def appointments():
        rows,pagination=list_appointments_filters()
        return render_template('appointments.html',rows=rows,pagination=pagination,
                               doctors=g.db.execute('SELECT * FROM doctors ORDER BY name').fetchall())

    @app.route('/citas/nueva',methods=['GET','POST'])
    @app.route('/citas/<int:identificador>/editar',methods=['GET','POST'])
    @roles('admin','recepcion')
    def appointment_form(identificador=None):
        if identificador is not None and identificador<1: abort(404)
        old = g.db.execute('SELECT * FROM appointments WHERE id=?',(identificador,)).fetchone() if identificador else None
        if identificador and not old: abort(404)
        if old and old['status'] not in ('programada','confirmada'):
            return failure(BusinessError('Esta cita no puede reprogramarse.'),url_for('appointments'))
        if request.method=='POST':
            try:
                target=save_appointment(g.db,integer(request.form.get('patient_id'),'paciente'),
                  integer(request.form.get('doctor_id'),'médico'),request.form.get('start_at',''),
                  request.form.get('duration','30'),g.user['id'],identificador)
                flash(f'Cita #{target} guardada sin conflictos de horario.','success')
                return redirect(url_for('appointments'))
            except (BusinessError,ValueError,sqlite3.IntegrityError) as exc:
                return failure(exc,request.path)
        patients=g.db.execute('SELECT * FROM patients WHERE active=1 ORDER BY name').fetchall()
        doctors=g.db.execute('SELECT * FROM doctors WHERE active=1 ORDER BY name').fetchall()
        schedule_rows=g.db.execute('SELECT doctor_id,weekday,start_time,end_time FROM schedules ORDER BY weekday,start_time').fetchall()
        chosen_duration = (int((datetime.strptime(old['end_at'],'%Y-%m-%d %H:%M')
                        - datetime.strptime(old['start_at'],'%Y-%m-%d %H:%M')).total_seconds() / 60)
                        if old else 30)
        return render_template('appointment_form.html',item=old,patients=patients,doctors=doctors,
                               schedule_rows=schedule_rows,chosen_duration=chosen_duration)

    @app.post('/citas/<int:identificador>/estado')
    @roles('admin','recepcion','medico')
    def appointment_status(identificador):
        scoped_appointment(identificador)
        state=request.form.get('status','')
        try:
            change_status(g.db,identificador,state,g.user['id'],g.user['role'])
            flash('Estado actualizado.','success')
        except BusinessError as exc: flash(str(exc),'error')
        return redirect(url_for('appointments'))

    @app.post('/citas/<int:identificador>/turno')
    @roles('admin','recepcion')
    def issue_turn(identificador):
        try:
            _,num=create_turn(g.db,identificador,g.user['id'])
            flash(f'Turno N.º {num} emitido correctamente.','success')
        except BusinessError as exc: flash(str(exc),'error')
        return redirect(url_for('turns'))

    @app.get('/turnos')
    @roles('admin','recepcion','medico')
    def turns():
        day=request.args.get('fecha',local_today().isoformat())
        try: day=date.fromisoformat(day).isoformat()
        except ValueError: day=local_today().isoformat()
        scope='';params=[day]
        if doctor_scope() is not None:
            scope=' AND a.doctor_id=?';params.append(doctor_scope())
        rows=g.db.execute(f'''SELECT t.*, a.start_at, a.status appointment_status,
              p.name patient_name,d.name doctor_name FROM turns t
              JOIN appointments a ON a.id=t.appointment_id
              JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id
              WHERE t.day=? {scope} ORDER BY t.number''',params).fetchall()
        pending=g.db.execute('''SELECT a.id,a.start_at,p.name patient_name,d.name doctor_name
              FROM appointments a JOIN patients p ON p.id=a.patient_id
              JOIN doctors d ON d.id=a.doctor_id LEFT JOIN turns t ON t.appointment_id=a.id
              WHERE substr(a.start_at,1,10)=? AND a.status IN ('programada','confirmada')
                 AND t.id IS NULL ORDER BY a.start_at''',(local_today().isoformat(),)).fetchall() if g.user['role']!='medico' else []
        return render_template('turns.html',rows=rows,pending=pending,day=day)

    @app.get('/calendario')
    @roles('admin','recepcion','medico')
    def calendar():
        day=request.args.get('fecha',local_today().isoformat())
        try:
            selected=date.fromisoformat(day)
            if not 1900 <= selected.year <= 9998: raise ValueError()
        except ValueError: selected=local_today()
        start=selected-timedelta(days=selected.weekday()); end=start+timedelta(days=7)
        scope='';params=[start.isoformat(),end.isoformat()]
        if doctor_scope() is not None:
            scope=' AND a.doctor_id=?';params.append(doctor_scope())
        rows=g.db.execute(f'''SELECT a.*,p.name patient_name,d.name doctor_name FROM appointments a
               JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id
               WHERE a.start_at>=? AND a.start_at<? {scope} AND a.status!='cancelada'
               ORDER BY a.start_at''',params).fetchall()
        days=[start+timedelta(days=n) for n in range(7)]
        grouped={d.isoformat():[x for x in rows if x['start_at'][:10]==d.isoformat()] for d in days}
        return render_template('calendar.html',days=days,grouped=grouped,selected=selected,
                               previous=(start-timedelta(days=7)).isoformat(),
                               following=(start+timedelta(days=7)).isoformat())

    def report_data():
        start=request.args.get('desde',(local_today()-timedelta(days=30)).isoformat())
        end=request.args.get('hasta',local_today().isoformat())
        try:
            d1=date.fromisoformat(start);d2=date.fromisoformat(end)
            if d2<d1 or (d2-d1).days > 366: raise ValueError()
            start=d1.isoformat();end=d2.isoformat()
        except ValueError as exc:
            raise BusinessError('Seleccione un rango de fechas válido, máximo 366 días.') from exc
        scope='';args=[start,end]
        if doctor_scope() is not None:
            scope=' AND a.doctor_id=?';args.append(doctor_scope())
        records=g.db.execute(f'''SELECT a.id,a.start_at,a.end_at,a.status,
          p.name patient_name,p.document patient_document,d.name doctor_name,d.specialty,
          COALESCE(CAST(t.number AS TEXT),'') turn_number FROM appointments a
          JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id
          LEFT JOIN turns t ON t.appointment_id=a.id
          WHERE substr(a.start_at,1,10)>=? AND substr(a.start_at,1,10)<=? {scope}
          ORDER BY a.start_at''',args).fetchall()
        summary={key:sum(1 for r in records if r['status']==key) for key in STATUSES}
        return start,end,records,summary

    @app.get('/reportes')
    @roles('admin','recepcion','medico')
    def reports():
        try:
            start,end,records,summary=report_data()
            return render_template('reports.html',desde=start,hasta=end,rows=records,
                                   summary=summary)
        except BusinessError as exc:
            flash(str(exc),'error');return redirect(url_for('reports'))

    @app.get('/reportes/exportar.csv')
    @roles('admin','recepcion','medico')
    def report_csv():
        try: start,end,records,_=report_data()
        except BusinessError as exc: return str(exc),400
        out=io.StringIO();writer=csv.writer(out)
        writer.writerow(['ID','Fecha y hora inicio','Fin','Paciente','Documento','Médico','Especialidad','Estado','Turno'])
        for r in records:
            # Previene inyección de fórmulas al abrir CSV en hojas de cálculo.
            safe=[r['id'],r['start_at'],r['end_at'],r['patient_name'],r['patient_document'],
                  r['doctor_name'],r['specialty'],STATUSES[r['status']],r['turn_number']]
            writer.writerow([("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for v in safe])
        body='\ufeff'+out.getvalue()
        return Response(body,content_type='text/csv; charset=utf-8',headers={
            'Content-Disposition':f'attachment; filename="reporte_{start}_{end}.csv"'})

    @app.route('/usuarios',methods=['GET','POST'])
    @roles('admin')
    def users():
        if request.method=='POST':
            try:
                username=ensure_length('Usuario',request.form.get('username'),3,40)
                if not re.fullmatch(r'[A-Za-z0-9._-]+',username):
                    raise BusinessError('Usuario: use solo letras, números, puntos, guion o guion bajo.')
                display=ensure_length('Nombre',request.form.get('display_name'),3,100)
                role=request.form.get('role')
                if role not in ('admin','recepcion','medico'):
                    raise BusinessError('Rol inválido.')
                doctor_id=integer(request.form.get('doctor_id'),'médico') if role=='medico' else None
                if doctor_id is not None and not g.db.execute('SELECT 1 FROM doctors WHERE id=? AND active=1',(doctor_id,)).fetchone():
                    raise BusinessError('Médico no disponible.')
                password=request.form.get('password','')
                if not valid_password(password):
                    raise BusinessError('Contraseña de al menos 10 caracteres, mayúscula, minúscula y número.')
                created=g.db.execute('INSERT INTO users(username,display_name,password_hash,role,doctor_id) VALUES(?,?,?,?,?)',
                             (username,display,generate_password_hash(password),role,doctor_id)).lastrowid
                audit(g.db,g.user['id'],'crear_usuario',f'Usuario #{created}')
                flash('Usuario creado; deberá cambiar su contraseña al ingresar.','success')
                return redirect(url_for('users'))
            except (BusinessError,sqlite3.IntegrityError) as exc:
                flash('El nombre de usuario ya existe.' if isinstance(exc,sqlite3.IntegrityError) else str(exc),'error')
        all_users=g.db.execute('''SELECT u.*,d.name doctor_name FROM users u
           LEFT JOIN doctors d ON d.id=u.doctor_id ORDER BY u.active DESC,u.username''').fetchall()
        all_doctors=g.db.execute('SELECT * FROM doctors WHERE active=1 ORDER BY name').fetchall()
        return render_template('users.html',rows=all_users,doctors=all_doctors)

    @app.post('/usuarios/<int:identificador>/estado')
    @roles('admin')
    def user_active(identificador):
        if identificador==g.user['id']:
            return failure(BusinessError('No puede desactivar su propia cuenta.'),url_for('users'))
        g.db.execute('BEGIN IMMEDIATE')
        u=g.db.execute('SELECT active,role FROM users WHERE id=?',(identificador,)).fetchone()
        if not u:
            g.db.execute('ROLLBACK');abort(404)
        if u['active'] and u['role']=='admin' and g.db.execute('SELECT COUNT(*) FROM users WHERE role="admin" AND active=1').fetchone()[0]<=1:
            g.db.execute('ROLLBACK')
            return failure(BusinessError('Debe existir al menos un administrador activo.'),url_for('users'))
        g.db.execute('UPDATE users SET active=?,session_version=session_version+1 WHERE id=?',(0 if u['active'] else 1,identificador))
        audit(g.db,g.user['id'],'estado_usuario',str(identificador))
        g.db.execute('COMMIT')
        flash('Acceso actualizado.','success')
        return redirect(url_for('users'))

    @app.route('/usuarios/<int:identificador>/editar',methods=['GET','POST'])
    @roles('admin')
    def user_edit(identificador):
        item=g.db.execute('SELECT * FROM users WHERE id=?',(identificador,)).fetchone()
        if not item: abort(404)
        if request.method=='POST':
            try:
                username=ensure_length('Usuario',request.form.get('username'),3,40)
                if not re.fullmatch(r'[A-Za-z0-9._-]+',username):
                    raise BusinessError('Usuario: use letras, números, punto, guion o guion bajo.')
                display=ensure_length('Nombre',request.form.get('display_name'),3,100)
                role=request.form.get('role','')
                if role not in ('admin','recepcion','medico'): raise BusinessError('Rol inválido.')
                doctor_id=integer(request.form.get('doctor_id'),'médico') if role=='medico' else None
                g.db.execute('BEGIN IMMEDIATE')
                item=g.db.execute('SELECT * FROM users WHERE id=?',(identificador,)).fetchone()
                if doctor_id and not g.db.execute('SELECT 1 FROM doctors WHERE id=? AND active=1',(doctor_id,)).fetchone():
                    raise BusinessError('Seleccione un médico activo.')
                if item['active'] and item['role']=='admin' and role!='admin' and g.db.execute(
                        "SELECT COUNT(*) FROM users WHERE role='admin' AND active=1").fetchone()[0]<=1:
                    raise BusinessError('Debe existir al menos un administrador activo.')
                g.db.execute('UPDATE users SET username=?,display_name=?,role=?,doctor_id=?,session_version=session_version+1 WHERE id=?',
                             (username,display,role,doctor_id,identificador))
                audit(g.db,g.user['id'],'editar_usuario',f'Usuario #{identificador}, rol {role}')
                g.db.execute('COMMIT')
                if identificador==g.user['id']: session['sv']=item['session_version']+1
                flash('Usuario actualizado. Sus otras sesiones quedaron invalidadas.','success')
                return redirect(url_for('users' if role=='admin' or identificador!=g.user['id'] else 'dashboard'))
            except (BusinessError,sqlite3.IntegrityError) as exc:
                if g.db.in_transaction: g.db.execute('ROLLBACK')
                flash('El nombre de usuario ya existe.' if isinstance(exc,sqlite3.IntegrityError) else str(exc),'error')
        return render_template('user_edit.html',item=item,doctors=g.db.execute('SELECT * FROM doctors WHERE active=1 ORDER BY name').fetchall())

    @app.route('/usuarios/<int:identificador>/restablecer',methods=['GET','POST'])
    @roles('admin')
    def user_reset(identificador):
        item=g.db.execute('SELECT id,username FROM users WHERE id=?',(identificador,)).fetchone()
        if not item: abort(404)
        if identificador==g.user['id']:
            return failure(BusinessError('Para su propia cuenta utilice Cambiar contraseña.'),url_for('profile'))
        if request.method=='POST':
            temporary=request.form.get('temporary_password','')
            if not check_password_hash(g.user['password_hash'],request.form.get('admin_password','')):
                return failure(BusinessError('La contraseña del administrador no es correcta.'),request.path)
            if not valid_password(temporary) or temporary!=request.form.get('repeat_password',''):
                return failure(BusinessError('La clave temporal debe coincidir y tener 10 a 128 caracteres, mayúscula, minúscula y número.'),request.path)
            g.db.execute('BEGIN IMMEDIATE')
            g.db.execute('UPDATE users SET password_hash=?,must_change_password=1,session_version=session_version+1 WHERE id=?',
                         (generate_password_hash(temporary),identificador))
            audit(g.db,g.user['id'],'restablecer_clave',f'Usuario #{identificador}')
            g.db.execute('COMMIT')
            flash('Clave temporal guardada. El usuario deberá cambiarla al ingresar.','success')
            return redirect(url_for('users'))
        return render_template('user_reset.html',item=item)

    @app.route('/medicos/<int:identificador>/ausencias',methods=['GET','POST'])
    @roles('admin')
    def doctor_blocks(identificador):
        doctor=g.db.execute('SELECT * FROM doctors WHERE id=?',(identificador,)).fetchone()
        if not doctor: abort(404)
        if request.method=='POST':
            try:
                save_block(g.db,identificador,request.form.get('day',''),request.form.get('start_time',''),
                           request.form.get('end_time',''),request.form.get('reason',''),g.user['id'])
                flash('Ausencia registrada sin modificar citas existentes.','success')
            except BusinessError as exc: flash(str(exc),'error')
            return redirect(request.path)
        rows=g.db.execute('SELECT * FROM doctor_blocks WHERE doctor_id=? ORDER BY start_at DESC',(identificador,)).fetchall()
        return render_template('doctor_blocks.html',doctor=doctor,rows=rows)

    @app.post('/ausencias/<int:identificador>/cancelar')
    @roles('admin')
    def cancel_block(identificador):
        item=g.db.execute('SELECT * FROM doctor_blocks WHERE id=?',(identificador,)).fetchone()
        if not item: abort(404)
        g.db.execute('BEGIN IMMEDIATE')
        g.db.execute('UPDATE doctor_blocks SET active=0 WHERE id=?',(identificador,))
        audit(g.db,g.user['id'],'cancelar_bloqueo',f'Bloqueo #{identificador}')
        g.db.execute('COMMIT')
        flash('Ausencia cancelada; se conserva su registro.','success')
        return redirect(url_for('doctor_blocks',identificador=item['doctor_id']))

    @app.get('/auditoria')
    @roles('admin')
    def audit_log():
        rows,pagination=paginated('''SELECT a.*,u.username FROM audit a LEFT JOIN users u
            ON u.id=a.user_id ORDER BY a.id DESC''')
        return render_template('audit.html',rows=rows,pagination=pagination)

    @app.post('/demo/cargar')
    @roles('admin')
    def load_demo():
        if demo_seed(g.user['id']): flash('Se agregaron 2 médicos, 20 horarios, 3 pacientes y 3 citas ficticias. No se modificaron registros previos.','success')
        else: flash('No se cargaron datos: existen médicos o documentos de demostración. No se sobrescribieron datos.','info')
        return redirect(url_for('dashboard'))

    @app.errorhandler(403)
    def forbidden(exc): return render_template('error.html',code=403,message='No tiene permisos para realizar esta acción.'),403

    @app.errorhandler(404)
    def not_found(exc): return render_template('error.html',code=404,message='La página o el registro no existe.'),404

    @app.errorhandler(400)
    def bad_request(exc): return render_template('error.html',code=400,message='Solicitud no válida. Actualice la página.'),400

    @app.errorhandler(413)
    def too_large(exc): return render_template('error.html',code=413,message='El formulario supera el tamaño permitido.'),413

    @app.errorhandler(sqlite3.OperationalError)
    def database_error(exc):
        app.logger.error('Error operativo SQLite: %s',type(exc).__name__)
        return render_template('error.html',code=503,message='No fue posible acceder a los datos. Vuelva a intentar en unos segundos.'),503

    return app


if __name__ == '__main__':
    init_db()
    app=create_app()
    print('\n'+'='*62)
    print('  CONSULTORIO | Sistema de citas y turnos')
    print(f"  URL: http://127.0.0.1:{int(os.environ.get('PORT','5000'))}")
    with closing(connect()) as c:
        initial=c.execute('SELECT must_change_password FROM users WHERE username=?',('admin',)).fetchone()
    if initial and initial['must_change_password']:
        print('  Consulte las credenciales de primer acceso en README.md.')
        print('  Se solicitará cambiar esa contraseña inmediatamente.')
    print('='*62+'\n')
    app.run(host='127.0.0.1',port=int(os.environ.get('PORT','5000')),debug=False)
