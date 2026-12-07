@echo off
setlocal
cd /d "%~dp0"
title CitaFacil - Sistema de citas y turnos
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Preparando entorno virtual de Python...
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
    if errorlevel 1 goto :fail
)
echo [2/3] Instalando o verificando Flask...
".venv\Scripts\python.exe" -c "import flask; from importlib.metadata import version; assert 3 <= int(version('flask').split('.')[0]) < 4" >nul 2>nul
if not errorlevel 1 goto :start
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-lock.txt
if errorlevel 1 goto :fail
:start
echo.
echo [3/3] Iniciando el sistema web...
if not defined PORT set PORT=5000
echo Abra http://127.0.0.1:%PORT% en su navegador.
echo Para detenerlo presione CTRL+C.
echo.
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto :fail
goto :end
:fail
echo.
echo ERROR: Verifique que Python 3.10 o posterior este instalado y que tenga internet en la primera instalacion.
pause
:end
endlocal
