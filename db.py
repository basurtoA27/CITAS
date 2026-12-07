"""SQLite y reglas de negocio del prototipo de gestión de consultorios.
No almacena información clínica; los datos de ejemplo son ficticios.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path
from clock_local import now as local_now, today as local_today

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get('CONSULTORIO_DB', str(BASE_DIR / 'data' / 'consultorio.sqlite3')))

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS doctors (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, specialty TEXT NOT NULL,
 license TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS patients (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, document TEXT NOT NULL UNIQUE,
 phone TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS schedules (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
 weekday INTEGER NOT NULL CHECK(weekday BETWEEN 0 AND 6),
 start_time TEXT NOT NULL, end_time TEXT NOT NULL,
 CHECK (start_time < end_time)
);
CREATE INDEX IF NOT EXISTS ix_schedule_doctor ON schedules(doctor_id, weekday);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 display_name TEXT NOT NULL,
 password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','recepcion','medico')),
 doctor_id INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
 must_change_password INTEGER NOT NULL DEFAULT 1,
 session_version INTEGER NOT NULL DEFAULT 0,
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS appointments (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE RESTRICT,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
 start_at TEXT NOT NULL, end_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'programada'
 CHECK(status IN ('programada','confirmada','en_atencion','completada','cancelada','no_asistio')),
 created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 updated_at TEXT NOT NULL DEFAULT (datetime('now')),
 CHECK(start_at < end_at)
);
CREATE INDEX IF NOT EXISTS ix_appointment_doctor_time ON appointments(doctor_id,start_at,end_at,status);
CREATE INDEX IF NOT EXISTS ix_appointment_patient ON appointments(patient_id);
CREATE TABLE IF NOT EXISTS turns (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE RESTRICT,
 day TEXT NOT NULL, number INTEGER NOT NULL CHECK(number > 0),
 status TEXT NOT NULL DEFAULT 'en_espera'
 CHECK(status IN ('en_espera','en_atencion','finalizado','ausente','cancelado')),
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 UNIQUE(day,number)
);
CREATE TABLE IF NOT EXISTS audit (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
 action TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS doctor_blocks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
 start_at TEXT NOT NULL, end_at TEXT NOT NULL,
 reason TEXT NOT NULL DEFAULT '',
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 CHECK(start_at < end_at)
);
CREATE INDEX IF NOT EXISTS ix_blocks_doctor_time ON doctor_blocks(doctor_id,start_at,end_at,active);
"""

WEEKDAYS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
STATUSES = {'programada':'Programada','confirmada':'Confirmada','en_atencion':'En atención',
            'completada':'Completada','cancelada':'Cancelada','no_asistio':'No asistió'}
TURN_STATES = {'en_espera':'En espera','en_atencion':'En atención','finalizado':'Finalizado',
               'ausente':'Ausente','cancelado':'Cancelado'}
ACTIVE_STATES = ('programada', 'confirmada', 'en_atencion')

class BusinessError(ValueError):
    """Error de validación para mostrar al usuario, sin traza sensible."""


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=15000')
    return conn


def init_db():
    from werkzeug.security import generate_password_hash
    with closing(connect()) as c:
        c.executescript(SCHEMA)
        # Migración aditiva e idempotente: nunca recrear ni vaciar tablas.
        c.execute('BEGIN IMMEDIATE')
        try:
            columns = {r['name'] for r in c.execute('PRAGMA table_info(users)')}
            if 'session_version' not in columns:
                c.execute('ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0')
            c.execute('PRAGMA user_version=2')
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK')
            raise
        if not c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            c.execute('INSERT INTO users(username,display_name,password_hash,role,must_change_password) VALUES(?,?,?,?,1)',
                      ('admin','Administrador',generate_password_hash('Admin12345!'),'admin'))


