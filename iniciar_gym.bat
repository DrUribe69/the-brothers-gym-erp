@echo off
title The Brothers Gym - Servidor
echo ==============================================
echo Iniciando el sistema de The Brother's Gym...
echo ==============================================
echo.

:: Detectar ruta actual
set "BASE_DIR=%~dp0"
cd /d "%BASE_DIR%"

:: Iniciar el servidor de Django en una ventana minimizada
start "Servidor Gym" /MIN venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001

echo El servidor se esta iniciando. Por favor espera unos segundos...
timeout /t 3 > nul

:: Abrir el navegador por defecto
start http://127.0.0.1:8001

echo.
echo ==============================================
echo El sistema se ha abierto en tu navegador.
echo NO CIERRES ESTA VENTANA NEGRA MIENTRAS USES EL PROGRAMA.
echo ==============================================
echo.
pause
