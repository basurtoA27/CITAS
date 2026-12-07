"""Respaldo/restauración local sin sobrescribir destinos existentes."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def copy_database(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if not source.is_file():
        raise ValueError('La base de origen no existe.')
    if source == destination or destination.exists():
        raise ValueError('El destino debe ser un archivo nuevo; no se sobrescriben bases existentes.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Reserva exclusiva del nombre para evitar sobrescrituras accidentales.
    with destination.open('xb'):
        pass
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src:
        if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
            raise ValueError('El origen no pasó la comprobación de integridad.')
        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or dst.execute('PRAGMA foreign_key_check').fetchall():
                raise ValueError('La copia no pasó la verificación.')
    return destination


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',help='Base de origen')
    parser.add_argument('destination',help='Archivo nuevo de destino')
    args=parser.parse_args()
    try:
        print('Copia verificada:',copy_database(args.source,args.destination))
    except (ValueError,sqlite3.Error,OSError) as exc:
        parser.exit(1,f'No se pudo completar la copia: {exc}\n')