def demo_seed(user_id=None):
    """Datos simulados y sin información real. Requiere DB ya inicializada."""
    with closing(connect()) as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM doctors LIMIT 1').fetchone() or c.execute(
                "SELECT 1 FROM patients WHERE document IN ('DEMO-0001','DEMO-0002','DEMO-0003') LIMIT 1").fetchone():
            c.execute('ROLLBACK')
            return False
        d1 = c.execute('INSERT INTO doctors(name,specialty,license) VALUES(?,?,?)',
                       ('Dra. Valeria Torres','Medicina general','DEMO-101')).lastrowid
        d2 = c.execute('INSERT INTO doctors(name,specialty,license) VALUES(?,?,?)',
                       ('Dr. Andrés Molina','Pediatría','DEMO-102')).lastrowid
        for did in (d1,d2):
            for weekday in range(5):
                c.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',
                          (did,weekday,'08:00','13:00'))
                c.execute('INSERT INTO schedules(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',
                          (did,weekday,'14:00','18:00'))
        patient_ids = []
        for name,doc,phone in [('María Ejemplo','DEMO-0001','0990000001'),
                                ('José Demostración','DEMO-0002','0990000002'),
                                ('Lucía Prueba','DEMO-0003','0990000003')]:
            cursor = c.execute('INSERT INTO patients(name,document,phone) VALUES(?,?,?)',(name,doc,phone))
            patient_ids.append(cursor.lastrowid)
        day = local_today() + timedelta(days=1)
        while day.weekday() >= 5:
            day += timedelta(days=1)
        for n, did in enumerate((d1,d2,d1)):
            start = f'{day.isoformat()} {9+n:02d}:00'
            end = f'{day.isoformat()} {9+n:02d}:30'
            c.execute("INSERT INTO appointments(patient_id,doctor_id,start_at,end_at,status) VALUES(?,?,?,?, 'programada')",
                      (patient_ids[n],did,start,end))
        audit(c,user_id,'cargar_demostracion','2 médicos, 20 horarios, 3 pacientes y 3 citas ficticias')
        c.execute('COMMIT')
        return True


def parse_appointment(value: str, duration: int):
    try:
        dt = datetime.strptime(value.strip().replace('T',' '), '%Y-%m-%d %H:%M')
        minutes = int(duration)
    except (ValueError, TypeError, AttributeError) as exc:
        raise BusinessError('Fecha, hora o duración inválida.') from exc
    if not (15 <= minutes <= 120 and minutes % 5 == 0):
        raise BusinessError('La duración debe ser entre 15 y 120 minutos, en múltiplos de 5.')
    if dt < local_now().replace(second=0, microsecond=0):
        raise BusinessError('No se pueden programar ni reprogramar citas en el pasado.')
    end = dt + timedelta(minutes=minutes)
    if end.date() != dt.date():
        raise BusinessError('La cita debe terminar el mismo día.')
    return dt, end


def check_schedule(conn, doctor_id: int, start: datetime, end: datetime):
    blocks = conn.execute('SELECT start_time,end_time FROM schedules WHERE doctor_id=? AND weekday=?',
                          (doctor_id, start.weekday())).fetchall()
    a, b = start.strftime('%H:%M'), end.strftime('%H:%M')
    if not any(r['start_time'] <= a and b <= r['end_time'] for r in blocks):
        raise BusinessError('La cita debe quedar completamente dentro de un horario del médico.')


def check_conflict(conn, doctor_id: int, start: datetime, end: datetime, omit_id: int | None = None):
    found = conn.execute('''SELECT id FROM appointments
        WHERE doctor_id=? AND status IN ('programada','confirmada','en_atencion')
          AND start_at < ? AND end_at > ? AND id != ? LIMIT 1''',
        (doctor_id, end.strftime('%Y-%m-%d %H:%M'), start.strftime('%Y-%m-%d %H:%M'), omit_id or -1)).fetchone()
    if found:
        raise BusinessError('Horario ocupado: el médico ya tiene otra cita que se superpone.')


