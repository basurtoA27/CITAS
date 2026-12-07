"""Reloj administrativo de Ecuador continental, independiente del SO.

America/Guayaquil tiene UTC-05:00 sin cambio estacional. No requiere tzdata.
Las fechas administrativas guardadas son horas de pared de esta zona.
"""
from datetime import datetime, timedelta, timezone

ECUADOR = timezone(timedelta(hours=-5), name='America/Guayaquil')


def now():
    return datetime.now(ECUADOR).replace(tzinfo=None)


def today():
    return now().date()
