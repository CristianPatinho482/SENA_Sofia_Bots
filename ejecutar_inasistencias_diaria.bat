@echo off
rem Lanzador de la rutina diaria: bot + tablero + portales.
rem Lo usa el Programador de tareas de Windows o test_scheduler.py.
rem No pide credenciales: usa las guardadas en .env por el boton interactivo.
setlocal

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    set "PY=python"
)

"%PY%" -m sofia_bots.daily_job %*
exit /b %ERRORLEVEL%
