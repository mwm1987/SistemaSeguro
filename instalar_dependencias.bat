@echo off
chcp 65001 >nul
title Instalación de Dependencias - Sistema VeraCrypt Web Server

echo.
echo ========================================================
echo    INSTALADOR DE DEPENDENCIAS PYTHON
echo    Sistema VeraCrypt Web Server v2.0
echo ========================================================
echo.

echo [1/5] Verificando Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python no encontrado en el PATH
    echo.
    echo SOLUCIÓN:
    echo 1. Instala Python desde https://www.python.org/downloads/
    echo 2. Marca la opción "Add Python to PATH" durante la instalación
    echo 3. Reinicia la consola y ejecuta nuevamente
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set python_version=%%i
echo ✓ %python_version%

echo [2/5] Verificando pip...
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: pip no encontrado
    echo Reinstala Python con la opción "Install pip" habilitada
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('pip --version') do set pip_version=%%i
echo ✓ %pip_version%

echo [3/5] Actualizando pip...
python -m pip install --upgrade pip >nul 2>&1
if %errorlevel% neq 0 (
    echo ADVERTENCIA: No se pudo actualizar pip, continuando...
) else (
    echo ✓ pip actualizado
)

echo [4/5] Instalando dependencias desde requirements.txt...
if exist requirements.txt (
    echo Instalando: Flask, pywin32, cryptography, requests...
    pip install -r requirements.txt
) else (
    echo ERROR: requirements.txt no encontrado
    echo Creando requirements.txt y instalando manualmente...
    
    echo Flask==2.3.3 > requirements.txt
    echo pywin32==306 >> requirements.txt
    echo cryptography==41.0.4 >> requirements.txt
    echo requests==2.31.0 >> requirements.txt
    
    pip install -r requirements.txt
)

echo [5/5] Verificando instalación...
echo Verificando Flask...
python -c "import flask; print('✓ Flask instalado correctamente')" 2>nul
if %errorlevel% neq 0 echo ✗ Error con Flask

echo Verificando pywin32...
python -c "import win32crypt; print('✓ pywin32 instalado correctamente')" 2>nul
if %errorlevel% neq 0 echo ✗ Error con pywin32

echo Verificando cryptography...
python -c "import cryptography; print('✓ cryptography instalado correctamente')" 2>nul
if %errorlevel% neq 0 echo ✗ Error con cryptography

echo Verificando requests...
python -c "import requests; print('✓ requests instalado correctamente')" 2>nul
if %errorlevel% neq 0 echo ✗ Error con requests

echo.
echo ========================================================
echo    INSTALACIÓN COMPLETADA
echo ========================================================
echo.
echo Resumen de dependencias instaladas:
pip list --format=columns | findstr "Flask pywin32 cryptography requests"
echo.
echo Puedes ejecutar ahora: verificador_instalacion.bat
echo.
pause