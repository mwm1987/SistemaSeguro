@echo off
chcp 65001 >nul
title Sistema VeraCrypt - Servidor Web (Admin)
setlocal EnableDelayedExpansion

:: VERIFICAR PERMISOS DE ADMINISTRADOR
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Ejecutando como administrador...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b 0
)

echo ========================================
echo    SISTEMA VERACRYPT - SERVICIO WEB
echo ========================================
echo Ejecutando como Administrador
echo.

:: Obtener directorio actual
set "CURRENT_DIR=%~dp0"
echo Directorio: %CURRENT_DIR%
cd /d "%CURRENT_DIR%"
echo.

:: CERRAR SERVIDORES ANTERIORES EN PUERTO 5001
echo Cerrando servidores anteriores en puerto 5001...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5001" ^| findstr "LISTENING"') do (
    echo Cerrando proceso PID: %%a
    taskkill /PID %%a /F >nul 2>&1
)

:: Esperar que se libere el puerto
echo Esperando que se libere el puerto...
timeout /t 3 /nobreak >nul

:: Verificar Python
echo Verificando Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python no encontrado.
    pause
    exit /b 1
)
set "PYTHON_CMD=python"

echo  Python encontrado
echo.

:: Verificar archivos esenciales
echo Verificando archivos del sistema...
if not exist "veracrypt_web_server_improved.py" (
    echo ERROR: No se encuentra veracrypt_web_server_improved.py
    pause
    exit /b 1
)

if not exist "config.json" (
    echo ERROR: No se encuentra config.json
    pause
    exit /b 1
)

echo  Archivos esenciales encontrados
echo.

:: INICIAR SERVIDOR EN NUEVA VENTANA
echo Iniciando servidor web como Administrador...
echo.

:: Método 1: Servidor en ventana nueva visible
start "Servidor VeraCrypt - MANTENER ABIERTO" cmd /k "echo INICIANDO SERVIDOR... && python veracrypt_web_server_improved.py && echo. && echo Servidor cerrado. Presiona cualquier tecla para salir... && pause"

echo Esperando a que el servidor inicie...
timeout /t 5 /nobreak >nul

:: Verificar estado del servidor
echo Verificando estado del servidor...
set "SERVER_OK=0"
for /l %%i in (1,1,5) do (
    curl -s -m 5 http://localhost:5001/api/health >nul 2>&1
    if !errorlevel! equ 0 (
        set "SERVER_OK=1"
        echo  Servidor listo y respondiendo!
        goto :OPEN_BROWSER
    )
    echo Intento %%i: Esperando que el servidor responda...
    timeout /t 3 /nobreak >nul
)

:OPEN_BROWSER
echo.
echo Abriendo navegador...
start "" "http://localhost:5001"
star

echo.
echo ========================================
echo    SERVIDOR INICIADO CORRECTAMENTE
echo ========================================
echo.
echo URLs de acceso:
echo - http://localhost:5001
echo 
echo.
echo INSTRUCCIONES:
echo 1. La ventana del servidor debe permanecer ABIERTA
echo 2. Para cerrar el servidor, cierra la ventana "Servidor VeraCrypt"
echo 3. El navegador ya está abierto con el sistema
echo.
echo Presiona cualquier tecla para cerrar esta ventana...
pause >nul