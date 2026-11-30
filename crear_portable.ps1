$ErrorActionPreference = "Stop"

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "    CREANDO VERSION PORTABLE DEL SISTEMA      " -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

$GymDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PortableDir = "$GymDir\Gym_Portable"

# 1. Limpiar y crear carpeta portable
if (Test-Path $PortableDir) {
    Remove-Item -Recurse -Force $PortableDir
}
New-Item -ItemType Directory -Path $PortableDir | Out-Null
Write-Host "[1/6] Carpeta Gym_Portable creada." -ForegroundColor Green

# 2. Descargar Python Embeddable 3.11
$PythonUrl = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
$PythonZip = "$PortableDir\python.zip"
$PythonDir = "$PortableDir\python"

Write-Host "[2/6] Descargando Python 3.11 Portable..." -ForegroundColor Yellow
Invoke-WebRequest -Uri $PythonUrl -OutFile $PythonZip -UseBasicParsing
Expand-Archive -Path $PythonZip -DestinationPath $PythonDir
Remove-Item $PythonZip
Write-Host "[2/6] Python Portable listo." -ForegroundColor Green

# 3. Configurar Python para que encuentre paquetes y la carpeta raiz
$PthFile = "$PythonDir\python311._pth"
$PthContent = "python311.zip`r`n.`r`n..`r`nLib\site-packages`r`n`r`nimport site"
[System.IO.File]::WriteAllText($PthFile, $PthContent, [System.Text.Encoding]::ASCII)
# Crear carpeta Lib\site-packages manualmente
New-Item -ItemType Directory -Force -Path "$PythonDir\Lib\site-packages" | Out-Null
Write-Host "[3/6] Python configurado correctamente." -ForegroundColor Green

# 4. Copiar TODO site-packages del venv de una sola vez
Write-Host "[4/6] Copiando librerias desde tu entorno virtual..." -ForegroundColor Yellow
$VenvSitePackages = "$GymDir\venv\Lib\site-packages"
if (Test-Path $VenvSitePackages) {
    # Copiar el CONTENIDO de site-packages (no la carpeta en si)
    Get-ChildItem -Path $VenvSitePackages | Copy-Item -Destination "$PythonDir\Lib\site-packages" -Recurse -Force
    Write-Host "[4/6] Librerias copiadas correctamente." -ForegroundColor Green
} else {
    Write-Host "ERROR: No se encontro el entorno virtual en $VenvSitePackages" -ForegroundColor Red
    exit 1
}

# 5. Copiar archivos del proyecto
Write-Host "[5/6] Copiando archivos del proyecto..." -ForegroundColor Yellow
$FoldersToCopy = @("gym", "thebrothers", "static", "templates")
foreach ($folder in $FoldersToCopy) {
    $src = "$GymDir\$folder"
    $dst = "$PortableDir\$folder"
    if (Test-Path $src) {
        Copy-Item -Recurse -Path $src -Destination $dst
        Get-ChildItem -Path $dst -Directory -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }
}
Copy-Item -Path "$GymDir\manage.py" -Destination "$PortableDir\manage.py"
Copy-Item -Path "$GymDir\db.sqlite3" -Destination "$PortableDir\db.sqlite3"
Write-Host "[5/6] Archivos del proyecto copiados." -ForegroundColor Green

# 6. Compilar con el Python portable y borrar .py originales
Write-Host "[6/6] Protegiendo codigo fuente..." -ForegroundColor Yellow
& "$PythonDir\python.exe" -m compileall -b "$PortableDir\gym" -q
& "$PythonDir\python.exe" -m compileall -b "$PortableDir\thebrothers" -q
Get-ChildItem -Path "$PortableDir\gym" -Filter "*.py" -Recurse | Where-Object { $_.Name -ne "__init__.py" } | Remove-Item -Force
Get-ChildItem -Path "$PortableDir\thebrothers" -Filter "*.py" -Recurse | Where-Object { $_.Name -ne "__init__.py" } | Remove-Item -Force
Write-Host "[6/6] Codigo fuente protegido." -ForegroundColor Green

# 7. Crear Iniciar_Gym.bat
$BatContent = @'
@echo off
title The Brothers Gym - Servidor
echo ==============================================
echo Iniciando el sistema de The Brother's Gym...
echo ==============================================
echo.
set "BASE_DIR=%~dp0"
cd /d "%BASE_DIR%"
start "Servidor Gym" /MIN python\python.exe manage.py runserver 127.0.0.1:8001 --noreload
echo El servidor se esta iniciando, espera 4 segundos...
timeout /t 4 > nul
start http://127.0.0.1:8001
echo.
echo ==============================================
echo  El sistema se abrio en tu navegador.
echo  NO CIERRES la ventana "Servidor Gym" que
echo  aparecio en tu barra de tareas.
echo ==============================================
pause
'@
Set-Content -Path "$PortableDir\Iniciar_Gym.bat" -Value $BatContent -Encoding ASCII

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host " LISTO! La carpeta 'Gym_Portable' esta lista." -ForegroundColor Green
Write-Host " Copiala en una USB y llevala al otro PC." -ForegroundColor Green
Write-Host " Solo dale doble clic a 'Iniciar_Gym.bat'." -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Cyan
