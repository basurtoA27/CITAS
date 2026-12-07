"""Servidor opcional de QA, separado de los datos reales. Puerto 5001.

Ejecutar desde la raíz: python tests/servidor_evidencias.py
Se niega a sobrescribir la base de evidencia si ya existe.
"""
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ['CONSULTORIO_DB']=str(ROOT/'data'/'qa_evidencias.sqlite3')
os.environ['CONSULTORIO_SECRET_FILE']=str(ROOT/'data'/'.qa_secret')
from app import create_app
import db

if __name__=='__main__':
    if not db.DB_PATH.exists():
        db.init_db()
    app=create_app()
    app.run(host='127.0.0.1',port=5001,debug=False,threaded=True)
