"""Crea CitaFacil_Final.zip sin entornos, datos ni secretos locales."""
import hashlib
import json
import sqlite3
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent


def files():
    for path in sorted(ROOT.rglob('*')):
        relative=path.relative_to(ROOT)
        if any(part.startswith('.') or part=='__pycache__' or part=='data' for part in relative.parts): continue
        if path.is_file() and path.suffix.lower() not in ('.pyc','.sqlite','.sqlite3','.db','.zip'):
            yield path


if __name__=='__main__':
    # Verificar que el SQL documentado construye realmente un esquema vacío.
    c=sqlite3.connect(':memory:')
    c.executescript((ROOT/'ESQUEMA_REAL.sql').read_text(encoding='utf-8'))
    tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    assert len(tables)==8,tables
    assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    c.close()
    tests=json.loads((ROOT/'EVIDENCIAS/pruebas_resultados.json').read_text(encoding='utf-8'))
    assert tests['fallos']==tests['errores']==tests['omitidas']==0
    assert len(tests['casos'])==tests['ejecutadas']
    for metric in json.loads((ROOT/'EVIDENCIAS/responsive.json').read_text(encoding='utf-8')):
        assert metric['requested_width']==metric['actual_width']
        assert metric['page_width']<=metric['actual_width']
    (ROOT/'EVIDENCIAS/validacion_entrega.json').write_text(json.dumps({
        'esquema_reconstruido':True,'tablas':tables,'suite_aprobada':tests['ejecutadas'],
        'resoluciones_comprobadas':15,'sin_desbordamiento_de_pagina':True,
        'exclusiones':['data/','.venv*/','archivos ocultos','SQLite','secretos locales'],
        'nota':'La captura de terminal no está incluida; se entrega el log auténtico.'},ensure_ascii=False,indent=2),encoding='utf-8')
    archive=ROOT.parent/'CitaFacil_Final.zip'
    selected=list(files())
    with ZipFile(archive,'w',ZIP_DEFLATED) as out:
        for path in selected: out.write(path,'Tesis_Angel_Consultorio/'+path.relative_to(ROOT).as_posix())
    with ZipFile(archive) as out:
        assert out.testzip() is None
        assert len(out.namelist())==len(selected)
        for path in selected:
            arc='Tesis_Angel_Consultorio/'+path.relative_to(ROOT).as_posix()
            assert out.read(arc)==path.read_bytes()
        assert not any('/data/' in n or '/.venv' in n or '.secret' in n or n.endswith('.sqlite3') for n in out.namelist())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n',encoding='ascii')
    print(f'ZIP verificado: {archive.name}; {len(selected)} archivos; {archive.stat().st_size} bytes; 8 tablas; {tests["ejecutadas"]} pruebas aprobadas.')