def save_appointment(conn, patient_id: int, doctor_id: int, start_value: str,
                     duration: int, user_id: int, appointment_id: int | None = None):
    """Inserción/reprogramación atómica: BEGIN IMMEDIATE evita reservas paralelas."""
    start, end = parse_appointment(start_value, duration)
    conn.execute('BEGIN IMMEDIATE')
    try:
        patient = conn.execute('SELECT active FROM patients WHERE id=?', (patient_id,)).fetchone()
        doctor = conn.execute('SELECT active FROM doctors WHERE id=?', (doctor_id,)).fetchone()
        if not patient or not patient['active'] or not doctor or not doctor['active']:
            raise BusinessError('Seleccione un paciente y médico activos.')
        if appointment_id:
            original = conn.execute('SELECT status FROM appointments WHERE id=?',(appointment_id,)).fetchone()
            if not original or original['status'] not in ('programada','confirmada'):
                raise BusinessError('Solo se pueden reprogramar citas programadas o confirmadas.')
            if conn.execute('SELECT 1 FROM turns WHERE appointment_id=?',(appointment_id,)).fetchone():
                raise BusinessError('No puede reprogramarse una cita con turno emitido.')
        check_schedule(conn, doctor_id, start, end)
        if conn.execute('''SELECT 1 FROM doctor_blocks WHERE doctor_id=? AND active=1
                AND start_at<? AND end_at>? LIMIT 1''',
                (doctor_id,end.strftime('%Y-%m-%d %H:%M'),start.strftime('%Y-%m-%d %H:%M'))).fetchone():
            raise BusinessError('El médico tiene una ausencia o bloqueo en ese intervalo.')
        check_conflict(conn, doctor_id, start, end, appointment_id)
        if appointment_id:
            conn.execute('''UPDATE appointments SET patient_id=?,doctor_id=?,start_at=?,end_at=?,
                status='programada',updated_at=datetime('now') WHERE id=?''',
                (patient_id,doctor_id,start.strftime('%Y-%m-%d %H:%M'),end.strftime('%Y-%m-%d %H:%M'),appointment_id))
            target = appointment_id
        else:
            cur=conn.execute('''INSERT INTO appointments(patient_id,doctor_id,start_at,end_at,created_by)
                VALUES(?,?,?,?,?)''',(patient_id,doctor_id,start.strftime('%Y-%m-%d %H:%M'),
                                     end.strftime('%Y-%m-%d %H:%M'),user_id))
            target=cur.lastrowid
        audit(conn, user_id,'reprogramar_cita' if appointment_id else 'crear_cita',f'Cita #{target}')
        conn.execute('COMMIT')
        return target
    except Exception:
        conn.execute('ROLLBACK')
        raise


def create_turn(conn, appointment_id: int, user_id: int, today: date | None = None):
    today = today or local_today()
    conn.execute('BEGIN IMMEDIATE')
    try:
        a=conn.execute('SELECT * FROM appointments WHERE id=?',(appointment_id,)).fetchone()
        if not a:
            raise BusinessError('Cita no encontrada.')
        if a['start_at'][:10] != today.isoformat():
            raise BusinessError('Los turnos solo se emiten el día de la cita.')
        if a['status'] not in ('programada','confirmada'):
            raise BusinessError('No se puede emitir un turno para esta cita.')
        if conn.execute('SELECT 1 FROM turns WHERE appointment_id=?',(appointment_id,)).fetchone():
            raise BusinessError('Esta cita ya tiene un turno.')
        next_number = conn.execute('SELECT COALESCE(MAX(number),0)+1 FROM turns WHERE day=?',
                                   (today.isoformat(),)).fetchone()[0]
        c=conn.execute('INSERT INTO turns(appointment_id,day,number) VALUES(?,?,?)',
                       (appointment_id,today.isoformat(),next_number))
        audit(conn,user_id,'emitir_turno',f'Turno #{next_number}, cita #{appointment_id}')
        conn.execute('COMMIT')
        return c.lastrowid, next_number
    except Exception:
        conn.execute('ROLLBACK')
        raise


ALLOWED_TRANSITIONS = {
    'programada': {'confirmada', 'cancelada', 'no_asistio', 'en_atencion'},
    'confirmada': {'cancelada', 'no_asistio', 'en_atencion'},
    'en_atencion': {'completada'},
    'completada': set(), 'cancelada':set(), 'no_asistio':set()
}
TURN_MAP = {'en_atencion':'en_atencion','completada':'finalizado','cancelada':'cancelado','no_asistio':'ausente'}


