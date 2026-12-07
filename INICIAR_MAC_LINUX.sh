#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo '[1/3] Creando entorno virtual de Python...'
  python3 -m venv .venv
fi
echo '[2/3] Instalando o verificando Flask...'
if ! .venv/bin/python -c "import flask; from importlib.metadata import version; assert 3 <= int(version('flask').split('.')[0]) < 4" >/dev/null 2>&1; then
  .venv/bin/python -m pip install --disable-pip-version-check -r requirements-lock.txt
fi
echo "[3/3] Iniciando CitaFacil en http://127.0.0.1:${PORT:-5000}"
.venv/bin/python app.py
