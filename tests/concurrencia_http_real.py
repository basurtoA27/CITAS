"""Dos reservas por sockets simultáneos en la base QA del puerto 5001."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from recorrido_http_real import Client, OUT, today

if __name__=='__main__':
    barrier=threading.Barrier(2)
    def reserve(_):
        c=Client();c.login('admin','Sustentacion2026!')
        barrier.wait(timeout=10)
        body,_=c.request('/citas/nueva',{'patient_id':1,'doctor_id':1,'start_at':f'{today()+timedelta(days=1)}T12:00','duration':30})
        return 'RECHAZADA_POR_CRUCE' if 'Horario ocupado' in body else 'GUARDADA' if 'guardada sin conflictos' in body else 'ERROR'
    with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(reserve,range(2)))
    assert sorted(results)==['GUARDADA','RECHAZADA_POR_CRUCE'],results
    (OUT/'concurrencia_http_real.json').write_text(json.dumps({'resultados':results,'esperado':'Una guardada y una rechazada','estado':'APROBADO'},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Solicitudes HTTP simultáneas:',', '.join(results),'APROBADO')