def change_status(conn, appointment_id: int, new_status: str, user_id: int, role: str):
    conn.execute('BEGIN IMMEDIATE')
    try:
        a=conn.execute('SELECT status FROM appointments WHERE id=?',(appointment_id,)).fetchone()
        if not a:
            raise BusinessError('Cita no encontrada.')
        old = a['status']
        if new_status not in ALLOWED_TRANSITIONS[old]:
            raise BusinessError('El cambio de estado solicitado no está permitido.')
        if role=='medico' and new_status not in ('en_atencion','completada','no_asistio'):
            raise BusinessError('Su rol no permite ese cambio de estado.')
        if role=='recepcion' and new_status in ('en_atencion','completada'):
            raise BusinessError('La finalización debe confirmarla un médico o administrador.')
        # El turno se genera en recepción; el médico solo puede iniciar atención con turno emitido.
        if new_status == 'en_atencion' and not conn.execute('SELECT 1 FROM turns WHERE appointment_id=?',
                                                            (appointment_id,)).fetchone():
            raise BusinessError('Emita un turno antes de iniciar la atención.')
        conn.execute("UPDATE appointments SET status=?,updated_at=datetime('now') WHERE id=?",
                     (new_status,appointment_id))
        if new_status in TURN_MAP:
            conn.execute('UPDATE turns SET status=? WHERE appointment_id=?',
                         (TURN_MAP[new_status],appointment_id))
        audit(conn,user_id,'estado_cita',f'Cita #{appointment_id}: {old} -> {new_status}')
        conn.execute('COMMIT')
    except Exception:
        conn.execute('ROLLBACK')
        raise


def audit(conn, user_id, action, detail=''):
    conn.execute('INSERT INTO audit(user_id,action,detail) VALUES(?,?,?)',(user_id,action,detail))


def save_block(conn, doctor_id, day, start_time, end_time, reason, user_id):
    try:
        day = date.fromisoformat(day).isoformat()
        if not start_time and not end_time:
            start = day + ' 00:00'
            end = (date.fromisoformat(day)+timedelta(days=1)).isoformat() + ' 00:00'
        else:
            start = datetime.strptime(day+' '+start_time,'%Y-%m-%d %H:%M').strftime('%Y-%m-%d %H:%M')
            end = datetime.strptime(day+' '+end_time,'%Y-%m-%d %H:%M').strftime('%Y-%m-%d %H:%M')
        if start >= end or len(reason.strip()) > 120:
            raise ValueError()
    except (ValueError, TypeError, OverflowError) as exc:
        raise BusinessError('Indique una fecha válida y ambas horas en orden, o deje ambas vacías para bloquear el día completo.') from exc
    conn.execute('BEGIN IMMEDIATE')
    try:
        if not conn.execute('SELECT 1 FROM doctors WHERE id=? AND active=1',(doctor_id,)).fetchone():
            raise BusinessError('Seleccione un médico activo.')
        if conn.execute('''SELECT 1 FROM appointments WHERE doctor_id=? AND status IN
                ('programada','confirmada','en_atencion') AND start_at<? AND end_at>? LIMIT 1''',
                (doctor_id,end,start)).fetchone():
            raise BusinessError('Existen citas activas en ese intervalo. Reprográmelas o cancélelas antes de registrar la ausencia.')
        if conn.execute('''SELECT 1 FROM doctor_blocks WHERE doctor_id=? AND active=1
                AND start_at<? AND end_at>? LIMIT 1''',(doctor_id,end,start)).fetchone():
            raise BusinessError('El intervalo ya coincide con otro bloqueo activo.')
        ident = conn.execute('INSERT INTO doctor_blocks(doctor_id,start_at,end_at,reason,created_by) VALUES(?,?,?,?,?)',
                             (doctor_id,start,end,reason.strip(),user_id)).lastrowid
        audit(conn,user_id,'crear_bloqueo',f'Bloqueo #{ident}, médico #{doctor_id}')
        conn.execute('COMMIT')
        return ident
    except Exception:
        conn.execute('ROLLBACK')
        raise
