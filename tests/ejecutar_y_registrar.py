"""Ejecuta unittest y comprobaciones reales; guarda log y matriz por prueba."""
import io
import json
import platform
import sqlite3
import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from clock_local import now


class Result(unittest.TextTestResult):
    def startTest(self,test):
        super().startTest(test)
        self.rows.append({'id':test.id(),'estado':'EN_EJECUCION'})

    def addSuccess(self,test):
        super().addSuccess(test);self.rows[-1]['estado']='APROBADO'

    def addError(self,test,err):
        super().addError(test,err);self.rows[-1]['estado']='ERROR'

    def addFailure(self,test,err):
        super().addFailure(test,err);self.rows[-1]['estado']='FALLIDO'

    def addSkip(self,test,reason):
        super().addSkip(test,reason);self.rows[-1].update(estado='OMITIDO',motivo=reason)

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.rows=[]


if __name__=='__main__':
    out=ROOT/'EVIDENCIAS';out.mkdir(exist_ok=True)
    env={'fecha_ecuador':now().isoformat(timespec='seconds'),'python':sys.version,'sistema':platform.platform(),
         'sqlite':sqlite3.sqlite_version,'dependencias':{n:version(n) for n in ('Flask','Werkzeug','Jinja2','click','blinker','itsdangerous','MarkupSafe')}}
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Result).run(unittest.defaultTestLoader.discover(str(ROOT/'tests')))
    checks=[]
    for cmd in ([sys.executable,'-m','py_compile','app.py','db.py','clock_local.py','backup_db.py'],
                ['node','--check','static/app.js'],[sys.executable,'-m','pip','check']):
        process=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
        checks.append({'comando':cmd,'codigo_salida':process.returncode,'salida':process.stdout+process.stderr})
    log=json.dumps(env,ensure_ascii=False,indent=2)+'\n\nCOMANDO: python -m unittest discover -s tests -v\n'+stream.getvalue()+'\n'+json.dumps(checks,ensure_ascii=False,indent=2)
    (out/'pruebas_consola.log').write_text(log,encoding='utf-8')
    report={'ambiente':env,'ejecutadas':result.testsRun,'fallos':len(result.failures),'errores':len(result.errors),'omitidas':len(result.skipped),'casos':result.rows,'comprobaciones':checks}
    (out/'pruebas_resultados.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(stream.getvalue())
    print('Registro guardado en EVIDENCIAS/pruebas_consola.log')
    sys.exit(0 if result.wasSuccessful() and not result.skipped and all(c['codigo_salida']==0 for c in checks) else 1)
