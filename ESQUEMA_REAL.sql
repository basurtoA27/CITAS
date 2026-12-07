-- Esquema extraído de sqlite_master; no contiene datos.
PRAGMA foreign_keys=ON;

CREATE TABLE appointments (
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

CREATE TABLE audit (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
 action TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE doctor_blocks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
 start_at TEXT NOT NULL, end_at TEXT NOT NULL,
 reason TEXT NOT NULL DEFAULT '',
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 CHECK(start_at < end_at)
);

CREATE TABLE doctors (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, specialty TEXT NOT NULL,
 license TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE patients (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, document TEXT NOT NULL UNIQUE,
 phone TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE schedules (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
 weekday INTEGER NOT NULL CHECK(weekday BETWEEN 0 AND 6),
 start_time TEXT NOT NULL, end_time TEXT NOT NULL,
 CHECK (start_time < end_time)
);

CREATE TABLE turns (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE RESTRICT,
 day TEXT NOT NULL, number INTEGER NOT NULL CHECK(number > 0),
 status TEXT NOT NULL DEFAULT 'en_espera'
 CHECK(status IN ('en_espera','en_atencion','finalizado','ausente','cancelado')),
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 UNIQUE(day,number)
);

CREATE TABLE users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 display_name TEXT NOT NULL,
 password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','recepcion','medico')),
 doctor_id INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
 must_change_password INTEGER NOT NULL DEFAULT 1,
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 created_at TEXT NOT NULL DEFAULT (datetime('now'))
, session_version INTEGER NOT NULL DEFAULT 0);

CREATE INDEX ix_appointment_doctor_time ON appointments(doctor_id,start_at,end_at,status);

CREATE INDEX ix_appointment_patient ON appointments(patient_id);

CREATE INDEX ix_blocks_doctor_time ON doctor_blocks(doctor_id,start_at,end_at,active);

CREATE INDEX ix_schedule_doctor ON schedules(doctor_id, weekday);

PRAGMA user_version=2;
