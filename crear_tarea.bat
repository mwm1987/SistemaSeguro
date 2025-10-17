@echo off
echo ========================================
echo CREADOR DE TAREA PROGRAMADA - VERACRYPT
echo ========================================
echo.

REM Verificar permisos de administrador
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Se requieren permisos de Administrador
    echo Ejecuta este archivo como Administrador
    pause
    exit /b 1
)

REM Ejecutar PowerShell para crear la tarea programada
echo Creando tarea programada para keyfile diario...
@echo off
set SCRIPT_DIR=%~dp0
PowerShell.exe -ExecutionPolicy Bypass -File "%SCRIPT_DIR%create_scheduled_task.ps1"
pause

