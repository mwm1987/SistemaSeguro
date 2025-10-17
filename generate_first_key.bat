@echo off
REM generate_first_key.bat - Genera el primer keyfile y lo envía por email

title Generar Primer Keyfile

chcp 65002 >nul 2>&1

echo.
echo ========================================
echo   GENERACIÓN DE PRIMER KEYFILE
echo ========================================
echo.

echo Verificando configuración de email...
if not exist "config.json" (
    echo ERROR: config.json no encontrado
    pause
    exit /b 1
)

echo Generando keyfile y enviando por email...
python integrated_daily_rotation.py

if errorlevel 1 (
    echo.
    echo ERROR: No se pudo generar el keyfile
    echo.
    echo Verifica:
    echo 1. Configuración de email en config.json
    echo 2. Credenciales en setup_secure_credentials.py
    echo 3. Conexión a internet
    echo.
    pause
    exit /b 1
)

echo.
echo  Keyfile generado y enviado por email
echo.
echo INSTRUCCIONES:
echo 1. Revisa tu email para obtener el código de acceso
echo 2. Abre http://localhost:5002
echo 3. Ingresa el código recibido
echo 4. Accede al panel de control
echo.
pause