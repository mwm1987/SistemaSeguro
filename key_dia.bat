@echo off
title Generador de Clave de Login Diario - Sistema VeraCrypt
echo ========================================================
echo    GENERADOR DE CLAVE DE LOGIN DIARIO
echo ========================================================
echo.
echo Este script genera una nueva clave para el login web
echo y la envia por email automaticamente.
echo.
echo IMPORTANTE:
echo - La clave es SOLO para el login web
echo - NO modifica el contenedor VeraCrypt
echo - El contenedor usa su clave fija normal
echo.

:: Verificar si Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no encontrado en el sistema.
    echo Instala Python desde https://python.org
    pause
    exit /b 1
)

:: Verificar si el script existe
if not exist "integrated_daily_rotation.py" (
    echo ERROR: No se encuentra integrated_daily_rotation.py
    echo Asegurate de que el archivo esté en la misma carpeta.
    pause
    exit /b 1
)

:: Verificar si config.json existe
if not exist "config.json" (
    echo ERROR: No se encuentra config.json
    echo Necesitas configurar el sistema primero.
    pause
    exit /b 1
)

echo.
echo Iniciando generacion de clave diaria...
echo.

:: Ejecutar el script Python
python integrated_daily_rotation.py

:: Verificar resultado
if errorlevel 1 (
    echo.
    echo ERROR: La generacion de clave fallo.
    echo Revisa los logs para mas detalles.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo    PROCESO COMPLETADO EXITOSAMENTE
echo ========================================================
echo.
echo Se ha generado y enviado la nueva clave de login.
echo.
echo Proximos pasos:
echo 1. Revisa tu email para obtener la nueva clave
echo 2. Usa esa clave para acceder al sistema web
echo 3. La clave anterior ya no funcionara
echo.
echo Presiona cualquier tecla para cerrar...
pause >nul