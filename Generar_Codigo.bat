@echo off
title Generador de Licencias - The Brothers Gym
color 0A

echo ========================================================
echo          GENERADOR DE CODIGOS DE LICENCIA
echo ========================================================
echo.
echo Escribe la fecha limite hasta la que quieres que el
echo programa le funcione al cliente.
echo.
echo EJEMPLO: 2026-08-01 (Ano-Mes-Dia)
echo.

set /p fecha="Ingresa la fecha (AAAA-MM-DD): "

echo.
echo Generando codigo...
echo.

:: Obtener ruta actual y ejecutar el comando
set "BASE_DIR=%~dp0"
cd /d "%BASE_DIR%"

venv\Scripts\python.exe manage.py generar_licencia %fecha%

echo.
pause
